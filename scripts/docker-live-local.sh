#!/usr/bin/env bash
# Run full stack: MT5 + analyzer (Windows/Linux Docker only — NOT Apple Silicon Mac)
set -euo pipefail
cd "$(dirname "$0")/.."

echo "Starting MT5 + analyzer (requires x86 Docker with working Wine)..."
docker compose --profile live up -d mt5
echo ""
echo "MT5 UI: http://trader:trader123@localhost:3000"
echo "Wait for MT5 to install (~5 min), log into broker, then:"
echo "  docker compose --profile live run --rm analyzer"
