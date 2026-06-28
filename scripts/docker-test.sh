#!/usr/bin/env bash
# Run mate.py in Docker — test mode (works on Mac)
set -euo pipefail
cd "$(dirname "$0")/.."
docker compose --profile test run --rm analyzer-test "$@"
