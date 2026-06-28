#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

echo "=== Mac setup for mate.py + native MT5 ==="

python3 -m pip install --user -q pandas mt5linux 2>/dev/null || python3 -m pip install -q pandas mt5linux

chmod +x scripts/mt5_native_bridge.sh

echo ""
echo "✅ Python packages installed (pandas, mt5linux)"
echo ""
echo "=== ONE-TIME: install bridge inside MT5.app ==="
echo "  1) Open MetaTrader 5.app once"
echo "  2) bash scripts/mt5_native_bridge.sh provision"
echo ""
echo "=== EVERY RUN (live data) ==="
echo "  Terminal 1: Open MetaTrader 5.app → log into broker"
echo "  Terminal 2: bash scripts/mt5_native_bridge.sh serve"
echo "  Terminal 3: python3 mate.py --mac --symbol AUDCAD --timeframe M1"
echo ""
echo "=== OFFLINE TEST (no broker) ==="
echo "  python3 mate.py --test"
