# Apache Iceberg Engineering Learning Roadmap

Canonical curriculum for this repository. The roadmap tracks knowledge outcomes; practical labs are separate execution vehicles. Update this file and docs/progress-tracker.md whenever status or scope changes.

## How to use this roadmap

1. Follow phases in prerequisite order.
2. For each topic: understand the business problem, read official documentation/specification, explain metadata and file mechanics, implement a reproducible POC, inspect physical artifacts, test failure cases, and document the result.
3. Update status only when evidence exists. A successful command alone is not proof of completion.
4. Track conceptual phases and practical labs independently.
5. Separate specification guarantees from engine/catalog behavior. A feature in the specification is not automatically supported by every engine.

Status vocabulary: Not Started, In Progress, Validated, Blocked, Deferred.

### Required evidence for each major topic

- Business problem and use case.
- Conceptual architecture and component responsibilities.
- Specification guarantees versus engine-specific behavior.
- Read/write/commit execution flow.
- Complete runnable implementation with pinned versions.
- Physical inspection: metadata JSON, manifest list, manifests, snapshots, data/delete files, object-store layout as relevant.
- Positive assertions and failure-path tests.
- Troubleshooting, operational implications, cleanup, and README-style notes.
- Official documentation/source links and explicit version scope.

## Phase 0 — Engineering environment and reproducibility

Goal: build a controlled, reproducible engineering workstation and repository.

| ID | Learning objective | Practical evidence |
|---|---|---|
| P0.1 | Repository layout, Git workflow, documentation conventions | Repository README, docs index, repeatable lab template |
| P0.2 | Python isolation: pyenv, uv, virtual environments, dependency groups, lockfiles | Python 3.11.18, project .venv, locked uv sync |
| P0.3 | Java/Scala/Spark compatibility and classpath fundamentals | Java 17, Spark 3.5.9, Scala 2.12 matrix |
| P0.4 | Docker Compose, networks, health checks, volumes, lifecycle | RustFS, REST fixture, Nessie lifecycle |
| P0.5 | Version pinning, image digests, configuration, secrets | Version manifest and ignored local .env |
| P0.6 | Automated validation, linting, tests, session checkpoints | Ruff, pytest, startup validation |

Current state: validated for the approved LAB-01 environment. See the LAB-01 guide.

## Phase 1 — Table-format architecture and Iceberg model

Goal: understand why a table format exists and how Iceberg separates logical tables from physical files.

| ID | Learning objective | Required investigation |
|---|---|---|
| P1.1 | Files versus tables; limitations of directory-based data lakes | Compare raw Parquet directory reads with catalogued table reads |
| P1.2 | Table format versus catalog, compute engine, and object store | Draw component boundaries and request flows |
| P1.3 | Table identity, location, metadata pointer, catalog registration | Trace table identifier to current metadata file |
| P1.4 | Atomic commits, snapshot isolation, immutable metadata | Explain reader consistency during concurrent commits |
| P1.5 | Specification, format versions, compatibility, feature negotiation | Map specification requirements to pinned engine implementation |

Exit: explain an Iceberg table as a metadata-governed table, not merely a folder of Parquet files.

## Phase 2 — Metadata architecture and physical internals

| ID | Learning objective | Required investigation |
|---|---|---|
| P2.1 | Table metadata JSON: schemas, specs, sort orders, properties, refs, snapshots | Compare metadata JSON across commits |
| P2.2 | Field IDs and schema identity | Trace IDs across rename/reorder/add/drop |
| P2.3 | Snapshots, ancestry, sequence numbers, timestamps | Reconstruct commit history |
| P2.4 | Manifest lists and manifest Avro files | Trace snapshot → manifest list → manifest → files |
| P2.5 | File metrics, partition tuples, bounds, null/value counts | Explain pruning metadata |
| P2.6 | Metadata versioning, metadata log, metadata pointer | Relate metadata JSON versions to commits |
| P2.7 | Commit lifecycle and optimistic concurrency | Trace validation, metadata creation, catalog pointer update, conflict/retry |

Exit: given a metadata JSON file, locate its current snapshot and trace manifests and data files.

## Phase 3 — Table creation, reads, writes, and file formats

| ID | Learning objective | Required investigation |
|---|---|---|
| P3.1 | Namespaces, identifiers, locations, table properties | Create tables with Spark SQL and PySpark |
| P3.2 | Append and overwrite semantics | Compare append, dynamic overwrite, overwrite-by-filter |
| P3.3 | Parquet/Avro/ORC roles | Identify formats used by data and metadata layers |
| P3.4 | Spark write distribution, tasks, commit | Relate task output to data files/manifests |
| P3.5 | Read planning and snapshot selection | Explain file selection for a query |
| P3.6 | Metadata tables: snapshots, history, files, manifests, entries | Cross-check SQL with physical artifacts |

## Phase 4 — Schema evolution

| ID | Learning objective | Required investigation |
|---|---|---|
| P4.1 | Add, drop, rename, reorder, widen columns | Inspect schema/field IDs after each operation |
| P4.2 | Field IDs versus names and positional schemas | Demonstrate stable identity |
| P4.3 | Type promotion and incompatible changes | Test accepted and rejected changes |
| P4.4 | Nested structs, lists, maps, nested evolution | Inspect nested field IDs |
| P4.5 | Cross-engine schema compatibility | Compare Spark and PyIceberg behavior |

## Phase 5 — Partitioning and partition evolution

| ID | Learning objective | Required investigation |
|---|---|---|
| P5.1 | Identity, bucket, truncate, year, month, day, hour transforms | Calculate expected partition values |
| P5.2 | Hidden partitioning and predicate projection | Show timestamp predicate pruning day partitions |
| P5.3 | Partition field IDs and spec IDs | Inspect manifests and partition tuples |
| P5.4 | Partition evolution | Change spec and read old/new files together |
| P5.5 | Partition design and high-cardinality pitfalls | Compare pruning, file counts, write distribution |

## Phase 6 — Snapshots, time travel, branches, tags, and WAP

| ID | Learning objective | Required investigation |
|---|---|---|
| P6.1 | Snapshot creation and ancestry | Build multi-commit history |
| P6.2 | Time travel by snapshot ID and timestamp | Query historical states |
| P6.3 | Rollback and set-current-snapshot | Compare rollback with a new commit |
| P6.4 | Branches and tags | Create refs, inspect retention, query referenced snapshots |
| P6.5 | Write-Audit-Publish | Stage, validate, publish writes |
| P6.6 | Snapshot retention and reference lifecycle | Analyze retention interactions |

## Phase 7 — Row-level deletes and update mechanics

| ID | Learning objective | Required investigation |
|---|---|---|
| P7.1 | Copy-on-Write versus Merge-on-Read | Compare files for equivalent updates/deletes |
| P7.2 | Position deletes | Trace file path and row position |
| P7.3 | Equality deletes | Inspect equality field IDs and sequence semantics |
| P7.4 | Delete applicability and sequence numbers | Explain which deletes apply to which data files |
| P7.5 | Delete-file compaction and read amplification | Inspect before/after maintenance |
| P7.6 | Deletion vectors and format support | Verify specification/release/engine support; never assume |

## Phase 8 — MERGE, UPDATE, DELETE, and CDC engineering

| ID | Learning objective | Required investigation |
|---|---|---|
| P8.1 | Spark MERGE INTO semantics | Deterministic customer/order examples |
| P8.2 | CDC ordering, keys, deduplication, idempotency | Replay duplicate/out-of-order events |
| P8.3 | Deletes, updates, late events, tombstones | Assert current state and history |
| P8.4 | SCD Type 1 and Type 2 | Effective-date behavior |
| P8.5 | Batch restart, checkpoints, exactly-once claims | Separate engine guarantees from application idempotency |
| P8.6 | Concurrent writers and conflict recovery | Simulate commits and bounded retries |

## Phase 9 — Metadata tables, query planning, observability

| ID | Learning objective | Required investigation |
|---|---|---|
| P9.1 | snapshots, history, files, manifests, entries, partitions | Cross-check SQL and Avro/JSON |
| P9.2 | Planning pipeline and manifest evaluation | Trace predicate/partition pruning |
| P9.3 | Metrics-based file pruning | Compare selected files with metrics |
| P9.4 | Metadata growth and manifest fan-out | Quantify planning overhead |
| P9.5 | Operational metrics and alerts | Snapshot age, orphan files, small files, commit failures |

## Phase 10 — Performance engineering

| ID | Learning objective | Required investigation |
|---|---|---|
| P10.1 | File sizing and small-file problem | Compare file count and sizes |
| P10.2 | Distribution modes: none, hash, range | Verify exact Spark/Iceberg behavior |
| P10.3 | Sorting and sort orders | Compare locality, metrics, scan performance |
| P10.4 | Partition pruning, pushdown, projection | Inspect plans and selected files |
| P10.5 | Shuffle, parallelism, task sizing, skew | Measure task/file distribution |
| P10.6 | Benchmark methodology | Repeatable data, warm/cold runs, limitations |

## Phase 11 — Maintenance and lifecycle operations

| ID | Learning objective | Required investigation |
|---|---|---|
| P11.1 | Data-file compaction / rewrite_data_files | Inspect snapshot and file changes |
| P11.2 | Manifest rewriting / rewrite_manifests | Compare manifest count/planning |
| P11.3 | Snapshot expiration | Validate retained refs and removed metadata |
| P11.4 | Orphan detection/removal | Reachability, age thresholds, safety windows |
| P11.5 | Delete-file rewriting and scheduling | Measure read amplification |
| P11.6 | Maintenance concurrency and retries | Test alongside readers/writers |

## Phase 12 — Catalog architecture, REST, and Nessie

| ID | Learning objective | Required investigation |
|---|---|---|
| P12.1 | Hadoop, Hive Metastore, REST, Nessie models | Compare metadata pointer ownership |
| P12.2 | Iceberg REST protocol | Inspect config, load, create, commit, error responses |
| P12.3 | REST auth, signing, credential vending, storage config | Verify selected implementation/version |
| P12.4 | Nessie refs, branches, tags, commits, content keys | Trace metadata pointer through Nessie |
| P12.5 | Multi-table transactions and consistency boundaries | Separate catalog capability from engine support |
| P12.6 | Catalog persistence, backup, recovery, migration | Compare catalog DB with object-store artifacts |

## Phase 13 — Multi-engine and streaming interoperability

| ID | Learning objective | Required investigation |
|---|---|---|
| P13.1 | PyIceberg APIs | Read/mutate table from Python |
| P13.2 | Trino reads/writes | Validate cross-engine visibility |
| P13.3 | Flink batch/streaming | Checkpoints, commits, writer behavior |
| P13.4 | Spark Structured Streaming | Supported streaming semantics |
| P13.5 | Kafka-to-Iceberg ingestion | Event ingestion and replay safety |
| P13.6 | Cross-engine feature compatibility | Exact-version capability matrix |

## Phase 14 — Production architecture, security, reliability, migration, specification evolution

| ID | Learning objective | Required investigation |
|---|---|---|
| P14.1 | Production reference architecture and workload isolation | Batch, streaming, catalog, storage, governance boundaries |
| P14.2 | Identity, authorization, secrets, network controls | Replace local unauthenticated defaults |
| P14.3 | Encryption and key management | Separate object-store and table-format responsibilities |
| P14.4 | Concurrency, retries, idempotency, disaster recovery | Failure matrix and recovery procedures |
| P14.5 | Governance, schema ownership, quality, lineage, audit | Platform controls and ownership |
| P14.6 | Migration from Hive-style and other lake formats | Validation, cutover, rollback |
| P14.7 | Iceberg V3 and later specification evolution | Track specification and implementation separately |
| P14.8 | Future versions including V4 when defined/released | Distinguish draft/proposed/unreleased from stable |

## Practical lab register — independent from phase status

| Lab | Scope | Phase coverage | Status |
|---|---|---|---|
| LAB-01 | Docker Infrastructure & Iceberg Environment Bootstrap | Phases 0–3 foundations | In Progress: startup and tests passed; final shutdown/checkpoint pending |
| LAB-02 | Reserved for next foundational metadata/architecture POC | To be finalized after LAB-01 review | Not Started |
| LAB-03–LAB-08 | Schema evolution, partitioning, snapshots/references | Phases 4–6 | Not Started |
| LAB-09 | Row-level changes, deletes, CDC | Phases 7–8 | Not Started |
| LAB-10–LAB-14 | Metadata/observability, performance, maintenance, operations | Phases 9–11 | Not Started |
| LAB-15 | Catalog depth, interoperability, streaming, production capstone | Phases 12–14 | Not Started |

The phase coverage is the agreed high-level mapping. Detailed objectives for LAB-02 through LAB-15 will be designed when those labs are reached; do not fabricate completed work.

## Source policy

1. Official [Apache Iceberg documentation](https://iceberg.apache.org/)
2. [Iceberg specification](https://iceberg.apache.org/spec/)
3. [Apache Iceberg source](https://github.com/apache/iceberg)
4. Official Spark documentation
5. Official Nessie, Trino, Flink, and PyIceberg documentation
6. Reputable engineering blogs, talks, and community discussions as supplements

For version-sensitive claims, record specification status, Iceberg version, engine/runtime, catalog implementation/version, maturity status, and evidence.

## Related documents

- [Progress tracker](progress-tracker.md)
- [Version matrix and decisions](architecture/version-matrix-and-decisions.md)
- [LAB-01 complete guide](labs/lab-01-complete-guide.md)
- [Engineering notes](engineering-notes/README.md)
