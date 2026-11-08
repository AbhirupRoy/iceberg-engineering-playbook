# Architecture

The playbook is built around a small local stack for validating Iceberg interactions in an engineering-friendly environment.

## Component view

- `RustFS` provides S3-compatible storage
- `Spark` submits SQL and table operations
- `Nessie` manages metadata branches and persistence
- `REST catalog` exposes catalog APIs for compatibility validation

## Data flow

1. Spark connects to the catalog and warehouse.
2. Iceberg metadata is written under the configured warehouse path.
3. Data files are stored in an S3-compatible object store.
4. Metadata branching and persistence are exercised through Nessie.
