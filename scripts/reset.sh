#!/usr/bin/env bash
set -euo pipefail

docker compose -f infrastructure/docker/compose.yaml down -v
sleep 1
docker compose -f infrastructure/docker/compose.yaml up -d
