#!/usr/bin/env bash
# Start signalX local services: Postgres, hourly ingest agent, dashboard.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PORT="${SIGNALX_PORT:-8000}"
UID_NUM="$(id -u)"

echo "Starting signalX..."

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

# Hourly ingestion LaunchAgent (runs briefly; ok if TCC blocks rare edge cases)
mkdir -p "$HOME/Library/LaunchAgents"
cp "$ROOT/scripts/com.signalx.ingestion.plist" "$HOME/Library/LaunchAgents/"
launchctl bootout "gui/${UID_NUM}/com.signalx.ingestion" 2>/dev/null || true
launchctl bootstrap "gui/${UID_NUM}" "$HOME/Library/LaunchAgents/com.signalx.ingestion.plist"
echo "  ingestion: loaded com.signalx.ingestion (hourly)"

# Dashboard: must NOT use LaunchAgent while the project lives under
# ~/Documents (macOS TCC blocks launchd from that folder). Start in
# Terminal.app so the server keeps running outside Cursor agent shells.
launchctl bootout "gui/${UID_NUM}/com.signalx.dashboard" 2>/dev/null || true

if lsof -tiTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "  dashboard: already listening on :$PORT"
else
  echo "  dashboard: opening Terminal.app with uvicorn on :$PORT"
  osascript <<EOF
tell application "Terminal"
  activate
  do script "cd $(printf %q "$ROOT") && /opt/homebrew/opt/python@3.14/bin/python3.14 -m uvicorn app:app --app-dir daybook/backend --host 127.0.0.1 --port $PORT"
end tell
EOF
  for _ in $(seq 1 40); do
    if lsof -tiTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
      break
    fi
    sleep 0.25
  done
fi

if lsof -tiTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1; then
  echo "Done."
  echo "  Dashboard: http://127.0.0.1:$PORT"
else
  echo "Done, but dashboard is not listening yet — check the Terminal window." >&2
  echo "  Manual: cd $ROOT && python3 -m uvicorn app:app --app-dir daybook/backend --host 127.0.0.1 --port $PORT" >&2
fi
echo "  Stop with: $ROOT/scripts/stop.sh"
