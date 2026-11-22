# ============================================================
# Apache Iceberg engineering playbook - project automation
# ============================================================
#
# This Makefile provides repeatable entry points for Python setup,
# Docker infrastructure, LAB-01 validation, and code-quality checks.
# The actual Iceberg logic remains in Python, SQL, Spark configuration,
# and Docker Compose; Make coordinates those components.
#
# GNU Make expands $(...) variables before the shell runs. Inside recipes,
# use $$ when a dollar sign must reach the shell for runtime expansion.

# Allow callers to select alternative executables without editing this file.
UV ?= uv
COMPOSE ?= docker compose

# Keep the Compose definition and local credentials in predictable locations.
# The .env file is local and ignored by Git; .env.example is the committed
# template. Passing the env file explicitly avoids implicit discovery rules.
COMPOSE_FILE ?= infrastructure/docker/compose.yaml
COMPOSE_ENV_FILE ?= infrastructure/docker/.env
COMPOSE_ARGS = --env-file $(COMPOSE_ENV_FILE) -f $(COMPOSE_FILE)

# Spark reads this directory during session startup. Exporting it from Make
# ensures child PySpark processes use the project's checked-in settings.
export SPARK_CONF_DIR := $(CURDIR)/config/spark

# Readiness checks are bounded so an unhealthy service cannot cause endless
# polling. Override these values for slower/faster local machines.
READY_TIMEOUT_SECONDS ?= 120
READY_POLL_INTERVAL_SECONDS ?= 5

.PHONY: bootstrap check-env compose-config \
        lab-01-up lab-01-start lab-01-down lab-01-restart lab-01-status lab-01-logs \
        up down restart reset destroy ps logs \
        test lint check

# ------------------------------------------------------------
# Environment validation
# ------------------------------------------------------------

# Fail early when local credentials have not been created. This gives a
# direct instruction instead of a later Compose interpolation error.
check-env:
	@if [ ! -f "$(COMPOSE_ENV_FILE)" ]; then \
		echo "ERROR: Environment file not found: $(COMPOSE_ENV_FILE)"; \
		echo "Create it from infrastructure/docker/.env.example"; \
		exit 1; \
	fi

# Parse and validate the merged Compose configuration before starting
# containers. --quiet checks validity without printing resolved secrets.
compose-config: check-env
	$(COMPOSE) $(COMPOSE_ARGS) config --quiet
	@echo "Docker Compose configuration: VALID"

# ------------------------------------------------------------
# Python environment
# ------------------------------------------------------------

# Install the exact versions recorded in uv.lock, including development
# tools such as pytest and Ruff. --locked prevents silent lockfile changes.
bootstrap:
	$(UV) sync --locked --all-groups

# ------------------------------------------------------------
# LAB-01 infrastructure lifecycle
# ------------------------------------------------------------

# Infrastructure-only operation: start containers in the background.
# It does not wait for application readiness or execute Spark scripts.
lab-01-up: compose-config
	$(COMPOSE) $(COMPOSE_ARGS) up -d

# Complete LAB-01 startup and validation workflow.
#
# A running container is not necessarily a ready application. This target
# polls each service endpoint before attempting object-store or Spark work.
# The timeout makes startup failure bounded and visible.
#
# All recipe lines run in one shell. set -e stops on a failed command and
# set -u rejects unset variables. The local env file is sourced for this
# process so credentials are inherited by the Python S3 validation script.
#
# READY_TIMEOUT_SECONDS is the total polling budget. The poll interval
# controls how often curl is retried. Example dry-run:
# make -n lab-01-start READY_TIMEOUT_SECONDS=240 READY_POLL_INTERVAL_SECONDS=5
#
# GNU Make consumes single-dollar expressions itself. The doubled $$ below
# passes shell variables such as $service_name through to runtime expansion.
lab-01-start: lab-01-up
	@set -eu; \
	if ! command -v curl >/dev/null 2>&1; then \
		echo "ERROR: curl is required for service readiness checks."; \
		exit 1; \
	fi; \
	wait_for_endpoint() { \
		service_name="$$1"; \
		endpoint_url="$$2"; \
		elapsed_seconds=0; \
		echo "Waiting for $${service_name}: $${endpoint_url}"; \
		while [ "$$elapsed_seconds" -lt "$(READY_TIMEOUT_SECONDS)" ]; do \
			if curl --fail --silent "$$endpoint_url" >/dev/null 2>&1; then \
				echo "$${service_name}: READY"; \
				return 0; \
			fi; \
			sleep "$(READY_POLL_INTERVAL_SECONDS)"; \
			elapsed_seconds=$$((elapsed_seconds + $(READY_POLL_INTERVAL_SECONDS))); \
		done; \
		echo "ERROR: $${service_name} did not become ready within $(READY_TIMEOUT_SECONDS) seconds."; \
		return 1; \
	}; \
	wait_for_endpoint "RustFS" "http://localhost:9000/health/ready"; \
	wait_for_endpoint "Iceberg REST Catalog" "http://localhost:8181/v1/config"; \
	wait_for_endpoint "Project Nessie" "http://localhost:19120/api/v2/config"; \
	set -a; \
	. "$(COMPOSE_ENV_FILE)"; \
	set +a; \
	echo "Step 1/3: Validating RustFS object storage"; \
	$(UV) run --locked python labs/lab-01/scripts/validate_rustfs.py; \
	echo "Step 2/3: Creating or recovering the customer Iceberg table"; \
	$(UV) run --locked python labs/lab-01/scripts/create_iceberg_table.py; \
	echo "Step 3/3: Inspecting the Iceberg table and metadata"; \
	$(UV) run --locked python labs/lab-01/scripts/inspect_table.py; \
	echo "LAB-01 startup and validation: SUCCESS"

# Normal shutdown: remove containers and network but preserve named volumes.
# RustFS objects and Nessie RocksDB state remain for the next session.
lab-01-down: check-env
	$(COMPOSE) $(COMPOSE_ARGS) down --remove-orphans

# Restart containers without deleting named volumes. This is a container
# lifecycle restart, not a data reset. Run lab-01-start for full validation.
lab-01-restart: check-env
	$(COMPOSE) $(COMPOSE_ARGS) down --remove-orphans
	$(COMPOSE) $(COMPOSE_ARGS) up -d

# Container process state is not the same as application readiness.
lab-01-status: compose-config
	$(COMPOSE) $(COMPOSE_ARGS) ps

# Follow logs for startup/runtime troubleshooting; Ctrl+C stops log streaming,
# not the containers themselves.
lab-01-logs: compose-config
	$(COMPOSE) $(COMPOSE_ARGS) logs -f

# ------------------------------------------------------------
# Backward-compatible shortcuts
# ------------------------------------------------------------

up: lab-01-up
down: lab-01-down
restart: lab-01-restart

# Reset is deliberately non-destructive and preserves named volumes.
# The destroy target below is the only routine target that removes them.
reset: lab-01-restart

ps: lab-01-status
logs: lab-01-logs

# ------------------------------------------------------------
# Explicitly destructive operation
# ------------------------------------------------------------

# Require explicit confirmation before deleting persistent lab data.
# --volumes removes the RustFS warehouse and Nessie RocksDB volumes;
# restarting containers cannot recover data deleted by this operation.
destroy: check-env
	@if [ "$(CONFIRM_DESTROY)" != "YES" ]; then \
		echo "WARNING: This deletes Docker volumes and lab data."; \
		echo "To confirm, run: make destroy CONFIRM_DESTROY=YES"; \
		exit 1; \
	fi
	$(COMPOSE) $(COMPOSE_ARGS) down --volumes --remove-orphans

# ------------------------------------------------------------
# Code quality and tests
# ------------------------------------------------------------

# Execute checks inside the pinned project virtual environment. --locked
# prevents the commands from changing dependency resolution in uv.lock.
test:
	$(UV) run --locked pytest -q

lint:
	$(UV) run --locked ruff check .

# Make stops if lint fails, so tests run only after the style/static gate passes.
check: lint test
