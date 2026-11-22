# Python package manager and Docker Compose command can be overridden when needed.
UV ?= uv
COMPOSE ?= docker compose

# Keep the Compose definition and its local credentials in predictable locations.
COMPOSE_FILE ?= infrastructure/docker/compose.yaml
COMPOSE_ENV_FILE ?= infrastructure/docker/.env

# Reuse the same Compose arguments for every infrastructure lifecycle command.
COMPOSE_ARGS = --env-file $(COMPOSE_ENV_FILE) -f $(COMPOSE_FILE)

# Spark reads this directory automatically; callers do not need to pass it
# separately when running the lab's PySpark scripts.
export SPARK_CONF_DIR := $(CURDIR)/config/spark

# Startup readiness checks use a bounded wait rather than assuming that
# "docker compose up -d" means every application is already accepting requests.
READY_TIMEOUT_SECONDS ?= 120
READY_POLL_INTERVAL_SECONDS ?= 5

.PHONY: bootstrap check-env compose-config \
        lab-01-up lab-01-start lab-01-down lab-01-restart lab-01-status lab-01-logs \
        up down restart reset destroy ps logs \
        test lint check

# ------------------------------------------------------------
# Environment validation
# ------------------------------------------------------------

check-env:
	@if [ ! -f "$(COMPOSE_ENV_FILE)" ]; then \
		echo "ERROR: Environment file not found: $(COMPOSE_ENV_FILE)"; \
		echo "Create it from infrastructure/docker/.env.example"; \
		exit 1; \
	fi

# Ask Compose to parse and validate the merged configuration before
# starting containers. --quiet checks validity without printing secrets.
compose-config: check-env
	$(COMPOSE) $(COMPOSE_ARGS) config --quiet
	@echo "Docker Compose configuration: VALID"

# ------------------------------------------------------------
# Python environment
# ------------------------------------------------------------

# Install exactly the versions recorded in uv.lock, including development
# tools such as pytest and Ruff. --locked prevents accidental lockfile edits.
bootstrap:
	$(UV) sync --locked --all-groups

# ------------------------------------------------------------
# LAB-01 infrastructure lifecycle
# ------------------------------------------------------------

# Infrastructure-only operation: create/start containers in the background.
# This intentionally does not wait for service readiness or run Spark scripts.
lab-01-up: compose-config
	$(COMPOSE) $(COMPOSE_ARGS) up -d

# Complete LAB-01 startup and validation workflow.
#
# Docker can report a container as started before the application inside it
# has finished initializing. This target waits for each HTTP API, then checks
# object storage and prepares/inspects the Iceberg table.
#
# It runs the commands in one shell so exported credentials remain available
# to all Python scripts. set -eu stops the workflow at the first failure.
#
# Override READY_TIMEOUT_SECONDS or READY_POLL_INTERVAL_SECONDS when a slower
# machine needs a longer startup window or a different polling frequency.
# Preview the expanded recipe without executing it (GNU Make dry-run):
# make -n lab-01-start READY_TIMEOUT_SECONDS=240 READY_POLL_INTERVAL_SECONDS=5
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

# Stop containers and remove the Compose network, but preserve named volumes.
# This makes the command suitable for normal end-of-session shutdown.
lab-01-down: check-env
	$(COMPOSE) $(COMPOSE_ARGS) down --remove-orphans

# Restart containers without deleting named volumes or their persistent data.
# Readiness and table validation can then be performed with lab-01-start.
lab-01-restart: check-env
	$(COMPOSE) $(COMPOSE_ARGS) down --remove-orphans
	$(COMPOSE) $(COMPOSE_ARGS) up -d

# Show container states after validating the Compose configuration.
lab-01-status: compose-config
	$(COMPOSE) $(COMPOSE_ARGS) ps

# Follow service logs to help diagnose startup or runtime failures.
lab-01-logs: compose-config
	$(COMPOSE) $(COMPOSE_ARGS) logs -f

# ------------------------------------------------------------
# Backward-compatible shortcuts
# ------------------------------------------------------------

# Keep the short commands available for existing workflows.
up: lab-01-up

down: lab-01-down

restart: lab-01-restart

# Reset is deliberately non-destructive: it restarts containers but preserves
# named volumes. Use destroy only when intentionally removing lab data.
reset: lab-01-restart

ps: lab-01-status

logs: lab-01-logs

# ------------------------------------------------------------
# Explicitly destructive operation
# ------------------------------------------------------------

# Require an explicit confirmation variable before removing named volumes.
# This prevents a routine cleanup command from deleting the Iceberg warehouse
# or Nessie persistence data.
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

# Run the test suite inside the pinned project virtual environment.
test:
	$(UV) run --locked pytest -q

# Check Python style and common programming errors with the pinned Ruff version.
lint:
	$(UV) run --locked ruff check .

# Run both code-quality checks; Make stops if lint fails before running tests.
check: lint test
