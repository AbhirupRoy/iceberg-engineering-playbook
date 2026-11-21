#!/usr/bin/env python3

"""Create and validate the LAB-01 Iceberg customer table."""

from __future__ import annotations

from pathlib import Path

from pyspark.sql import SparkSession


TABLE_NAME = "demo.default.customer"
EXPECTED_CUSTOMER_IDS = {1, 2, 3}

SQL_FILE = (
    Path(__file__).resolve().parents[1]
    / "sql"
    / "create_customer_table.sql"
)


def load_sql_statements() -> list[str]:
    """Load SQL statements from the LAB-01 SQL file."""

    if not SQL_FILE.exists():
        raise FileNotFoundError(f"SQL file not found: {SQL_FILE}")

    content = SQL_FILE.read_text(encoding="utf-8")

    return [
        statement.strip()
        for statement in content.split(";")
        if statement.strip()
    ]


def execute_sql(spark: SparkSession) -> None:
    """Execute SQL statements and avoid duplicate initial inserts."""

    for statement in load_sql_statements():
        normalized = statement.lstrip().upper()

        if normalized.startswith("INSERT INTO"):
            existing_count = spark.table(TABLE_NAME).count()

            if existing_count == 0:
                print("Inserting initial customer records.")
                spark.sql(statement)

            elif existing_count == len(EXPECTED_CUSTOMER_IDS):
                print("Expected records already exist. Skipping insert.")

            else:
                raise RuntimeError(
                    f"Unexpected existing row count: {existing_count}. "
                    "Inspect the table before proceeding."
                )

        else:
            spark.sql(statement)


def validate_table(spark: SparkSession) -> None:
    """Validate the table contents."""

    df = spark.table(TABLE_NAME)

    actual_count = df.count()

    actual_ids = {
        row.customer_id
        for row in df.select("customer_id").collect()
    }

    if actual_count != len(EXPECTED_CUSTOMER_IDS):
        raise AssertionError(
            f"Expected 3 records, found {actual_count}"
        )

    if actual_ids != EXPECTED_CUSTOMER_IDS:
        raise AssertionError(
            f"Unexpected customer IDs: {actual_ids}"
        )

    print("\nCustomer table contents:")
    df.orderBy("customer_id").show(truncate=False)

    print(f"Validated row count: {actual_count}")
    print("Customer table validation: SUCCESS")


def main() -> None:
    spark = (
        SparkSession.builder
        .appName("LAB-01-Iceberg-Customer-Table")
        .master("local[*]")
        .getOrCreate()
    )

    try:
        spark.sparkContext.setLogLevel("WARN")

        print("Spark version:", spark.version)
        print("Executing SQL file:", SQL_FILE)

        execute_sql(spark)
        validate_table(spark)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()