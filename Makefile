
UV ?= uv
COMPOSE ?= docker compose

COMPOSE_FILE ?= infrastructure/docker/compose.yaml
COMPOSE_ENV_FILE ?= infrastructure/docker/.env

COMPOSE_ARGS = --env-file $(COMPOSE_ENV_FILE) -f $(COMPOSE_FILE)

# Spark configuration is automatically available to all Make targets.
export SPARK_CONF_DIR := $(CURDIR)/config/spark

.PHONY: bootstrap check-env compose-config \
        lab-01-up lab-01-down lab-01-restart lab-01-status lab-01-logs \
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

compose-config: check-env
	$(COMPOSE) $(COMPOSE_ARGS) config --quiet
	@echo "Docker Compose configuration: VALID"

# ------------------------------------------------------------
# Python environment
# ------------------------------------------------------------

bootstrap:
	$(UV) sync --locked --all-groups

# ------------------------------------------------------------
# LAB-01 infrastructure lifecycle
# ------------------------------------------------------------

lab-01-up: compose-config
	$(COMPOSE) $(COMPOSE_ARGS) up -d

lab-01-down: check-env
	$(COMPOSE) $(COMPOSE_ARGS) down --remove-orphans

lab-01-restart: check-env
	$(COMPOSE) $(COMPOSE_ARGS) down --remove-orphans
	$(COMPOSE) $(COMPOSE_ARGS) up -d

lab-01-status: compose-config
	$(COMPOSE) $(COMPOSE_ARGS) ps

lab-01-logs: compose-config
	$(COMPOSE) $(COMPOSE_ARGS) logs -f

# ------------------------------------------------------------
# Backward-compatible shortcuts
# ------------------------------------------------------------

up: lab-01-up

down: lab-01-down

restart: lab-01-restart

# Reset is deliberately non-destructive: volumes are preserved.
reset: lab-01-restart

ps: lab-01-status

logs: lab-01-logs

# ------------------------------------------------------------
# Explicitly destructive operation
# ------------------------------------------------------------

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

test:
	$(UV) run --locked pytest -q

lint:
	$(UV) run --locked ruff check .

check: lint test
