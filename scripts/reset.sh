#!/usr/bin/env bash
# DESTRUCTIVE LEGACY RESET SCRIPT - READ BEFORE RUNNING.
#
# This script removes Docker named volumes with "down -v". That deletes the
# RustFS Iceberg warehouse objects and Nessie's RocksDB persistence data.
# It is NOT equivalent to "make reset", which preserves named volumes.
#
# Prefer the canonical Makefile lifecycle:
#   make lab-01-start  - start services and run full validation
#   make lab-01-down   - stop services while preserving named volumes
#   make destroy CONFIRM_DESTROY=YES - explicitly remove persistent data
#
# This legacy script is retained to document the original workflow. Its
# destructive behaviour is intentionally unchanged by this comments review.
set -euo pipefail

# Stop containers and delete their named volumes. The -v flag is the
# destructive part: it removes persisted RustFS and Nessie data.
docker compose -f infrastructure/docker/compose.yaml down -v

# Give Docker a brief moment to finish releasing resources before recreation.
sleep 1

# Recreate the services in the background. This command alone does not wait
# for application readiness or validate the Iceberg table.
docker compose -f infrastructure/docker/compose.yaml up -d
