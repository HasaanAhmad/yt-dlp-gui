#!/usr/bin/env bash
# Launch ytdlp-gui from the project folder (Terminal: ./run.sh)

set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

if [[ ! -d .venv ]]; then
  echo "Creating .venv and installing dependencies (first run only)..."
  python3 -m venv .venv
fi

./.venv/bin/pip install -q -e "."

exec ./.venv/bin/python -m ytdlp_gui "$@"
