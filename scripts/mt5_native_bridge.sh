#!/usr/bin/env bash
# Native Mac bridge — only works with the Wine-based MT5 desktop app.
# The App Store / mobile-style "MetaTrader 5" on Mac does NOT include Wine.
set -euo pipefail

find_mt5_app() {
  for candidate in \
    "/Applications/MetaTrader 5.app" \
    "/Applications/MetaTrader5.app"; do
    if [ -d "$candidate" ]; then
      echo "$candidate"
      return 0
    fi
  done
  mdfind "kMDItemCFBundleIdentifier == 'net.metaquotes.metatrader5'" 2>/dev/null | head -1
}

APP="$(find_mt5_app || true)"

detect_app_type() {
  if [ -z "${APP:-}" ] || [ ! -d "$APP" ]; then
    echo "missing"
    return
  fi
  if [ -x "$APP/Contents/SharedSupport/wine/bin/wine" ]; then
    echo "wine-desktop"
    return
  fi
  if [ -d "$APP/Wrapper/MetaTrader5Terminal.app" ] || \
     [ -f "$APP/Wrapper/MetaTrader5Terminal.app/MetaTrader5Terminal" ]; then
    echo "native-mobile"
    return
  fi
  echo "unknown"
}

APP_TYPE="$(detect_app_type)"

case "$APP_TYPE" in
  wine-desktop)
    WINE="$APP/Contents/SharedSupport/wine/bin/wine"
    ;;
  native-mobile)
    echo "❌ Your MetaTrader 5 is the native Mac/mobile app (no Wine)."
    echo ""
    echo "   The Python bridge requires the Wine-based MT5 desktop app,"
    echo "   which is not included in the App Store version on Mac."
    echo ""
    echo "   Live options on your Mac:"
    echo "   1) Windows VPS + Docker MT5:"
    echo "      MT5_REMOTE_HOST=YOUR_VPS_IP docker compose --profile remote run --rm analyzer-remote"
    echo ""
    echo "   2) Offline test (works now):"
    echo "      bash scripts/docker-test.sh"
    echo ""
    echo "   3) Install MT5 on a Windows PC and run: python mate.py"
    exit 1
    ;;
  missing)
    echo "❌ MetaTrader 5.app not found in /Applications."
    echo "   Install MT5 from your broker, then open it once."
    exit 1
    ;;
  *)
    echo "❌ MetaTrader 5 found at: $APP"
    echo "   But Wine was not found inside the app bundle."
    echo "   This Mac MT5 build does not support the Python bridge."
    exit 1
    ;;
esac

export WINEPREFIX="$HOME/Library/Application Support/net.metaquotes.wine.metatrader5"
export WINEDEBUG="${WINEDEBUG:--all}"
export WINEDLLOVERRIDES="mscoree=d;mshtml=d"
PORT="${MT5_NATIVE_PORT:-18813}"
PYDIR_WIN='C:\Python311'
PYEXE="$WINEPREFIX/drive_c/Python311/python.exe"
PYVER="3.11.9"

provision() {
  cd "$WINEPREFIX/drive_c" || {
    echo "❌ Wine prefix missing — open MetaTrader 5.app once, then retry."
    exit 1
  }
  if [ ! -f "$PYEXE" ]; then
    echo "[1/3] Installing embeddable Python $PYVER into MT5 Wine prefix..."
    curl -fsSL -o /tmp/py-embed.zip "https://www.python.org/ftp/python/$PYVER/python-$PYVER-embed-amd64.zip"
    /usr/bin/python3 -m zipfile -e /tmp/py-embed.zip "$WINEPREFIX/drive_c/Python311/"
    printf 'python311.zip\n.\nimport site\n' > "$WINEPREFIX/drive_c/Python311/python311._pth"
  else
    echo "[1/3] Python already installed."
  fi
  echo "[2/3] Installing pip..."
  curl -fsSL -o "$WINEPREFIX/drive_c/get-pip.py" https://bootstrap.pypa.io/get-pip.py
  "$WINE" "$PYDIR_WIN\\python.exe" 'C:\get-pip.py' --no-warn-script-location 2>/dev/null || true
  echo "[3/3] Installing MetaTrader5 + rpyc..."
  "$WINE" "$PYDIR_WIN\\python.exe" -m pip install --no-cache-dir --no-warn-script-location \
    "MetaTrader5" "rpyc==6.0.2" "numpy<2" 2>/dev/null
  verify
}

verify() {
  echo "Verifying bridge..."
  "$WINE" "$PYDIR_WIN\\python.exe" -c \
    "import MetaTrader5 as mt5, rpyc; print('✅ Bridge OK | MetaTrader5', mt5.__version__)"
}

serve() {
  echo "Starting MT5 bridge on port $PORT (Ctrl+C to stop)"
  echo "Make sure MetaTrader 5.app is open and logged into your broker."
  exec "$WINE" "$PYDIR_WIN\\python.exe" -c \
    "from rpyc.utils.server import ThreadedServer; from rpyc.core import SlaveService; ThreadedServer(SlaveService, hostname='0.0.0.0', port=$PORT, reuse_addr=True, protocol_config={'allow_all_attrs':True,'allow_public_attrs':True}).start()"
}

case "${1:-}" in
  provision) provision ;;
  serve) serve ;;
  verify) verify ;;
  *) echo "Usage: $0 {provision|serve|verify}"; exit 1 ;;
esac
