# Lab 01 - Iceberg Fundamentals

This lab introduces the core workflow for creating and validating an Iceberg table backed by a local object-store and catalog stack.

## Objectives

- Start the local stack
- Create a Spark catalog and Iceberg table
- Validate object-store connectivity
- Inspect generated metadata and table state

## Typical workflow

1. Run `make up`
2. Validate storage availability via the Python helper script
3. Create the customer table using SQL or Python
4. Inspect table metadata and schema

## Files

- `scripts/create_iceberg_table.py`
- `scripts/inspect_table.py`
- `scripts/validate_rustfs.py`
- `sql/create_customer_table.sql`
