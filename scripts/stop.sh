#!/usr/bin/env bash
# Stop xTrack local services: dashboard, hourly ingest agent, Postgres.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${XTRACK_PORT:-8000}"

echo "Stopping xTrack..."

# Dashboard (uvicorn on PORT)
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

# Hourly ingestion LaunchAgent
if launchctl print "gui/$(id -u)/com.xtrack.ingestion" &>/dev/null; then
  echo "  ingestion: unloading com.xtrack.ingestion"
  launchctl bootout "gui/$(id -u)/com.xtrack.ingestion" 2>/dev/null || true
else
  echo "  ingestion: LaunchAgent not loaded"
fi

# Postgres
if brew services list 2>/dev/null | grep -q 'postgresql@16.*started'; then
  echo "  postgres: brew services stop postgresql@16"
  brew services stop postgresql@16
else
  echo "  postgres: already stopped (or not managed by brew)"
fi

echo "Done. xTrack is shut down."
echo "  Restart later with: $ROOT/scripts/start.sh"
