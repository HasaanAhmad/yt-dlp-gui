#!/usr/bin/env bash
# Double-click in Finder (macOS) to open the GUI.

set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [[ ! -d .venv ]]; then
  echo "Creating .venv and installing dependencies (first run only)..."
  python3 -m venv .venv
fi

./.venv/bin/pip install -q -e "."

exec ./.venv/bin/python -m ytdlp_gui "$@"
