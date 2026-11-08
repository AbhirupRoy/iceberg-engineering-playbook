
UV ?= uv
COMPOSE ?= docker compose
COMPOSE_FILE := infrastructure/docker/compose.yaml

.PHONY: bootstrap up down reset destroy ps logs test lint check

# Python environment
bootstrap:
	$(UV) sync --locked --all-groups

# Docker infrastructure
up:
	$(COMPOSE) -f $(COMPOSE_FILE) up -d

down:
	$(COMPOSE) -f $(COMPOSE_FILE) down --remove-orphans

reset:
	$(COMPOSE) -f $(COMPOSE_FILE) down --remove-orphans
	$(COMPOSE) -f $(COMPOSE_FILE) up -d

destroy:
	$(COMPOSE) -f $(COMPOSE_FILE) down --volumes --remove-orphans

ps:
	$(COMPOSE) -f $(COMPOSE_FILE) ps

logs:
	$(COMPOSE) -f $(COMPOSE_FILE) logs -f

# Quality and tests
test:
	$(UV) run --locked pytest -q

lint:
	$(UV) run --locked ruff check .

check: lint test
