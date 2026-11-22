# LAB-01 Environment and Persistence Troubleshooting Notes

Reusable engineering lessons collected across the LAB-01 setup sessions.

## 1. Keep OS Python separate from project Python

### Symptom and context

The host Ubuntu image had its own system Python. The project required Python 3.11.18, while OS-managed Python was a different version. Shell aliases that forced python/python3 to a system interpreter could override the expected pyenv shim selection.

### Resolution

- Preserve /usr/bin/python3 for OS tools.
- Use pyenv to install/select Python 3.11.18.
- Keep the repository .python-version file set to 3.11.18.
- Use uv to create/manage the repository .venv and resolve dependencies from pyproject.toml and uv.lock.
- Remove or disable shell aliases that bypass pyenv shims when working in the project.

### Validation

```bash
python --version
python3 --version
uv run --locked python --version
uv run --locked python -c "import sys; print(sys.executable)"
uv run --locked python -c "import pyspark; print(pyspark.__version__)"
```

Expected project result: Python 3.11.18, executable under .venv, PySpark 3.5.9.

### Lesson

Do not repair a project dependency issue by replacing system Python. Diagnose PATH, shell aliases, pyenv shims, and the virtual environment separately.

## 2. Java compatibility can differ between server and client tools

### Symptom

A Nessie CLI experiment failed with a Java class-version error. The CLI runtime could not load bytecode compiled for a newer Java class-file version.

### Resolution

- Keep the approved host Java 17 installation unchanged.
- Distinguish the Java runtime used by the Nessie server from the Java runtime bundled/used by a CLI container.
- Use the Nessie HTTP API for persistence verification when the CLI image's runtime is incompatible with the host environment.
- Do not upgrade host Java solely to satisfy an auxiliary CLI without first checking the server, Spark, and Iceberg compatibility implications.

### Lesson

A client tool's runtime compatibility is not proof that the server is misconfigured. Inspect which JVM actually runs the failing process.

## 3. Nessie RocksDB volume permissions

### Symptom

Nessie could not open/create RocksDB files and reported permission denied under the mounted database directory.

### Resolution

A one-shot volume initialization service runs with root privileges, assigns the mounted RocksDB directory to the Nessie process UID/GID, and applies restrictive directory permissions before the Nessie service starts.

### Validation

- Inspect the volume-init container logs and exit status.
- Confirm Nessie starts.
- Create a test branch and namespace.
- Restart the Nessie container without removing its named volume.
- Query the API again and verify the branch/namespace and reference hash persist.

### Lesson

Container processes may run as non-root. A named volume can outlive a container but retain ownership/mode bits that prevent a replacement process from accessing it. Fix ownership deliberately at the volume boundary; avoid broad permission changes to arbitrary host directories.

## 4. Container restart is not container recreation

### Observed behavior

The REST fixture uses SQLite JDBC catalog state at /tmp/iceberg_catalog.db inside the container.

- docker restart reuses the same container writable layer; that file remains.
- Recreating the REST container replaces the writable layer; the SQLite database is lost.
- RustFS data is stored on its own named volume, so Iceberg metadata JSON, manifests, and Parquet files can remain.
- The table can therefore be physically present in RustFS while the REST catalog no longer has the table registered.

### Recovery demonstration

The LAB-01 recovery utility:
1. Detects that the table is absent from the REST catalog.
2. Checks the expected RustFS table prefix.
3. Reads and validates metadata JSON candidates.
4. Confirms a single table UUID and a valid current snapshot.
5. Registers the existing metadata location in the REST catalog.
6. Validates the table rows without inserting duplicates.

### Important limitation

This is a local, single-writer learning recovery helper. It is not a production catalog backup, transaction coordinator, or safe concurrent catalog-repair mechanism.

### Lesson

Catalog state and table data/metadata have different persistence boundaries. Understand container writable layers, named volumes, and catalog persistence before diagnosing a missing table.

## 5. Routine shutdown versus destructive reset

- make down removes containers and network while preserving named volumes.
- make destroy CONFIRM_DESTROY=YES removes named volumes and persistent lab data.
- docker compose down -v is destructive for the same reason.

Always inspect the Compose project name and actual volume names before cleanup. In this lab the observed volume names use the docker_ project prefix.

## 6. One-shot containers showing Exited

The bucket-initialization and volume-initialization services are finite tasks. An Exited state is expected after a successful one-shot command. Check the exit code/logs and dependent service readiness; do not assume every exited container is a failure.

## 7. Sources of truth

- Runtime pins: versions/lab-01-versions.yaml
- Architecture decisions: ../architecture/version-matrix-and-decisions.md
- Full operating sequence: ../labs/lab-01-complete-guide.md
- Code execution details: ../labs/lab-01-code-walkthrough.md
- Current status: ../progress-tracker.md
