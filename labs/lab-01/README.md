# LAB-01 — Docker Infrastructure & Iceberg Environment Bootstrap

This directory contains the executable LAB-01 assets and dated working-session records.

## Start here

The student-facing, step-by-step instructions are maintained in:
- [Complete LAB-01 guide](../../docs/labs/lab-01-complete-guide.md)
- [Code walkthrough](../../docs/labs/lab-01-code-walkthrough.md)
- [Learning roadmap](../../docs/learning-roadmap.md)
- [Project progress tracker](../../docs/progress-tracker.md)

## Recommended workflow

```bash
# Start services, wait for application readiness, validate RustFS,
# create/recover the sample table, and inspect the table metadata.
make lab-01-start

# Run lint and automated tests.
make check

# Stop containers but preserve persistent named volumes.
make down
```

## Executable assets

| Path | Responsibility |
|---|---|
| scripts/validate_rustfs.py | Validate local S3-compatible endpoint, credentials, bucket, and listing permission |
| scripts/create_iceberg_table.py | Create/recover the customer table and assert expected rows |
| scripts/inspect_table.py | Inspect RustFS objects, metadata JSON, Spark table, and metadata tables |
| sql/create_customer_table.sql | Declarative namespace/table definition and deterministic sample rows |

Shared configuration and Spark session creation live in src/iceberg_lab/. Infrastructure is in infrastructure/docker/; Spark/Iceberg settings are in config/spark/.

## Scope and assumptions

- Active Spark catalog: REST catalog named demo.
- Table: demo.default.customer.
- Object store: RustFS bucket warehouse.
- Table format version: 2; data files: Parquet.
- Recovery utility is intended for this single-writer local learning lab, not production catalog repair.
- Nessie is a separate catalog experiment, not the REST fixture's backing database.
- Do not use destructive volume-removal commands for routine shutdown.

See the complete guide for prerequisites, explanations, validation outputs, troubleshooting, and safe shutdown.
