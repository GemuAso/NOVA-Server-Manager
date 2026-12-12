#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "\${BASH_SOURCE[0]}")/.." && pwd -P)"
cd "$ROOT"
PYTHON=""
for candidate in python3.12 python3; do
  if command -v "$candidate" >/dev/null 2>&1; then
    version="$("$candidate" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
    if [[ "$version" == "3.12" ]]; then PYTHON="$(command -v "$candidate")"; break; fi
  fi
done
if [[ -z "$PYTHON" ]]; then echo "ERROR: development mode currently requires host Python 3.12." >&2; echo "No system packages or global Python modules were installed." >&2; exit 1; fi
VENV="$ROOT/.venv"
if [[ ! -x "$VENV/bin/python" ]]; then "$PYTHON" -m venv "$VENV"; fi
if ! "$VENV/bin/python" -c 'import fastapi, uvicorn' >/dev/null 2>&1; then
  echo "Installing pinned development dependencies into $VENV (not globally)…"
  PIP_CONFIG_FILE=/dev/null PIP_NO_INPUT=1 "$VENV/bin/python" -m pip install --disable-pip-version-check --require-hashes -r "$ROOT/requirements-lock.txt"
fi
HOST="127.0.0.1"
PORT="\${NOVA_DEV_PORT:-8766}"
if [[ ! "$PORT" =~ ^[0-9]{1,5}$ ]] || (( PORT < 1024 || PORT > 65535 )); then echo "ERROR: NOVA_DEV_PORT must be between 1024 and 65535." >&2; exit 2; fi
echo "NOVA development server: http://$HOST:$PORT"
echo "Read-only mode; stop with Ctrl+C. No system service or privileged action is created."
exec "$VENV/bin/python" -m uvicorn nova.api.main:app --host "$HOST" --port "$PORT" --no-access-log
