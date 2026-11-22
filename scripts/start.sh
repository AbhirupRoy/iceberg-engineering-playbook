#!/usr/bin/env bash
# Legacy infrastructure-only startup helper.
#
# Prefer "make lab-01-start" for the complete workflow. That target uses the
# configured infrastructure/docker/.env file, waits for RustFS/REST/Nessie
# readiness, validates RustFS, and creates/inspects the Iceberg table.
#
# This older script only starts containers. It does not perform readiness
# checks or table validation and relies on Docker Compose's default env-file
# discovery, which may not find infrastructure/docker/.env automatically.
set -euo pipefail

# Start containers in detached mode so the terminal remains available.
# A successful return means Compose accepted the request, not that every
# application inside the containers is already ready to serve requests.
docker compose -f infrastructure/docker/compose.yaml up -d
