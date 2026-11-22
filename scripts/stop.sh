#!/usr/bin/env bash
# Legacy infrastructure shutdown helper.
#
# Prefer "make lab-01-down", which supplies the project's explicit Compose
# env-file path and removes orphan containers while preserving named volumes.
# This script uses the default Compose environment-file discovery rules.
set -euo pipefail

# Stop and remove containers and the Compose network. Without -v, named
# volumes are preserved, so RustFS objects and Nessie state remain on disk.
docker compose -f infrastructure/docker/compose.yaml down
