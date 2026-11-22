
#!/usr/bin/env python3

"""Inspect the logical Iceberg table and its physical RustFS objects.\n\nThis script deliberately examines the table from two independent angles:\nSpark uses the catalog to resolve the current table state, while boto3 reads\nthe object-store namespace directly. Comparing both views helps explain the\nseparation between catalog metadata pointers and Iceberg metadata/data files.\n"""

from __future__ import annotations

import json
import sys
from typing import Any
from urllib.parse import urlparse

import boto3
from pyspark.sql import SparkSession

from iceberg_lab.config import DEFAULT_CONFIG
from iceberg_lab.spark import create_spark_session

TABLE_NAME = "demo.default.customer"
TABLE_STORAGE_PREFIX = "default/customer/"

# Iceberg metadata tables expose different layers of table state. For\n# example, snapshots/history describe committed table versions, files lists\n# data/delete files referenced by metadata, and manifests describes the\n# manifest layer used by query planning. Engine support can vary by version.\nMETADATA_TABLES = (
    "snapshots",
    "history",
    "files",
    "manifests",
    "partitions",
    "metadata_log_entries",
)


def inspect_spark_table(spark: SparkSession) -> None:
    """Inspect the registered Iceberg table through Spark."""

    print("\n" + "=" * 72)
    print("SPARK TABLE INSPECTION")
    print("=" * 72)

    print("Spark version:", spark.version)
    print("Spark session timezone:", spark.conf.get("spark.sql.session.timeZone"))

    print("\nTable schema:")
    spark.table(TABLE_NAME).printSchema()

    print("\nTable properties:")
    spark.sql(f"SHOW TBLPROPERTIES {TABLE_NAME}").show(truncate=False)

    print("\nTable records:")
    spark.table(TABLE_NAME).orderBy("customer_id").show(truncate=False)

    for metadata_table in METADATA_TABLES:
        qualified_name = f"{TABLE_NAME}.{metadata_table}"

        print(f"\nIceberg metadata table: {qualified_name}")

        try:
            spark.table(qualified_name).show(n=20, truncate=False)
        except Exception as exc:
            print(
                f"Could not inspect {metadata_table}: "
                f"{type(exc).__name__}: {exc}"
            )


def create_s3_client() -> Any:
    """Create an S3 client for the host-accessible RustFS endpoint."""

    import os

    access_key = os.getenv("AWS_ACCESS_KEY_ID")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")

    if not access_key or not secret_key:
        raise RuntimeError(
            "AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY must be set. "
            "Load infrastructure/docker/.env before running this script."
        )

    return boto3.client(
        "s3",
        endpoint_url=DEFAULT_CONFIG.s3_endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=os.getenv("AWS_REGION", "us-east-1"),
    )


def get_bucket_name() -> str:
    """Extract the bucket name from the configured warehouse URI."""

    warehouse = urlparse(DEFAULT_CONFIG.warehouse_uri)

    if warehouse.scheme != "s3" or not warehouse.netloc:
        raise ValueError(
            "Expected warehouse_uri in s3://bucket/ format; "
            f"received: {DEFAULT_CONFIG.warehouse_uri}"
        )

    return warehouse.netloc


def list_table_objects(s3_client: Any) -> list[dict[str, Any]]:
    """List all physical objects belonging to the Iceberg table."""

    bucket = get_bucket_name()

    print("\n" + "=" * 72)
    print("RUSTFS OBJECT INSPECTION")
    print("=" * 72)

    print(f"Storage location: s3://{bucket}/{TABLE_STORAGE_PREFIX}")

    paginator = s3_client.get_paginator("list_objects_v2")

    objects: list[dict[str, Any]] = []

    for page in paginator.paginate(
        Bucket=bucket,
        Prefix=TABLE_STORAGE_PREFIX,
    ):
        objects.extend(page.get("Contents", []))

    if not objects:
        raise RuntimeError(
            f"No objects found in s3://{bucket}/{TABLE_STORAGE_PREFIX}"
        )

    objects.sort(key=lambda item: item["Key"])

    for item in objects:
        print(f"{item['Size']:>10} bytes  {item['Key']}")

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

    bucket = get_bucket_name()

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

    metadata_versions: list[tuple[str, dict[str, Any]]] = []

    for item in metadata_objects:
        response = s3_client.get_object(
            Bucket=bucket,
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


def inspect_rustfs() -> None:
    """Inspect physical table objects independently of the catalog."""

    s3_client = create_s3_client()
    objects = list_table_objects(s3_client)
    inspect_metadata_json(s3_client, objects)

    print("\nRustFS physical inspection: SUCCESS")


def inspect_catalog() -> None:
    """Inspect the table through Spark and its configured catalog."""

    spark: SparkSession | None = None

    try:
        spark = create_spark_session(
            "LAB-01-Iceberg-Catalog-Inspection",
        )
        inspect_spark_table(spark)

        print("\nSpark catalog inspection: SUCCESS")

    finally:
        if spark is not None:
            spark.stop()


def main() -> int:
    """Run both inspections independently and report their outcomes."""

    failures: list[str] = []

    print("=" * 72)
    print("LAB-01 ICEBERG TABLE INSPECTION")
    print("=" * 72)

    # Inspect storage first. This does not require a catalog registration.
    try:
        inspect_rustfs()
    except Exception as exc:
        failures.append("RustFS physical inspection")
        print(
            "\nRustFS physical inspection FAILED: "
            f"{type(exc).__name__}: {exc}"
        )

    # Attempt Spark inspection even if physical inspection failed.
    try:
        inspect_catalog()
    except Exception as exc:
        failures.append("Spark catalog inspection")
        print(
            "\nSpark catalog inspection FAILED: "
            f"{type(exc).__name__}: {exc}"
        )

    print("\n" + "=" * 72)

    if failures:
        print("INSPECTION COMPLETED WITH ERRORS")
        for failure in failures:
            print(" -", failure)
        return 1

    print("ALL INSPECTIONS COMPLETED SUCCESSFULLY")
    return 0


if __name__ == "__main__":
    sys.exit(main())
