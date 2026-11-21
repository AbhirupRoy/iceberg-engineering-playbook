#!/usr/bin/env python3

"""Create and validate the LAB-01 Iceberg customer table."""

from __future__ import annotations

import os
import re
from pathlib import Path
from urllib.parse import urlparse

import boto3
from pyspark.sql import SparkSession

from iceberg_lab.config import DEFAULT_CONFIG
from iceberg_lab.spark import create_spark_session

TABLE_NAME = "demo.default.customer"
EXPECTED_CUSTOMER_IDS = {1, 2, 3}

# Matches the default Iceberg table location created by the LAB-01 SQL.
TABLE_STORAGE_PREFIX = "default/customer/"

SQL_FILE = (
    Path(__file__).resolve().parents[1]
    / "sql"
    / "create_customer_table.sql"
)


def load_sql_statements() -> list[str]:
    """Load SQL statements, removing standalone SQL comment lines."""

    if not SQL_FILE.is_file():
        raise FileNotFoundError(f"SQL file not found: {SQL_FILE}")

    content = SQL_FILE.read_text(encoding="utf-8")

    # Remove full-line SQL comments before splitting statements.
    content = re.sub(r"(?m)^\s*--.*$", "", content)

    statements = [
        statement.strip()
        for statement in content.split(";")
        if statement.strip()
    ]

    if not statements:
        raise RuntimeError(f"No SQL statements found in {SQL_FILE}")

    return statements


def table_storage_has_objects() -> bool:
    """Check whether the expected table location already has S3 objects."""

    warehouse = urlparse(DEFAULT_CONFIG.warehouse_uri)

    if warehouse.scheme != "s3" or not warehouse.netloc:
        raise ValueError(
            "Expected warehouse_uri in s3://bucket/ format; "
            f"received: {DEFAULT_CONFIG.warehouse_uri}"
        )

    bucket = os.getenv("S3_BUCKET", warehouse.netloc)
    access_key = os.getenv("AWS_ACCESS_KEY_ID")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")

    if not access_key or not secret_key:
        raise RuntimeError(
            "Cannot safely check the table storage location. Set "
            "AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY before running "
            "this script. Load infrastructure/docker/.env first."
        )

    s3 = boto3.client(
        "s3",
        endpoint_url=DEFAULT_CONFIG.s3_endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=os.getenv("AWS_REGION", "us-east-1"),
    )

    response = s3.list_objects_v2(
        Bucket=bucket,
        Prefix=TABLE_STORAGE_PREFIX,
        MaxKeys=1,
    )

    return bool(response.get("Contents"))


def execute_sql(spark: SparkSession) -> None:
    """Create the table when safe and avoid duplicate initial inserts."""

    statements = load_sql_statements()
    table_exists = spark.catalog.tableExists(TABLE_NAME)

    if not table_exists:
        print(f"Table {TABLE_NAME} is not registered in the catalog.")
        print("Checking its expected RustFS storage location...")

        if table_storage_has_objects():
            raise RuntimeError(
                f"Storage objects already exist under "
                f"s3://{os.getenv('S3_BUCKET', 'warehouse')}/"
                f"{TABLE_STORAGE_PREFIX}, but {TABLE_NAME} is not registered "
                "in the REST catalog. Refusing to recreate the table. "
                "Inspect the existing Iceberg metadata and recover the "
                "catalog registration deliberately."
            )

        print("Storage location is empty. Safe to initialize the table.")

    for statement in statements:
        normalized = statement.lstrip().upper()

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


def validate_table(spark: SparkSession) -> None:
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

        execute_sql(spark)
        validate_table(spark)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()