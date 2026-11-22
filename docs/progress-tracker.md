# Apache Iceberg Learning Progress Tracker

Last reconciled: 2026-11-22

This is the operational companion to the [learning roadmap](learning-roadmap.md). Track conceptual phases and practical labs separately.

## Current status

- LAB-01 automated startup and validation: **PASS**
- Ruff: **PASS**
- Pytest: **14 passed in 26.23 seconds**
- Final safe shutdown and persistent-volume verification: **Pending**
- Do not begin the next technical topic until documentation consolidation and LAB-01 closure are complete.

## Documentation consolidation

**Status: Knowledge base committed**

- [x] Canonical phases 0–14 roadmap checked in.
- [x] Progress tracker and LAB-01 evidence reconciled.
- [x] Version matrix and architecture decisions documented.
- [x] Sequential LAB-01 operating guide added.
- [x] File-by-file code walkthrough added.
- [x] Makefile and environment/persistence engineering notes added.
- [x] Fresh Ubuntu development environment bootstrap guide consolidated with the chosen host/Python/Java/Docker/Spark setup path.
- [x] Root README and LAB-01 README linked to the documentation entry points.

Remaining documentation work will continue as new labs are implemented; these documents are a living knowledge base, not a one-time final artifact.

## Approved environment baseline

| Area | Baseline | Status |
|---|---|---|
| Python | 3.11.18 via pyenv / .python-version | Validated |
| Dependency management | uv, pyproject.toml, uv.lock, .venv | Validated |
| Java | OpenJDK 17 | Validated |
| Spark / PySpark | 3.5.9, local mode | Validated |
| Scala | 2.12 | Validated |
| Iceberg | 1.12.0 | Validated |
| Table format / data format | V2 / Parquet | Validated |
| RustFS | 1.0.4, S3-compatible, warehouse bucket | Validated |
| REST Catalog | Apache REST fixture pinned by digest | Validated; SQLite state is container-local |
| Nessie | 0.108.8, RocksDB, branch main | Persistence manually verified |
| Deployment | Spark on host; infrastructure in Docker | Validated |
| Memory | Approximately 16 GB | Design constraint |

See [Linux environment bootstrap](setup/linux-development-environment.md), [version matrix and decisions](architecture/version-matrix-and-decisions.md), [LAB-01 operating guide](labs/lab-01-complete-guide.md), and [code walkthrough](labs/lab-01-code-walkthrough.md).

## Phase status

| Phase | Topic | Status | Evidence / next action |
|---|---|---|---|
| 0 | Environment and reproducibility | **Validated** | Isolation, pins, Docker lifecycle, readiness, lint and tests |
| 1 | Table-format architecture | In Progress | Basic architecture exercised; formal concept/diagram lesson remains |
| 2 | Metadata architecture and physical internals | In Progress | JSON, metadata log, snapshot, manifests and object-store inspection done; dedicated deep dive remains |
| 3 | Table creation, reads, writes, formats | **Validated at LAB-01 foundation level** | Customer table created/recovered/read; Parquet and metadata inspected |
| 4 | Schema evolution | Not Started | Design LAB-03+ |
| 5 | Partitioning and evolution | Not Started | days(signup_ts) is an initial example, not phase completion |
| 6 | Snapshots/time travel/branches/tags/WAP | Not Started | Snapshot observed; semantics and POC remain |
| 7 | Row-level deletes and update mechanics | Not Started | LAB-09 |
| 8 | MERGE/UPDATE/DELETE/CDC | Not Started | LAB-09 |
| 9 | Metadata tables/planning/observability | Not Started | Initial inspection is groundwork only |
| 10 | Performance engineering | Not Started | Await foundational POCs |
| 11 | Maintenance/lifecycle | Not Started | Await foundational POCs |
| 12 | Catalog architecture/REST/Nessie | In Progress | REST fixture and Nessie persistence demonstrated; protocol comparison remains |
| 13 | Multi-engine/streaming | Not Started | Introduce Trino, Flink, PyIceberg, Kafka progressively |
| 14 | Production/security/reliability/migration/spec evolution | Not Started | Capstone after prerequisites |

## Practical lab status

| Lab | Coverage | Status |
|---|---|---|
| LAB-01 | Phases 0–3 foundations | In Progress: technical workflow/tests passed; shutdown verification pending |
| LAB-02 | Foundational follow-up, scope TBD | Not Started |
| LAB-03–08 | Phases 4–6 | Not Started |
| LAB-09 | Phases 7–8 | Not Started |
| LAB-10–14 | Phases 9–11 | Not Started |
| LAB-15 | Phases 12–14 | Not Started |

## LAB-01 checklist

- [x] Repository structure and version manifest established.
- [x] Python 3.11.18 isolated with pyenv and uv.
- [x] Java 17 and Spark/PySpark 3.5.9 validated.
- [x] RustFS and warehouse bucket validated.
- [x] REST fixture endpoint validated.
- [x] Nessie 0.108.8 endpoint validated.
- [x] Nessie RocksDB persistence verified across restart.
- [x] Spark connected to Iceberg 1.12.0 REST catalog.
- [x] Customer table created/read; three records asserted.
- [x] RustFS Iceberg metadata and Parquet objects inspected.
- [x] REST catalog registration recovery demonstrated after container recreation.
- [x] make lab-01-start readiness/storage/table/inspection workflow passed.
- [x] Makefile shell-variable expansion issue fixed and documented.
- [x] Ruff passed on 2026-11-22.
- [x] Pytest: 14 passed in 26.23 seconds on 2026-11-22.
- [ ] Run make down; verify containers are removed and docker_rustfs_data / docker_nessie_data remain.
- [ ] Record final LAB-01 closure.

## Operational findings

1. docker compose up -d starts containers; it does not prove application readiness. Use make lab-01-start.
2. REST fixture SQLite state is at /tmp/iceberg_catalog.db inside the REST container. Container recreation can lose catalog registration while RustFS retains table metadata and data.
3. Nessie uses a separate RocksDB named volume.
4. make down preserves volumes. make destroy CONFIRM_DESTROY=YES deletes persistent data.
5. GNU Make expands recipe variables before the shell. Make variables use the parenthesized Make syntax; shell variables use a doubled dollar sign followed by a braced name in recipes.
6. RustFS validator's Objects returned: 1 is the response count from its list check, not a count of all Iceberg table objects.

## Decisions and unresolved items

- Do not change approved version pins without a concrete compatibility/security reason and updated compatibility assessment.
- REST fixture and Nessie are separate catalog experiments.
- Recovery script is a local single-writer learning utility, not a production catalog repair service.
- Nessie authentication/authorization is disabled for this local lab only.
- Deep-dive lessons for metadata internals, schema evolution, partition evolution, snapshots, and row-level changes remain on the roadmap.

## Session log

| Date | Session | Outcome |
|---|---|---|
| 2026-11-12 | LAB-01 environment/table bootstrap | Python/Spark/Iceberg setup and initial table integration |
| 2026-11-21 | LAB-01 metadata/Nessie/tests | Metadata investigation, RocksDB persistence, REST recovery, 14-test baseline |
| 2026-11-22 | LAB-01 startup automation | lab-01-start passed; Makefile gotcha fixed; Ruff and 14 pytest tests passed |

Update this tracker after each meaningful session. A phase is not complete just because one lab command succeeded.
