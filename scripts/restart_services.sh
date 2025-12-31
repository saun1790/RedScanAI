#!/bin/bash

# Restart OpenPentest services: stop everything, then start again
# Uses existing stop_services.sh and run_services.sh scripts

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
STOP_SCRIPT="$ROOT_DIR/scripts/stop_services.sh"
START_SCRIPT="$ROOT_DIR/scripts/run_services.sh"

if [[ ! -x "$STOP_SCRIPT" ]]; then
  echo "stop_services.sh no es ejecutable. Haz: chmod +x $STOP_SCRIPT" >&2
  exit 1
fi
if [[ ! -x "$START_SCRIPT" ]]; then
  echo "run_services.sh no es ejecutable. Haz: chmod +x $START_SCRIPT" >&2
  exit 1
fi

echo "[1/2] Deteniendo servicios..."
"$STOP_SCRIPT"

echo "[2/2] Iniciando servicios..."
"$START_SCRIPT"

