#!/usr/bin/env bash
# Start xTrack local services: Postgres, hourly ingest agent, dashboard.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${XTRACK_PORT:-8000}"
PLIST_SRC="$ROOT/scripts/com.xtrack.ingestion.plist"
PLIST_DST="$HOME/Library/LaunchAgents/com.xtrack.ingestion.plist"

echo "Starting xTrack..."

# Postgres
echo "  postgres: brew services start postgresql@16"
brew services start postgresql@16 >/dev/null
for _ in $(seq 1 20); do
  if pg_isready -h 127.0.0.1 -p 5432 >/dev/null 2>&1; then
    break
  fi
  sleep 0.5
done
if ! pg_isready -h 127.0.0.1 -p 5432 >/dev/null 2>&1; then
  echo "  postgres: not accepting connections yet — check brew services" >&2
  exit 1
fi

# Hourly ingestion LaunchAgent
mkdir -p "$HOME/Library/LaunchAgents"
cp "$PLIST_SRC" "$PLIST_DST"
launchctl bootout "gui/$(id -u)/com.xtrack.ingestion" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST_DST"
echo "  ingestion: loaded com.xtrack.ingestion (hourly)"

# Dashboard
if lsof -tiTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "  dashboard: already listening on :$PORT"
else
  echo "  dashboard: starting uvicorn on :$PORT"
  cd "$ROOT"
  nohup uvicorn dashboard.app:app --host 127.0.0.1 --port "$PORT" \
    >>"$ROOT/dashboard.log" 2>&1 &
  sleep 0.8
fi

echo "Done."
echo "  Dashboard: http://127.0.0.1:$PORT"
echo "  Stop with: $ROOT/scripts/stop.sh"
