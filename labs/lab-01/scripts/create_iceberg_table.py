
#!/usr/bin/env python3

"""Create, recover, and validate the LAB-01 Iceberg customer table.

The script handles two distinct starting states:
1. The catalog already knows the table, so the script validates its rows.
2. The catalog entry is missing. The script checks RustFS before deciding
   whether it is safe to create a new table or whether existing Iceberg
   metadata must be registered back into the catalog.

This is a controlled, single-writer learning-lab recovery utility. It is
not a production concurrency-safe catalog recovery service.
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import boto3

from iceberg_lab.config import DEFAULT_CONFIG
from iceberg_lab.spark import create_spark_session

# Keep the logical catalog and table identifiers separate from the
# physical warehouse path. The catalog name is used by Spark SQL; the
# namespace/table path identifies the objects written to RustFS.
CATALOG_NAME = DEFAULT_CONFIG.default_catalog
NAMESPACE = "default"
TABLE_IDENTIFIER = f"{NAMESPACE}.customer"
TABLE_NAME = f"{CATALOG_NAME}.{TABLE_IDENTIFIER}"

EXPECTED_CUSTOMER_IDS = {1, 2, 3}
EXPECTED_FORMAT_VERSION = 2

TABLE_STORAGE_PREFIX = f"{NAMESPACE}/customer/"
TABLE_METADATA_PREFIX = f"{TABLE_STORAGE_PREFIX}metadata/"

SQL_FILE = (
    Path(__file__).resolve().parents[1]
    / "sql"
    / "create_customer_table.sql"
)


def load_sql_statements() -> list[str]:
    """Read the lab SQL file and split it into executable statements.

    The SQL file is the source of truth for table DDL and seed data. We
    remove standalone comment lines before splitting because this small
    lab loader is intentionally not a full SQL parser.
    """


    if not SQL_FILE.is_file():
        raise FileNotFoundError(f"SQL file not found: {SQL_FILE}")

    content = SQL_FILE.read_text(encoding="utf-8")
    content = re.sub(r"(?m)^\s*--.*$", "", content)

    statements = [
        statement.strip()
        for statement in content.split(";")
        if statement.strip()
    ]

    if not statements:
        raise RuntimeError(f"No SQL statements found in {SQL_FILE}")

    return statements


def get_warehouse_bucket() -> str:
    """Extract and validate the bucket name from the warehouse URI."""

    warehouse = urlparse(DEFAULT_CONFIG.warehouse_uri)

    if warehouse.scheme != "s3" or not warehouse.netloc:
        raise ValueError(
            "Expected warehouse_uri in s3://bucket/ format; "
            f"received: {DEFAULT_CONFIG.warehouse_uri}"
        )

    return warehouse.netloc


def create_s3_client() -> Any:
    """Create an authenticated S3 client for the local RustFS service."""

    access_key = os.getenv("AWS_ACCESS_KEY_ID")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")

    if not access_key or not secret_key:
        raise RuntimeError(
            "RustFS credentials are missing. Set AWS_ACCESS_KEY_ID and "
            "AWS_SECRET_ACCESS_KEY. Load infrastructure/docker/.env first."
        )

    return boto3.client(
        "s3",
        endpoint_url=DEFAULT_CONFIG.s3_endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=os.getenv("AWS_REGION", "us-east-1"),
    )


def table_storage_has_objects(s3_client: Any, bucket: str) -> bool:
    """Check whether the expected table storage prefix contains objects."""

    response = s3_client.list_objects_v2(
        Bucket=bucket,
        Prefix=TABLE_STORAGE_PREFIX,
        MaxKeys=1,
    )

    return bool(response.get("Contents"))


def find_latest_metadata_file(
    s3_client: Any,
    bucket: str,
) -> str | None:
    """Find and validate the latest Iceberg metadata JSON file.

    The selection uses Iceberg's last-updated-ms field rather than relying
    on S3 listing order or object LastModified timestamps.
    """

    # A paginator is necessary because a table can have more objects than
    # fit in one ListObjectsV2 response. Do not assume one page is complete.
    paginator = s3_client.get_paginator("list_objects_v2")
    metadata_versions: list[tuple[int, str, dict[str, Any]]] = []

    for page in paginator.paginate(
        Bucket=bucket,
        Prefix=TABLE_METADATA_PREFIX,
    ):
        for obj in page.get("Contents", []):
            key = obj["Key"]

            if not key.endswith(".metadata.json"):
                continue

            response = s3_client.get_object(
                Bucket=bucket,
                Key=key,
            )

            # Iceberg metadata JSON is the authoritative description of a
            # table version. Validate its location and format before using
            # it to reconnect a catalog entry to existing table storage.
            metadata = json.loads(response["Body"].read())

            metadata_location = metadata.get("location", "").rstrip("/")
            expected_location = (
                f"{DEFAULT_CONFIG.warehouse_uri.rstrip('/')}/"
                f"{NAMESPACE}/customer"
            ).rstrip("/")

            if metadata_location != expected_location:
                raise RuntimeError(
                    f"Unexpected table location in {key}: "
                    f"{metadata_location}. Expected {expected_location}."
                )

            if metadata.get("format-version") != EXPECTED_FORMAT_VERSION:
                raise RuntimeError(
                    f"Unexpected Iceberg format version in {key}: "
                    f"{metadata.get('format-version')}. "
                    f"Expected {EXPECTED_FORMAT_VERSION}."
                )

            table_uuid = metadata.get("table-uuid")
            last_updated_ms = metadata.get("last-updated-ms")

            if not table_uuid or not isinstance(last_updated_ms, int):
                raise RuntimeError(
                    f"Missing or invalid table UUID/last-updated-ms in {key}."
                )

            metadata_versions.append(
                (last_updated_ms, key, metadata)
            )

    if not metadata_versions:
        return None

    # All metadata versions in this table directory should belong to
    # the same Iceberg table.
    table_uuids = {
        metadata["table-uuid"]
        for _, _, metadata in metadata_versions
    }

    if len(table_uuids) != 1:
        raise RuntimeError(
            "Multiple Iceberg table UUIDs were found under the expected "
            f"storage prefix: {sorted(table_uuids)}. "
            "Refusing automatic catalog recovery."
        )

    # Select by Iceberg last-updated-ms, not object-store listing order or
    # S3 LastModified. The metadata timestamp describes the table metadata
    # version itself and is the field this recovery check is designed around.
    _, latest_key, latest_metadata = max(
        metadata_versions,
        key=lambda item: item[0],
    )

    current_snapshot_id = latest_metadata.get("current-snapshot-id")
    snapshots = latest_metadata.get("snapshots", [])

    if not isinstance(current_snapshot_id, int) or current_snapshot_id <= 0:
        raise RuntimeError(
            "The latest metadata file does not contain a valid current "
            f"snapshot ID: {current_snapshot_id}"
        )

    if not any(
        snapshot.get("snapshot-id") == current_snapshot_id
        for snapshot in snapshots
    ):
        raise RuntimeError(
            "The current snapshot ID is not present in the metadata "
            f"snapshot list: {current_snapshot_id}"
        )

    return f"s3://{bucket}/{latest_key}"


def register_existing_table(
    spark: Any,
    metadata_file: str,
) -> None:
    """Restore the REST Catalog entry from existing Iceberg metadata."""

    print("\nExisting Iceberg metadata found in RustFS.")
    print(f"Metadata file: {metadata_file}")
    print(f"Registering {TABLE_NAME} in the REST Catalog...")

    # The REST fixture may have lost the namespace as well as the table.
    spark.sql(
        f"CREATE NAMESPACE IF NOT EXISTS "
        f"{CATALOG_NAME}.{NAMESPACE}"
    )

    # Escape SQL string literals before constructing the CALL statement.
    table_literal = TABLE_IDENTIFIER.replace("'", "''")
    metadata_literal = metadata_file.replace("'", "''")

    # register_table tells the REST catalog to adopt an existing Iceberg
    # metadata file. It does not rewrite Parquet data or rebuild manifests;
    # it restores the catalog-to-metadata pointer for this table.
    result = spark.sql(
        f"""
        CALL {CATALOG_NAME}.system.register_table(
            table => '{table_literal}',
            metadata_file => '{metadata_literal}'
        )
        """
    )

    result.show(truncate=False)

    if not spark.catalog.tableExists(TABLE_NAME):
        raise RuntimeError(
            f"Catalog registration returned without making "
            f"{TABLE_NAME} accessible."
        )

    print("REST Catalog registration recovery: SUCCESS")


def prepare_table(spark: Any) -> bool:
    """Ensure the table is registered, recovering it if necessary.

    Returns True if the table was recovered from existing metadata.
    """

    if spark.catalog.tableExists(TABLE_NAME):
        print(f"Table {TABLE_NAME} is already registered.")
        return False

    print(f"Table {TABLE_NAME} is not registered.")
    print("Checking its RustFS storage location...")

    bucket = get_warehouse_bucket()
    s3_client = create_s3_client()

    # A missing catalog entry does not prove that the table is absent.
    # Check object storage first: recreating a table over existing files
    # could orphan or conflict with valid Iceberg metadata.
    if not table_storage_has_objects(s3_client, bucket):
        print("Table storage is empty. Safe to initialize the table.")
        return False

    metadata_file = find_latest_metadata_file(s3_client, bucket)

    if metadata_file is None:
        raise RuntimeError(
            f"Objects exist under s3://{bucket}/{TABLE_STORAGE_PREFIX}, "
            "but no valid Iceberg metadata JSON was found. "
            "Refusing to recreate the table."
        )

    register_existing_table(spark, metadata_file)
    return True


def execute_sql(spark: Any, recovered: bool) -> None:
    """Execute table DDL and initial inserts without duplicating records."""

    statements = load_sql_statements()

    for statement in statements:
        normalized = statement.lstrip().upper()

        # Recovery has already registered the existing table. Re-running
        # CREATE TABLE is unnecessary and could conflict with that state.
        if recovered and normalized.startswith("CREATE TABLE"):
            print("Skipping CREATE TABLE: existing table was recovered.")
            continue

        # Seed data is deliberately idempotent for the expected LAB-01
        # state: insert only into an empty table, skip the exact expected
        # row count, and stop for any unexpected partial population.
        if normalized.startswith("INSERT INTO"):
            existing_count = spark.table(TABLE_NAME).count()

            if existing_count == 0:
                print("Inserting initial customer records.")
                spark.sql(statement)

            elif existing_count == len(EXPECTED_CUSTOMER_IDS):
                print("Expected row count already exists. Skipping insert.")

            else:
                raise RuntimeError(
                    f"Unexpected existing row count: {existing_count}. "
                    "Inspect the table before proceeding."
                )

        else:
            spark.sql(statement)


def validate_table(spark: Any) -> None:
    """Validate the customer table row count and customer IDs."""

    df = spark.table(TABLE_NAME)

    actual_count = df.count()
    actual_ids = {
        row.customer_id
        for row in df.select("customer_id").collect()
    }

    if actual_count != len(EXPECTED_CUSTOMER_IDS):
        raise AssertionError(
            f"Expected {len(EXPECTED_CUSTOMER_IDS)} records, "
            f"found {actual_count}"
        )

    if actual_ids != EXPECTED_CUSTOMER_IDS:
        raise AssertionError(
            f"Expected customer IDs {EXPECTED_CUSTOMER_IDS}, "
            f"found {actual_ids}"
        )

    print("\nCustomer table contents:")
    df.orderBy("customer_id").show(truncate=False)

    print(f"Validated row count: {actual_count}")
    print(f"Validated customer IDs: {sorted(actual_ids)}")
    print("Customer table validation: SUCCESS")


def main() -> None:
    spark = create_spark_session(
        "LAB-01-Iceberg-Customer-Table",
    )

    try:
        print("Spark version:", spark.version)
        print("Executing SQL file:", SQL_FILE)

        recovered = prepare_table(spark)
        execute_sql(spark, recovered)
        validate_table(spark)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
