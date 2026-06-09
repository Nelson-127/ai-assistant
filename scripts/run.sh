#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [ -f ".env" ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8000}"
RELOAD="${RELOAD:-true}"

EXTRA=()
if [ "$RELOAD" = "true" ]; then
  EXTRA+=(--reload)
fi

echo "→ Lewis на http://${HOST}:${PORT}"
PYTHONPATH=. .venv/bin/uvicorn main:app --host "$HOST" --port "$PORT" "${EXTRA[@]}"
