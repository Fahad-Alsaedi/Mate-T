#!/usr/bin/env bash
# Run mate.py in Docker — live mode via MT5 on a Windows VPS
# Usage: MT5_REMOTE_HOST=1.2.3.4 bash scripts/docker-live-remote.sh
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -z "${MT5_REMOTE_HOST:-}" ]; then
  echo "Set MT5_REMOTE_HOST to your Windows VPS IP where MT5 Docker runs."
  echo "Example: MT5_REMOTE_HOST=203.0.113.10 bash scripts/docker-live-remote.sh"
  exit 1
fi

docker compose --profile remote run --rm analyzer-remote
