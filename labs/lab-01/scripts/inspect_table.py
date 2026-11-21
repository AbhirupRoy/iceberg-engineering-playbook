#!/usr/bin/env python3

"""Inspect Iceberg metadata tables and physical objects in RustFS."""

from __future__ import annotations

import json
import os
from typing import Any

import boto3
from pyspark.sql import SparkSession


TABLE_NAME = "demo.default.customer"
S3_BUCKET = os.getenv("S3_BUCKET", "warehouse")
S3_TABLE_PREFIX = "default/customer/"

# This script runs on the Ubuntu host, not inside Docker.
S3_ENDPOINT = "http://localhost:9000"

METADATA_TABLES = (
    "snapshots",
    "history",
    "files",
    "manifests",
    "partitions",
    "metadata_log_entries",
)


def inspect_spark_table(spark: SparkSession) -> None:
    """Inspect the Iceberg table through Spark."""

    print("\n" + "=" * 72)
    print("SPARK TABLE INSPECTION")
    print("=" * 72)

    print("Spark version:", spark.version)
    print("Spark session timezone:", spark.conf.get("spark.sql.session.timeZone"))

    print("\nTable schema:")
    spark.table(TABLE_NAME).printSchema()

    print("\nTable properties:")
    spark.sql(f"SHOW TBLPROPERTIES {TABLE_NAME}").show(
        truncate=False,
    )

    print("\nTable records:")
    spark.table(TABLE_NAME).orderBy("customer_id").show(
        truncate=False,
    )

    for metadata_table in METADATA_TABLES:
        qualified_name = f"{TABLE_NAME}.{metadata_table}"

        print(f"\nIceberg metadata table: {qualified_name}")

        try:
            spark.table(qualified_name).show(
                n=20,
                truncate=False,
            )
        except Exception as exc:
            print(
                f"Could not inspect {metadata_table}: "
                f"{type(exc).__name__}: {exc}"
            )


def create_s3_client() -> Any:
    """Create an S3 client for the host-accessible RustFS endpoint."""

    access_key = os.getenv("AWS_ACCESS_KEY_ID")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")

    if not access_key or not secret_key:
        raise RuntimeError(
            "AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY must be set. "
            "Load infrastructure/docker/.env before running this script."
        )

    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=os.getenv("AWS_REGION", "us-east-1"),
    )


def list_table_objects(s3_client: Any) -> list[dict[str, Any]]:
    """List all physical objects belonging to the Iceberg table."""

    print("\n" + "=" * 72)
    print("RUSTFS OBJECT INSPECTION")
    print("=" * 72)

    response = s3_client.list_objects_v2(
        Bucket=S3_BUCKET,
        Prefix=S3_TABLE_PREFIX,
    )

    objects = response.get("Contents", [])

    if not objects:
        raise RuntimeError(
            f"No objects found in s3://{S3_BUCKET}/{S3_TABLE_PREFIX}"
        )

    objects.sort(key=lambda item: item["Key"])

    for item in objects:
        print(
            f"{item['Size']:>10} bytes  "
            f"{item['Key']}"
        )

    print(f"\nTotal objects: {len(objects)}")
    print(
        "Total object size:",
        sum(item["Size"] for item in objects),
        "bytes",
    )

    return objects


def inspect_metadata_json(
    s3_client: Any,
    objects: list[dict[str, Any]],
) -> None:
    """Read and summarize the table metadata JSON files."""

    print("\n" + "=" * 72)
    print("ICEBERG TABLE METADATA JSON")
    print("=" * 72)

    metadata_objects = [
        item
        for item in objects
        if item["Key"].endswith(".metadata.json")
    ]

    if not metadata_objects:
        raise RuntimeError("No Iceberg metadata JSON files found.")

    metadata_versions = []

    for item in metadata_objects:
        response = s3_client.get_object(
            Bucket=S3_BUCKET,
            Key=item["Key"],
        )

        metadata = json.loads(
            response["Body"].read().decode("utf-8")
        )

        metadata_versions.append((item["Key"], metadata))

        print(f"\nMetadata file: {item['Key']}")
        print("  Format version:", metadata.get("format-version"))
        print("  Table UUID:", metadata.get("table-uuid"))
        print("  Table location:", metadata.get("location"))
        print("  Last updated (ms):", metadata.get("last-updated-ms"))
        print("  Current snapshot ID:", metadata.get("current-snapshot-id"))

        print("  Schemas:")
        for schema in metadata.get("schemas", []):
            print(
                f"    schema-id={schema.get('schema-id')}, "
                f"fields={len(schema.get('fields', []))}"
            )

        print("  Partition specifications:")
        for spec in metadata.get("partition-specs", []):
            print(
                f"    spec-id={spec.get('spec-id')}, "
                f"fields={spec.get('fields')}"
            )

        print("  Snapshots:")
        for snapshot in metadata.get("snapshots", []):
            print(
                f"    snapshot-id={snapshot.get('snapshot-id')}, "
                f"sequence-number={snapshot.get('sequence-number')}, "
                f"operation={snapshot.get('summary', {}).get('operation')}"
            )

    latest_key, latest_metadata = max(
        metadata_versions,
        key=lambda entry: entry[1].get("last-updated-ms", 0),
    )

    print("\nLatest metadata JSON (by last-updated-ms):")
    print(" ", latest_key)
    print("  Current snapshot ID:", latest_metadata.get("current-snapshot-id"))


def main() -> None:
    spark = (
        SparkSession.builder
        .appName("LAB-01-Iceberg-Physical-Inspection")
        .master("local[*]")
        .getOrCreate()
    )

    try:
        spark.sparkContext.setLogLevel("WARN")

        inspect_spark_table(spark)

        s3_client = create_s3_client()
        objects = list_table_objects(s3_client)
        inspect_metadata_json(s3_client, objects)

        print("\n" + "=" * 72)
        print("PHYSICAL INSPECTION COMPLETED")
        print("=" * 72)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()