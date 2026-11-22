# Repository cleanup decision — legacy shell scripts

**Date:** 2026-11-22  
**Scope:** LAB-01 repository automation  
**Decision:** Remove the four standalone scripts under the top-level `scripts/` directory. Use the root Makefile as the single supported command interface.

## Why this audit was necessary

A repository should not retain multiple ways to perform the same operation unless each interface serves a distinct audience or execution environment. Duplicated entry points drift: they may use different environment files, dependency managers, Compose arguments, readiness checks, or safety semantics.

LAB-01 already has a Makefile that centralizes Python environment setup, Compose lifecycle, readiness polling, table creation/recovery, inspection, tests, lint, and destructive cleanup. The top-level shell scripts did not add capabilities that justified a second interface.

## File-by-file decision

| Removed file | Previous behaviour | Existing canonical replacement | Decision |
|---|---|---|---|
| `scripts/bootstrap.sh` | Created a venv and used pip to install editable project dependencies; did not enforce `uv.lock` | `make bootstrap` → `uv sync --locked --all-groups` | Remove. The legacy script bypassed the selected dependency and lockfile strategy. |
| `scripts/start.sh` | Ran Compose `up -d` using implicit environment-file discovery; no readiness or data validation | `make up` for infrastructure only; `make lab-01-start` for the full validated workflow | Remove. The Makefile has explicit Compose arguments and a clear distinction between infrastructure startup and complete startup. |
| `scripts/stop.sh` | Ran Compose `down` with implicit environment-file discovery | `make down` / `make lab-01-down` | Remove. The Makefile provides the canonical environment path and orphan cleanup while preserving named volumes. |
| `scripts/reset.sh` | Ran `docker compose down -v`, then started containers again | `make reset` is a non-destructive restart; `make destroy CONFIRM_DESTROY=YES` is the explicit volume deletion operation | Remove. Its name understated the destructive effect: `-v` deletes the RustFS warehouse and Nessie RocksDB named volumes. It also restarted without waiting for readiness or validating the table. |

## Canonical command interface

| User intent | Supported command | Persistence effect |
|---|---|---|
| Install locked Python dependencies | `make bootstrap` | No Docker data change |
| Validate Compose configuration | `make compose-config` | No Docker data change |
| Start containers only | `make up` | Existing named volumes reused |
| Start and validate the full lab | `make lab-01-start` | Existing named volumes reused |
| Stop the lab | `make down` | Containers/network removed; named volumes preserved |
| Restart containers | `make restart` or `make reset` | Named volumes preserved |
| Inspect container state/logs | `make ps`, `make logs` | No data change |
| Run tests/lint | `make test`, `make lint`, `make check` | No infrastructure lifecycle change |
| Intentionally delete persistent lab state | `make destroy CONFIRM_DESTROY=YES` | Named volumes and their data deleted |

Do not confuse `make reset` with the removed `scripts/reset.sh`. Their previous semantics were materially different. The supported Make target is intentionally non-destructive.

## Should the repository have shell scripts in the future?

Yes, when a shell script provides a distinct and justified capability. Examples include:
- A multi-step host bootstrap that cannot be expressed clearly in the Makefile and must be run directly by a documented environment setup process.
- A carefully guarded backup/restore or export/import workflow with validation and recovery semantics.
- A CI entry point that must run independently of GNU Make, if the CI environment genuinely requires it.
- A small helper used by multiple targets where extracting the shell logic materially improves maintainability.

Do not add a wrapper that merely invokes one Make target. Do not add a second dependency installation path. Do not add destructive commands without explicit confirmation, a clear name, and documentation of exactly which volumes/files are removed.

Before adding a new script, answer:
1. What distinct capability does it provide?
2. Why is the existing Makefile, Python module, SQL, or Compose configuration insufficient?
3. Who invokes it (developer, CI, container entrypoint, or operator)?
4. Does it duplicate configuration or environment-file discovery?
5. Is it safe to rerun? What state does it modify or delete?
6. How is it tested and documented?

## Cleanup performed

Removed from the repository:
- `scripts/bootstrap.sh`
- `scripts/reset.sh`
- `scripts/start.sh`
- `scripts/stop.sh`

The empty top-level `scripts/` directory consequently disappears from Git; Git does not track empty directories.

No Makefile targets or LAB-01 Python scripts were removed. The lab-specific scripts under `labs/lab-01/scripts/` perform distinct responsibilities (RustFS validation, table creation/recovery, and Iceberg inspection) and remain necessary to the automated workflow.

## Validation and follow-up

The deletions were committed to the GitHub `main` branch. After pulling the changes into the Ubuntu VM:
- Confirm the four paths no longer exist.
- Run `make compose-config`.
- Run `make -n lab-01-start READY_TIMEOUT_SECONDS=240 READY_POLL_INTERVAL_SECONDS=5` and inspect the expanded recipe.
- Run `uv run --locked ruff check .` and `uv run --locked pytest -v`.
- Run `make lab-01-start` when ready to validate the running services.

The dry-run validates command expansion only; it does not execute service checks or prove the full workflow succeeds.
