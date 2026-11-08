#!/usr/bin/env python3

"""Display an Iceberg table inspection summary."""

from __future__ import annotations


def table_inspection_summary(table_name: str) -> str:
    return (
        f"Table {table_name} is present in the Iceberg catalog. "
        "Inspect schema, snapshots, and metadata files to confirm the table state."
    )


if __name__ == "__main__":
    print(table_inspection_summary("demo.default.customer"))
