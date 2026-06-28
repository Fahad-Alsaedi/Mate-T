#!/usr/bin/env bash
# Install and start MT5 in Docker
set -euo pipefail
cd "$(dirname "$0")/.."

ARCH="$(uname -m)"
echo "=== MT5 Docker Install ==="
echo "Architecture: $ARCH"
echo ""

if [ "$ARCH" = "arm64" ]; then
  echo "⚠️  Apple Silicon detected."
  echo "   MT5+Wine in Docker often fails on Mac (Wine crash exit 139)."
  echo "   If install fails, use: bash scripts/docker-test.sh"
  echo ""
  if command -v colima >/dev/null 2>&1; then
    COLIMA_ARCH=$(colima status 2>/dev/null | grep -o 'arch=[^ ]*' || echo "")
    echo "   Colima: ${COLIMA_ARCH:-running}"
    echo "   Tip: colima stop && colima start --arch x86_64 --cpu 4 --memory 8"
    echo ""
  fi
fi

echo "[1/3] Pulling MT5 image (~4 GB, first time only)..."
docker compose --profile live pull mt5

echo ""
echo "[2/3] Starting MT5 container..."
docker compose --profile live up -d mt5

echo ""
echo "[3/3] Waiting for startup (first run: 5-10 minutes)..."
echo "      Watch logs: docker logs -f mt5"
echo ""
echo "When ready, open in browser:"
echo "  http://trader:trader123@localhost:3000"
echo ""
echo "Then log into your broker inside MT5."
echo ""
echo "Run analyzer when port 8001 is up:"
echo "  docker compose --profile live run --rm analyzer"
echo ""
echo "Check status:"
echo "  docker compose --profile live ps"
echo "  docker exec mt5 ss -tlnp 2>/dev/null | grep 8001 || echo '8001 not ready yet'"
