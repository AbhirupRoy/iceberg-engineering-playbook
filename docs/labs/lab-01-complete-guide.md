# LAB-01 — Docker Infrastructure & Iceberg Environment Bootstrap

A reproducible student guide recording the approved environment, why each step exists, commands, validation, observations, failure modes, and safe shutdown.

> LAB-01 establishes the local environment and proves a basic Spark–Iceberg–catalog–object-store workflow. It is not the entire Iceberg fundamentals curriculum. Continue conceptual study through the [learning roadmap](../learning-roadmap.md).

## 1. Objectives

By completing this lab, you should be able to:
1. Preserve OS Python and isolate project dependencies.
2. Pin Python, Java, Spark, Scala, Iceberg, object-store, and catalog versions.
3. Run infrastructure in Docker while Spark runs locally.
4. Explain Spark, Iceberg, catalog, and object-store responsibilities.
5. Distinguish container state from application readiness.
6. Create/read an Iceberg table through Spark and a REST catalog.
7. Inspect metadata and physical files in object storage.
8. Explain catalog registration versus table-file persistence.
9. Verify Nessie persistence independently.
10. Run validations and shut down without deleting persistent data.

## 2. Architecture

```text
Ubuntu host
├── pyenv Python 3.11.18
├── uv-managed project .venv (PySpark 3.5.9)
├── OpenJDK 17
└── Spark local process
    └── Iceberg 1.12.0 runtime, Scala 2.12
        |
        | localhost published ports
        v
Docker Compose network
├── RustFS 1.0.4
│   └── named volume rustfs_data
│       └── bucket warehouse: Iceberg metadata + Parquet files
├── Apache Iceberg REST fixture
│   └── SQLite JDBC catalog: /tmp/iceberg_catalog.db
│       (container writable layer; not a named persistent volume)
└── Project Nessie 0.108.8
    └── RocksDB named volume nessie_data
```

### Component responsibilities

| Component | Responsibility | Does not replace |
|---|---|---|
| Spark | Query/write execution engine; local mode here | Iceberg metadata or catalog |
| Iceberg | Table format, metadata, snapshots, manifests, schema/partition semantics | Compute engine/catalog |
| REST Catalog | Table identifier and current metadata-location registration | Object storage |
| RustFS | S3-compatible storage for metadata and data files | Catalog commit coordination |
| Nessie | Versioned catalog/reference model | REST fixture; separate experiment |

## 3. Approved version matrix

| Component | Pin |
|---|---|
| Python | 3.11.18 |
| Java | 17 |
| Scala | 2.12 |
| Spark / PySpark | 3.5.9 |
| Iceberg | 1.12.0 |
| Spark runtime | iceberg-spark-runtime-3.5_2.12:1.12.0 |
| AWS IO bundle | iceberg-aws-bundle:1.12.0 |
| RustFS | 1.0.4 |
| Nessie | 0.108.8 |
| REST fixture | Pinned image digest in versions/lab-01-versions.yaml |
| Table format / data | Iceberg V2 / Parquet |
| Deployment | Spark local on host; services in Docker |
| Bucket | warehouse |
| Memory target | ~16 GB |

The amazon/aws-cli:2.32.15 image is only an S3 client against local RustFS. No AWS account or paid cloud dependency is used.

## 4. Host and Python setup

### 4.1 Preserve system Python

Do not replace Ubuntu's system Python. pyenv selects the project Python; uv creates and manages the repository virtual environment.

Verify:

```bash
python --version
python3 --version
uv --version
uv run --locked python --version
uv run --locked python -c "import sys; print(sys.executable)"
uv run --locked python -c "import pyspark; print(pyspark.__version__)"
```

Expected: Python 3.11.18, executable under repository .venv, PySpark 3.5.9.

Why: OS utilities may depend on OS Python. Project isolation avoids changing system packages and makes the lab reproducible.

### 4.2 Verify Java

```bash
java -version
javac -version
echo "$JAVA_HOME"
```

Expected Java major version: 17. Configure JAVA_HOME to the installed Java 17 location if Spark does not inherit it.

### 4.3 Install locked dependencies

```bash
make bootstrap
```

This runs uv sync --locked --all-groups. It installs from the lockfile and refuses silent lockfile changes. Do not globally pip install Spark/Iceberg dependencies.

## 5. Configuration map

| File | Responsibility |
|---|---|
| versions/lab-01-versions.yaml | Machine-readable LAB-01 pins/status |
| infrastructure/docker/compose.yaml | Services, ports, health checks, volumes |
| infrastructure/docker/.env.example | Local environment template |
| infrastructure/docker/.env | Local credentials; Git-ignored |
| config/spark/spark-defaults.conf | Iceberg runtime, catalog, S3 endpoint, Spark settings |
| pyproject.toml / uv.lock | Python dependencies and locked resolution |
| Makefile | Lifecycle, readiness, startup, tests, lint |

Never commit the real .env. Credentials are local development credentials only.

## 6. Start infrastructure and complete workflow

First ensure infrastructure/docker/.env exists and contains the local RustFS credentials expected by Compose and the Python validator.

### 6.1 Validate Compose configuration

```bash
make compose-config
```

Why: Compose merges YAML and environment substitutions. config --quiet validates without printing interpolated values that could contain secrets.

### 6.2 Infrastructure-only start

```bash
make up
make ps
```

make up starts containers detached. It does not prove that each application has initialized. One-shot initialization containers may show Exited after successful completion.

### 6.3 Recommended complete startup

```bash
make lab-01-start
```

This target:
1. Validates Compose configuration and starts containers.
2. Checks for curl.
3. Waits for RustFS, REST Catalog, and Nessie HTTP endpoints with a bounded timeout.
4. Loads credentials into the same shell.
5. Validates RustFS bucket access.
6. Creates or recovers the customer Iceberg table.
7. Inspects the table and metadata.
8. Stops at the first failure.

To preview with a longer timeout:

```bash
make -n lab-01-start READY_TIMEOUT_SECONDS=240 READY_POLL_INTERVAL_SECONDS=5
```

-n is GNU Make dry-run mode. It prints commands and does not execute them. Remove -n only when ready to run the workflow.

## 7. Readiness checks

| Service | Endpoint | Meaning |
|---|---|---|
| RustFS | http://localhost:9000/health/ready | Object store reports ready |
| REST Catalog | http://localhost:8181/v1/config | REST API accepts requests and returns config |
| Nessie | http://localhost:19120/api/v2/config | Nessie API accepts requests |

A Docker container showing Running is not equivalent to an application being ready. The bounded HTTP polling loop avoids racing application initialization. Endpoint readiness is only a basic check; later table operations and inspection provide deeper evidence.

## 8. RustFS validation

The workflow runs:

```bash
uv run --locked python labs/lab-01/scripts/validate_rustfs.py
```

It uses boto3 against the local S3-compatible endpoint and validates the warehouse bucket and object listing.

Observed success:

```text
Endpoint: http://localhost:9000
Warehouse bucket: warehouse
Bucket accessibility: SUCCESS
Bucket listing: SUCCESS
Objects returned: 1
RustFS validation: SUCCESS
RustFS validation status: OK
```

Objects returned: 1 is the result of the script's bucket-list validation request. It is not the count of every object in the table location.

## 9. Create or recover the customer table

The workflow runs:

```bash
uv run --locked python labs/lab-01/scripts/create_iceberg_table.py
```

The utility handles:
1. Table already registered: validate it; avoid duplicate insert.
2. Table absent from catalog but valid metadata exists in RustFS: recover registration from metadata location.
3. No table metadata exists: create and insert sample rows.
4. Unexpected/inconsistent state: fail safely instead of overwriting existing data.

### Why recovery is possible

Iceberg data and metadata files live in object storage. The catalog stores the table identifier and current metadata-file location. These states are related but distinct.

The REST fixture uses SQLite at /tmp/iceberg_catalog.db inside its container. Recreating the container replaces its writable layer and can remove catalog registration. RustFS's named volume can retain metadata JSON, manifests, and Parquet files. The recovery utility can register the existing table metadata again.

The recovery helper is a local single-writer learning utility. It is not a production catalog-repair service and does not coordinate concurrent registration attempts.

### Validated table

Identifier: demo.default.customer

| customer_id | first_name | last_name | email | is_active |
|---:|---|---|---|---|
| 1 | Ada | Lovelace | ada@example.com | true |
| 2 | Grace | Hopper | grace@example.com | true |
| 3 | Linus | Torvalds | linus@example.com | false |

Current snapshot observed: 5251844538786665661. The table uses a day transform on signup_ts; this is an initial example, not completion of the partitioning curriculum.

## 10. Physical metadata investigation

The workflow runs:

```bash
uv run --locked python labs/lab-01/scripts/inspect_table.py
```

Conceptual metadata chain:

```text
Catalog table identifier
        |
        v
Current metadata JSON
        |
        +--> schemas / field IDs
        +--> partition specs
        +--> properties
        +--> snapshots
                  |
                  v
          manifest list (Avro)
                  |
                  v
            manifests (Avro)
                  |
                  v
           Parquet data files
           (and delete files, when present)
```

Observed metadata log:

| Metadata JSON | Latest snapshot ID | Schema ID | Sequence |
|---|---:|---:|---:|
| 00000-...metadata.json | NULL | NULL | NULL |
| 00001-...metadata.json | 5251844538786665661 | 0 | 1 |

Interpretation:
- Initial metadata records the table definition but has no committed data snapshot.
- The subsequent metadata file records the first successful data commit.
- Schema ID 0 identifies the schema at that point.
- Sequence number 1 is the first sequence in this table's commit history.

Do not confuse metadata-log rows with the full object count or complete snapshot history.

## 11. Nessie persistence experiment

Nessie is separate from the REST fixture. The lab uses Nessie 0.108.8 with RocksDB on its own named volume. A branch and namespace were created, Nessie was restarted, and branch/namespace plus HEAD hash were verified to persist.

A prior Nessie CLI attempt failed due to a Java class-version mismatch in the CLI runtime. API-based verification used Python's standard library and avoided changing host Java 17. Distinguish a CLI client's Java runtime from the Nessie server runtime.

Nessie authentication/authorization is disabled in this local lab; this is not a production security configuration.

## 12. Makefile and shell engineering lesson

The first readiness workflow displayed blank service labels (Waiting for :). HTTP checks succeeded. The recipe used shell variables with a single dollar sign. GNU Make interpreted them as Make variables before the shell received the recipe; undefined variables became empty strings.

Remember:
- Make variable: $(READY_TIMEOUT_SECONDS)
- Shell variable in a Make recipe: prefix its dollar sign with another dollar sign, then use the shell's braced variable syntax.
- Shell positional parameter in a Make recipe: use two dollar signs before the positional number.

Make converts the doubled dollar sign to a literal dollar sign before invoking the shell. This is essential when a recipe combines Make variables and shell code.

Preview complex recipes using make -n. A dry-run cannot prove endpoints respond or later scripts succeed; execute and validate after reviewing.

## 13. Code quality and integration tests

```bash
uv run --locked ruff check .
uv run --locked pytest -v
```

Latest evidence (2026-11-22):
- Ruff: All checks passed!
- Pytest: 14 passed in 26.23s

Automated tests validate defined assertions. They do not replace physical metadata/file investigation.

## 14. Troubleshooting

| Symptom | Likely cause | Investigation |
|---|---|---|
| Container running, endpoint fails | App initializing/unhealthy | Logs and readiness endpoint |
| RustFS access fails | Credentials/endpoint/bucket/path-style mismatch | .env, Compose config, health endpoint, boto3 endpoint |
| Spark cannot load Iceberg classes | Runtime artifact, Scala suffix, Spark or Java mismatch | Verify Spark 3.5.9 + Scala 2.12 + Iceberg 1.12.0 |
| REST table missing but RustFS files exist | REST container recreated; SQLite catalog state lost | Inspect metadata JSON; use controlled recovery script |
| Nessie RocksDB permission denied | Volume ownership mismatch | Inspect volume-init and Nessie logs |
| Nessie CLI class-version error | CLI Java runtime too old for CLI bytecode | Inspect CLI image Java; use API verification |
| Makefile labels blank | Shell variable not escaped for Make | Double dollar signs; inspect make -n |
| Tests pass but physical data wrong | Assertions do not cover physical semantics | Add row assertions and inspect metadata/manifests/files |

## 15. Safe shutdown and persistence

Routine shutdown:

```bash
make down
```

This removes containers/network but preserves named volumes.

Verify:

```bash
docker ps -a
docker volume ls
```

Expected persistent volumes include docker_rustfs_data and docker_nessie_data (Compose project prefix currently docker_).

Destructive — not routine shutdown:

```bash
make destroy CONFIRM_DESTROY=YES
```

This deletes named volumes and persistent lab data. Use only when intentionally resetting the lab.

## 16. LAB-01 completion checklist

- [x] Pinned runtime versions and isolated Python dependencies.
- [x] Started and validated RustFS, REST fixture, and Nessie.
- [x] Validated S3-compatible bucket access.
- [x] Created/recovered and queried demo.default.customer.
- [x] Inspected Iceberg metadata and Spark catalog state.
- [x] Verified Nessie persistence across restart.
- [x] Automated readiness, storage, table, and inspection workflow.
- [x] Ruff passed and 14 pytest tests passed.
- [ ] Run make down and verify named volumes remain.
- [ ] Record final closure in the progress tracker.

## 17. Next topics

After LAB-01 closure, return to the roadmap:
1. Table-format architecture and catalog/object-store boundaries.
2. Metadata JSON, snapshots, manifest lists, manifests, and data files in depth.
3. Commit lifecycle and optimistic concurrency.
4. Table reads/writes and metadata tables.
