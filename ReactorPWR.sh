#!/usr/bin/env bash
# Lanzador de Fedora/Linux. En Windows se usa ReactorPWR.bat.
set -euo pipefail

ROOT="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
cd "$ROOT"

if [[ -x "$ROOT/dist/ReactorPWR" ]]; then
  exec "$ROOT/dist/ReactorPWR"
fi

if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="$ROOT/.venv/bin/python"
elif command -v python3 >/dev/null 2>&1; then
  echo "No hay .venv en el repo. Crealo con:" >&2
  echo "  python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
else
  echo "No se encontro Python 3." >&2
  exit 1
fi

export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
exec "$PYTHON" "$ROOT/run_reactor.py"
