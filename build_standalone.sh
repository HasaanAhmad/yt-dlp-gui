#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [[ ! -d .venv ]]; then
  echo "Creating .venv..."
  python3 -m venv .venv
fi

echo "Installing build dependencies..."
./.venv/bin/pip install -q -e ".[dev]"

echo "Running PyInstaller (this can take a few minutes)..."
./.venv/bin/pyinstaller packaging/ytdlp_gui.spec --noconfirm

echo ""
echo "Done."
echo "  Folder:  $ROOT/dist/ytdlp-gui/"
echo "  Binary:  $ROOT/dist/ytdlp-gui/ytdlp-gui"
if [[ "$(uname -s)" == "Darwin" ]]; then
  echo "  macOS app: $ROOT/dist/ytdlp-gui.app"
fi
echo ""
echo "Zip and share. Recipients do not need Python."
