# ADR-001: Lab 01 architecture

- Status: Accepted
- Date: 2026-11-01

## Context

The lab needs a local, reproducible environment to exercise Iceberg workflows without requiring a full cloud deployment.

## Decision

Use a minimal local stack composed of:

- Spark for SQL execution
- RustFS for S3-compatible object storage
- Nessie for metadata branch operations
- Local scripts and test fixtures for validation

## Consequences

- Easy to bootstrap locally
- Good for labs and demos
- Requires Docker and Python tooling on the host
