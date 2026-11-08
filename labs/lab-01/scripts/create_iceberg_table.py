#!/usr/bin/env python3

"""Create a simple Iceberg table using Spark-compatible SQL."""

from __future__ import annotations


def build_table_sql() -> str:
    return """
    CREATE TABLE IF NOT EXISTS demo.default.customer (
        customer_id BIGINT,
        first_name STRING,
        last_name STRING,
        email STRING,
        signup_ts TIMESTAMP,
        is_active BOOLEAN
    )
    USING iceberg
    PARTITIONED BY (days(signup_ts));
    """.strip()


if __name__ == "__main__":
    print(build_table_sql())
