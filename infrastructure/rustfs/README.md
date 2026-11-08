# RustFS

RustFS is used as the object-store layer for the Iceberg lab.

## Purpose

- Serve S3-compatible storage locally
- Host Iceberg warehouse data
- Emulate a production-like object store for integration tests

## Notes

The lab expects a bucket-oriented object storage endpoint exposed on `localhost:9000`.
