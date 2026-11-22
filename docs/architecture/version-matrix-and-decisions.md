# LAB-01 Version Matrix and Architecture Decisions

Last reconciled: 2026-11-22

This is the decision record for the local learning environment. Do not change pins casually. Record evidence and migration impact before changing versions. The host installation sequence and the reasoning behind the selected toolchain are documented in the [Linux development environment bootstrap](../setup/linux-development-environment.md).

## 1. Approved version matrix

| Layer | Component | Approved value | Notes |
|---|---|---|---|
| Host | Ubuntu Linux VM | Existing host | Preserve OS-managed packages |
| OS Python | Ubuntu-managed | `/usr/bin/python3` (3.12.3 observed) | Preserve for OS tools |\n| Python manager | pyenv | 2.8.14-17-ge6669f0a observed | User-level interpreter selection |\n| Python | Python | 3.11.18 | pyenv and .python-version |
| Dependency manager | uv | 0.13.6 observed | Project .venv |\n| Git | Git | 2.43.0 observed | Host source control |\n| Docker | Docker Engine | 29.5.0 observed | Infrastructure only |\n| Compose | Docker Compose plugin | 5.6.1 observed | `docker compose` CLI |\n| Build tools | GCC / GNU Make | 13.3.0 / 4.3 observed | pyenv CPython build and Makefile targets |
| Python runtime | PySpark | 3.5.9 | Align with Spark runtime |
| Java | OpenJDK | 17 | Host Spark runtime |
| Scala binary | Scala | 2.12 | Encoded in runtime artifact |
| Iceberg | Apache Iceberg | 1.12.0 | Approved runtime |
| Spark runtime | iceberg-spark-runtime-3.5_2.12:1.12.0 | Spark 3.5 / Scala 2.12 |
| AWS IO bundle | iceberg-aws-bundle:1.12.0 | S3FileIO against local RustFS |
| Storage | RustFS | 1.0.4 | Local S3-compatible store |
| Bucket | warehouse | s3://warehouse/ | Path-style access |
| Catalog A | Apache REST fixture | Image pinned by digest | SQLite JDBC catalog |
| Catalog B | Project Nessie | 0.108.8 | Separate catalog experiment |
| Nessie persistence | RocksDB | Named volume | Persisted independently |
| Table format | Iceberg format | V2 | Do not infer V3 support |
| Data files | Parquet | Parquet | Table data format |
| Spark deployment | local | Host process | Docker for infrastructure |
| Memory target | ~16 GB | Resource constraint | Introduce engines progressively |

### Image pinning

REST fixture digest:
apache/iceberg-rest-fixture@sha256:db8de90b5b7693d4ac334c336f91d9bbe320d7b19f4f514d26de84cdfbcbfe8d

A digest identifies an immutable image artifact more precisely than a floating tag such as latest.

The amazon/aws-cli:2.32.15 image is only an S3 client against local RustFS. No AWS account or paid AWS resource is required.

## 2. Architecture decisions

### ADR-001 — Keep host OS clean

**Decision:** Preserve system Python; use pyenv 3.11.18, uv, project .venv, pyproject.toml, and uv.lock.

**Reason:** System Python is OS-managed. Global project packages create conflicts and reduce reproducibility.

**Consequence:** Use uv run --locked and make bootstrap; do not globally install PySpark/Iceberg.

### ADR-002 — Spark on host; infrastructure in Docker

**Decision:** Spark local mode runs on Ubuntu. RustFS, REST fixture, and Nessie run in Docker Compose.

**Reason:** Isolates compute dependencies from infrastructure and reduces container/resource footprint on a 16 GB VM.

**Consequence:** Host Spark uses published localhost ports; containers use Docker service names internally.

### ADR-003 — RustFS local object store

**Decision:** RustFS 1.0.4, S3 API, bucket warehouse, path-style access.

**Reason:** Reproducible object storage without AWS or paid cloud.

**Consequence:** Host and container clients use different endpoint hostnames and appropriate credentials/config.

### ADR-004 — REST fixture and Nessie are separate catalog experiments

**Decision:** Keep Apache REST fixture and Project Nessie as separate services/configurations.

**Reason:** Learn REST protocol and Nessie's versioned catalog model independently.

**Consequence:** Never treat REST fixture state as Nessie state.

### ADR-005 — REST fixture SQLite is container-local

**Decision:** Treat /tmp/iceberg_catalog.db inside REST container as ephemeral across container recreation.

**Evidence:** Recreating REST container removed registration while RustFS metadata/data remained; recovery registered the table from existing metadata JSON.

**Consequence:** This fixture is for learning/integration testing, not a durable production catalog. docker restart preserves writable layer; container recreation replaces it.

### ADR-006 — Nessie uses persistent RocksDB volume

**Decision:** Persist Nessie RocksDB on a named volume and initialize permissions with a one-shot volume-init container.

**Evidence:** A branch and namespace survived Nessie restart with the same HEAD hash; a volume permission failure was resolved through ownership initialization.

**Consequence:** Preserve the volume during normal shutdown. Authentication/authorization is disabled only for local learning.

### ADR-007 — Iceberg V2 and Parquet for LAB-01

**Decision:** Use format version 2 and Parquet data files.

**Reason:** Stable baseline for snapshots, manifests, evolution, and row-level delete learning.

**Consequence:** Later format versions are separate roadmap topics; check engine/catalog support.

### ADR-008 — Spark/Iceberg/Scala are a compatibility unit

**Decision:** Spark/PySpark 3.5.9, Scala 2.12, Iceberg 1.12.0, Java 17.

**Reason:** Runtime artifact suffix and binary compatibility matter.

**Consequence:** Change these together only after a compatibility review and tests.

### ADR-009 — Safe lifecycle commands

**Decision:** make down preserves volumes; make destroy CONFIRM_DESTROY=YES is destructive.

**Reason:** Routine shutdown must not erase warehouse or Nessie state.

**Consequence:** Verify volumes after shutdown; never use docker compose down -v for routine cleanup.

### ADR-010 — Readiness-aware startup

**Decision:** Keep make up infrastructure-only; make lab-01-start performs readiness, storage validation, table preparation/recovery, and inspection.

**Reason:** Container Running does not prove application readiness or successful Iceberg operations.

**Consequence:** Requires curl, stops at first failure, supports timeout/polling overrides.

## 3. Persistence map

| State | Location | Lifecycle |
|---|---|---|
| Iceberg metadata JSON, manifests, Parquet files | RustFS bucket warehouse on named volume | Persists across container recreation unless volume deleted |
| REST fixture SQLite catalog | /tmp/iceberg_catalog.db in REST container | Survives docker restart; lost on container recreation |
| Nessie database | RocksDB path on named volume | Persists while volume retained |
| Python environment | Host repository .venv | Independent of Docker |
| Spark JAR cache | Host Ivy/cache directories | Host cache, not table data |
| Credentials | infrastructure/docker/.env | Host file, ignored by Git |

## 4. Version-change procedure

1. State the concrete reason: security, bug, feature, or compatibility.
2. Identify affected components and binary/API boundaries.
3. Consult official release notes and documentation.
4. Update version manifest, dependency declarations/lockfile, Compose images, and Spark config together where applicable.
5. Rebuild without deleting persistent data unless reset is required and approved.
6. Run lint, tests, startup, table read/write, and physical inspection.
7. Record old/new versions, impact, evidence, and rollback procedure.

## 5. Local-only limitations

- REST fixture is not configured as a durable production catalog.
- Nessie authentication/authorization is disabled; never copy this security posture to production.
- Local Spark mode is not a distributed production deployment.
- Recovery helper assumes one writer and is not a production catalog repair service.
- Local RustFS compatibility does not prove every AWS S3 behavior.
