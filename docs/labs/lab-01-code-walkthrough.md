# LAB-01 Code Walkthrough — Responsibilities, Execution Flow, and Design Notes

This guide explains the completed LAB-01 code paths end to end. It complements the [operational guide](lab-01-complete-guide.md): that guide tells you what to execute; this document explains how the implementation is organized and why.

## 1. Execution map

The recommended entry point is the Make target:

```text
make lab-01-start
    |
    +--> validate Docker Compose configuration
    +--> start RustFS, REST fixture, Nessie
    +--> wait for HTTP readiness
    +--> load local credentials into recipe shell
    +--> validate_rustfs.py
    +--> create_iceberg_table.py
    +--> inspect_table.py
```

Spark configuration is loaded through `SPARK_CONF_DIR`, exported by the Makefile. Python code uses the shared Spark factory rather than duplicating catalog setup in every script.

## 2. Shared Python configuration

### `src/iceberg_lab/config.py`

Purpose:
- Defines immutable dataclasses for catalog and lab configuration.
- Centralizes warehouse URI, S3 endpoint, default Spark catalog, and catalog definitions.
- Provides `get_catalog()` with a clear error for unknown catalog names.

Why dataclasses and frozen configuration:
- The configuration is structured and typed rather than scattered string literals.
- `frozen=True` prevents accidental mutation during a run.
- `Literal["rest", "nessie"]` constrains the declared catalog type.

Current design boundary:
- This is a small LAB-01 configuration object, not yet a full environment-variable/config-file framework.
- The Nessie catalog is described here for future experiments; LAB-01's active Spark catalog is `demo` (REST).

### `src/iceberg_lab/spark.py`

Execution:
1. Derives the project root from the installed source file location.
2. Selects the project `config/spark` directory unless `SPARK_CONF_DIR` was explicitly supplied.
3. Resolves the path and verifies that `spark-defaults.conf` exists.
4. Builds or retrieves a SparkSession in `local[*]` mode.
5. Applies the project default catalog and log level.

Why a shared factory:
- Catalog, Iceberg runtime, and object-store settings belong in the Spark configuration file.
- Scripts should request a Spark session by application name, not each reimplement dependency/catalog configuration.
- A single factory makes later engine/version changes easier to review.

Important Spark behavior:
- `getOrCreate()` may return an existing SparkSession in the same process. It does not guarantee that every builder option can reconfigure an already-created context.
- The script owns its Spark lifecycle and calls `spark.stop()` in a `finally` block.
- Spark is host-side; the REST/RustFS endpoints use localhost from the host process.

## 3. Spark configuration

### `config/spark/spark-defaults.conf`

| Setting group | Purpose |
|---|---|
| `spark.jars.packages` | Resolves Iceberg Spark runtime and AWS bundle matching Spark 3.5 / Scala 2.12 / Iceberg 1.12.0 |
| `spark.sql.extensions` | Registers Iceberg SQL extensions, including Iceberg-specific procedures and SQL integration |
| `spark.sql.catalog.demo` | Selects Iceberg's SparkCatalog implementation |
| `spark.sql.catalog.demo.type` | Declares REST catalog type |
| `spark.sql.catalog.demo.uri` | Points host Spark to the published REST endpoint |
| `spark.sql.catalog.demo.warehouse` | Sets the table warehouse root |
| `spark.sql.catalog.demo.io-impl` | Selects Iceberg S3FileIO |
| `spark.sql.catalog.demo.s3.endpoint` | Points S3FileIO to local RustFS |
| `spark.sql.catalog.demo.s3.path-style-access` | Enables path-style S3 addressing required by this local endpoint configuration |
| `spark.sql.catalog.demo.client.region` | Supplies the S3 client region |
| `spark.sql.defaultCatalog` | Makes `demo` the default catalog |
| `spark.sql.shuffle.partitions` | Keeps default shuffle partition count modest for the small local lab |

The runtime artifact suffix matters: `3.5_2.12` means the Spark 3.5 line and Scala 2.12 binary line. Do not change it independently of the Spark/Scala version matrix.

## 4. RustFS validation script

### `labs/lab-01/scripts/validate_rustfs.py`

Execution flow:
1. Parse the configured `s3://bucket/` warehouse URI and reject an invalid scheme or missing bucket.
2. Read access key and secret from the process environment.
3. Create a boto3 S3 client with the local endpoint and configured region.
4. Validate the endpoint URL scheme/host.
5. Call `HeadBucket` to check bucket existence/access.
6. Call `ListObjectsV2` with `MaxKeys=1` to prove listing permission without downloading the entire warehouse.
7. Return a boolean and exit nonzero on failure.

Why this is a separate script:
- It is an operational infrastructure check, independent of Spark.
- A successful S3 API check isolates storage/credentials problems from Spark/Iceberg problems.
- Limiting the listing to one object keeps the probe inexpensive.

Interpretation warning:
- `Objects returned: 1` reports the number of objects in this limited response, not the total warehouse object count.

## 5. Customer table creation and recovery

### `labs/lab-01/scripts/create_iceberg_table.py`

This script is both a bootstrap utility and a controlled recovery demonstration.

#### Constants

The script centralizes:
- Active catalog and namespace/table identifier.
- Expected customer IDs.
- Expected Iceberg format version V2.
- Expected object-store prefixes.
- Path to the SQL file.

The expected storage prefix is deliberately scoped to the LAB-01 table. Do not reuse the recovery logic blindly for arbitrary tables.

#### SQL loading

`load_sql_statements()`:
- Verifies the SQL file exists.
- Removes standalone SQL comment lines.
- Splits statements on semicolons.
- Rejects an empty SQL file.

This is intentionally simple for the controlled static SQL file. It is not a general SQL parser; semicolons inside string literals or procedural SQL would require a real parser or a different statement-loading approach.

#### S3 and metadata discovery

If the Spark catalog does not know the table:
1. Check whether objects exist under the expected table prefix.
2. If no objects exist, allow normal table initialization.
3. If objects exist, enumerate metadata JSON files.
4. Read each JSON document and validate table location and format version.
5. Require a table UUID and integer `last-updated-ms`.
6. Require all metadata versions under the prefix to belong to one table UUID.
7. Select the metadata with the greatest Iceberg `last-updated-ms`, rather than trusting S3 listing order or object `LastModified`.
8. Validate that the current snapshot ID is positive and is present in the metadata snapshot list.
9. Register the table through Iceberg's Spark `register_table` procedure.

Why validate before registration:
- A storage prefix may contain unrelated or incomplete objects.
- Registering a random or malformed metadata file could expose an inconsistent table.
- A table UUID check helps prevent accidental mixing of metadata from multiple table identities.

Recovery limitations:
- This is a single-writer lab utility.
- It does not implement a distributed lock or concurrent catalog-registration protocol.
- It is not a substitute for a production catalog backup/restore process.
- It does not prove that every referenced data/manifest object is readable before registration; subsequent inspection and table reads provide additional checks.

#### Idempotent initialization

After registration/creation:
- The SQL file creates the namespace and table if absent.
- If the script recovered an existing table, it skips the create statement.
- Before inserting, it checks row count.
- It inserts only when the table is empty.
- It skips insertion when the expected three rows already exist.
- It fails on an unexpected row count instead of silently appending duplicates.

This is a small, controlled idempotency guard. Production ingestion needs stronger business-key, batch-id, and concurrent-writer handling.

#### Assertions

The script checks:
- Exact row count of three.
- Exact customer ID set `{1, 2, 3}`.

It then displays rows ordered by customer ID. Assertions are stronger than merely printing a DataFrame.

#### Resource lifecycle

The Spark session is stopped in a `finally` block. This ensures cleanup even if table creation or validation raises an exception.

## 6. SQL definition

### `labs/lab-01/sql/create_customer_table.sql`

The SQL:
1. Creates namespace `demo.default` if absent.
2. Creates `demo.default.customer` using Iceberg if absent.
3. Declares typed columns.
4. Partitions by `days(signup_ts)`.
5. Sets `format-version=2`.
6. Inserts three deterministic sample records.

The day transform demonstrates hidden partitioning: queries are expressed against the timestamp column, while Iceberg manages the partition transform. We will study predicate projection and partition evolution in the dedicated partitioning phase.

The sample is intentionally small. Three records are sufficient for bootstrap assertions, not for performance conclusions.

## 7. Physical inspection script

### `labs/lab-01/scripts/inspect_table.py`

The script has two independent inspection paths.

#### RustFS physical path

1. Load credentials and create an S3 client.
2. Parse the configured warehouse bucket.
3. Paginate through all objects under `default/customer/`.
4. Sort object keys for deterministic output.
5. Print object sizes and total object count/bytes.
6. Identify metadata JSON files.
7. Download and parse each metadata JSON.
8. Print format version, UUID, location, last-updated timestamp, current snapshot, schemas, partition specs, and snapshots.
9. Select the latest metadata document by `last-updated-ms` for a summary.

This path can inspect object storage even if the catalog registration is absent. That is useful when diagnosing catalog loss.

#### Spark catalog path

1. Create a Spark session using the shared factory.
2. Print Spark version and session timezone.
3. Print table schema, properties, and rows.
4. Query metadata tables: snapshots, history, files, manifests, partitions, and metadata log entries.
5. Stop Spark in a `finally` block.

Important nuance:
- Individual metadata-table queries are wrapped in exception handling and reported as “Could not inspect”.
- Therefore the overall inspection can succeed even if a particular optional metadata-table query is unsupported or errors.
- The final success means the two top-level inspection paths completed without an uncaught failure; it does not mean every optional metadata table is guaranteed to be supported.
- The script attempts the Spark catalog inspection even if RustFS inspection fails, then returns nonzero if either top-level path failed.

## 8. Docker Compose file

### `infrastructure/docker/compose.yaml`

| Service | Role | Persistence/readiness |
|---|---|---|
| `rustfs` | Local S3-compatible object storage | Named `rustfs_data` volume; HTTP health check |
| `create-bucket` | One-shot AWS CLI client to create/check warehouse bucket | Exits after success; no data volume of its own |
| `rest` | Apache Iceberg REST fixture | SQLite catalog file in container writable layer; waits for RustFS and bucket init |
| `nessie-volume-init` | One-shot permission initialization | Runs as root to set RocksDB volume ownership/mode |
| `nessie` | Project Nessie server using RocksDB | Named `nessie_data` volume |

Container lifecycle distinctions:
- A one-shot helper showing `Exited` is expected after successful completion.
- `docker restart` restarts the same container and preserves its writable layer.
- Container recreation replaces the writable layer.
- Named volumes are separate from container writable layers and survive ordinary `docker compose down` unless volumes are explicitly removed.

The REST fixture and Nessie are separate catalog experiments. The REST SQLite database is not the Nessie database.

## 9. Tests and scripts have different responsibilities

- Scripts are operator-facing utilities: validate storage, bootstrap/recover a table, inspect physical state.
- Tests are executable assertions that guard expected behavior and regressions.
- Some behavior may be exercised both manually and in tests, but avoid maintaining two independent implementations of the same business logic. As the project grows, move reusable logic into `src/iceberg_lab/` and have both scripts and tests call the shared functions.

The recorded LAB-01 baseline is 14 passing tests and Ruff clean. The test suite's exact coverage should be read from the test files; do not infer that every manual workflow or failure mode is tested merely from the count.

## 10. Review checklist before calling a file complete

- Does the file have one clear responsibility?
- Are inputs and configuration explicit?
- Are errors actionable and non-secret-bearing?
- Are resources closed in `finally` or context managers?
- Are retries bounded?
- Is the operation safe to rerun?
- Are destructive operations protected?
- Are assumptions documented?
- Are positive and negative paths tested?
- Is the exact version/engine scope clear?
- Can a new learner understand why each important step exists?
