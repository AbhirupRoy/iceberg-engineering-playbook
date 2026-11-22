# Iceberg Engineering Playbook

A reproducible, local-first Apache Iceberg engineering curriculum and lab environment. The project is designed for hands-on learning on an Ubuntu Linux VM with approximately 16 GB RAM, without requiring AWS or paid cloud services.

## Start learning here

1. Read [the complete learning roadmap](docs/learning-roadmap.md), covering phases 0–14.
2. Check [the progress tracker](docs/progress-tracker.md) before every session.
3. Review [the documentation index](docs/README.md).
4. If setting up a new Ubuntu VM, follow the [fresh Linux development environment bootstrap](docs/setup/linux-development-environment.md).\n5. Follow the [LAB-01 complete guide](docs/labs/lab-01-complete-guide.md).
5. Review the [version matrix and architecture decisions](docs/architecture/version-matrix-and-decisions.md).

## Current lab

**LAB-01 — Docker Infrastructure & Iceberg Environment Bootstrap**

The local stack uses:
- Apache Iceberg 1.12.0
- Apache Spark / PySpark 3.5.9
- Scala 2.12
- Java 17
- Python 3.11.18
- RustFS 1.0.4
- Project Nessie 0.108.8 with RocksDB persistence
- Apache Iceberg REST fixture pinned by image digest
- Iceberg format V2 and Parquet data files

Spark runs in local mode on the host. RustFS, the REST fixture, and Nessie run in Docker Compose. RustFS is the local S3-compatible object store; no AWS account is required.

## Recommended commands

```bash
# Install the exact project dependencies from uv.lock.
make bootstrap

# Start containers only.
make up

# Recommended: wait for services, validate storage, prepare the table,
# and inspect the Iceberg table and metadata.
make lab-01-start

# Run code quality and tests.
make check

# Stop containers while preserving named data volumes.
make down
```

For routine shutdown, do not use `make destroy`. That target is explicitly destructive and requires `CONFIRM_DESTROY=YES`.

## Repository layout

- `docs/` — Linux workstation bootstrap, roadmap, progress tracker, architecture decisions, lab guides, engineering notes.
- `infrastructure/docker/` — Docker Compose infrastructure and local environment template.
- `config/spark/` — Spark and Iceberg runtime configuration.
- `src/iceberg_lab/` — shared Python configuration and Spark session factory.
- `labs/lab-01/` — scripts, SQL, and dated working-session records.
- `tests/` — automated validation.
- `versions/` — machine-readable version manifest.

## Engineering principles

- Preserve OS-managed Python; isolate project dependencies with pyenv and uv.
- Pin versions and keep `uv.lock` under version control.
- Keep infrastructure containerized and compute dependencies isolated.
- Explain the why behind commands, not just the command itself.
- Inspect Iceberg metadata and physical files; do not treat a successful SQL query as sufficient evidence.
- Distinguish specification guarantees from engine/catalog-specific behavior.
- Record troubleshooting discoveries as reusable engineering notes.
- Never mark a roadmap phase complete without its defined evidence.

See [docs/README.md](docs/README.md) for the documentation map and source policy.
