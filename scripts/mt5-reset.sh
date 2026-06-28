#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "Stopping containers and removing broken MT5 volume..."
docker compose down -v --remove-orphans 2>/dev/null || true

echo ""
echo "Starting fresh MT5 container (first run takes ~5-10 min)..."
docker compose up -d mt5

echo ""
echo "Follow install progress:"
echo "  docker logs -f mt5"
echo ""
echo "When MT5 is ready, open in browser:"
echo "  http://localhost:3000"
echo "  Username: trader"
echo "  Password: trader123"
echo ""
echo "Then log into your broker inside MT5 (File > Open an Account)."
echo ""
echo "Run analyzer when port 8001 is up:"
echo "  docker compose run --rm analyzer"
