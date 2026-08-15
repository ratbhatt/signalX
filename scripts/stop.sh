#!/usr/bin/env bash
# Stop signalX local services: dashboard, hourly ingest agent, Postgres.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${SIGNALX_PORT:-8000}"
UID_NUM="$(id -u)"

echo "Stopping signalX..."

# Dashboard (uvicorn on PORT) — may be running in Terminal.app
if PIDS="$(lsof -tiTCP:"$PORT" -sTCP:LISTEN 2>/dev/null || true)" && [[ -n "$PIDS" ]]; then
  echo "  dashboard: stopping PID(s) $PIDS on :$PORT"
  # shellcheck disable=SC2086
  kill $PIDS 2>/dev/null || true
  sleep 0.5
  if STILL="$(lsof -tiTCP:"$PORT" -sTCP:LISTEN 2>/dev/null || true)" && [[ -n "$STILL" ]]; then
    # shellcheck disable=SC2086
    kill -9 $STILL 2>/dev/null || true
  fi
else
  echo "  dashboard: not running on :$PORT"
fi

# Unload agents if present
for label in com.signalx.dashboard com.signalx.ingestion; do
  if launchctl print "gui/${UID_NUM}/${label}" &>/dev/null; then
    echo "  ${label}: unloading"
    launchctl bootout "gui/${UID_NUM}/${label}" 2>/dev/null || true
  else
    echo "  ${label}: not loaded"
  fi
done

# Postgres
if brew services list 2>/dev/null | grep -q 'postgresql@16.*started'; then
  echo "  postgres: brew services stop postgresql@16"
  brew services stop postgresql@16
else
  echo "  postgres: already stopped (or not managed by brew)"
fi

echo "Done. signalX is shut down."
echo "  Restart later with: $ROOT/scripts/start.sh"
