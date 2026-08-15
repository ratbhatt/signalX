# signalX

X sentiment tracker. Hourly X (Twitter) ingestion for tracked handles, plus a
local dashboard that shows extracted US stock mentions and lets you manage
handles.

## What runs

1. **Ingestion** (`main.py`) — fetches recent tweets, extracts `$TICKER` cashtags, stores rows in Postgres.
2. **Dashboard** (`dashboard/`) — FastAPI UI at http://127.0.0.1:8000
3. **Hourly schedule** — macOS `launchd` agent `com.signalx.ingestion` (every 3600s)

## Start / stop

```bash
# Bring up Postgres, hourly ingest agent, and the dashboard
./scripts/start.sh

# Shut everything down (dashboard, ingest agent, Postgres)
./scripts/stop.sh
```

Dashboard: http://127.0.0.1:8000

## Prerequisites

- Homebrew Postgres 16
- Python 3 with deps from `requirements.txt`
- `.env` with `X_BEARER_TOKEN` and `DATABASE_URL` (see `.env.example`)

## One-time setup

```bash
# Start Postgres
brew services start postgresql@16

# Create DB + schema
createdb stocks_dashboard
psql stocks_dashboard -f schema.sql

# Configure env
cp .env.example .env
# fill in X_BEARER_TOKEN and DATABASE_URL

# Install deps
pip3 install -r requirements.txt --break-system-packages

# Seed handles (or add them later from the dashboard)
psql stocks_dashboard <<'SQL'
INSERT INTO tracked_handles (handle) VALUES
  ('gpaisa7'),
  ('nickdrendel'),
  ('orderflowES'),
  ('ryanDetrick'),
  ('ChartsRUs0'),
  ('ManuInvests'),
  ('ProblemSniper'),
  ('ZeeContrarian1'),
  ('CyclesFan'),
  ('KrisPatel'),
  ('dailychartbook'),
  ('SimpleSwings')
ON CONFLICT (handle) DO NOTHING;
SQL
```

Optional: put a newline-separated NYSE/NASDAQ ticker list in `tickers.txt` to
filter incidental `$WORD` false positives.

## Run ingestion once

```bash
cd /Users/ratbhatt/Documents/projects/xTrack
python3 main.py
```

Example output:

```
Fetching 12 handles in 1 API call batch(es)
Done. 14 tweets fetched, 14 new, 6 mentions, 1 API calls.
```

## Hourly schedule (macOS launchd)

A LaunchAgent is installed at `~/Library/LaunchAgents/com.signalx.ingestion.plist`
(source copy: [`scripts/com.signalx.ingestion.plist`](scripts/com.signalx.ingestion.plist)).
Logs append to `run.log` in this directory.

```bash
# Load / reload
cp scripts/com.signalx.ingestion.plist ~/Library/LaunchAgents/
launchctl bootout gui/$(id -u)/com.signalx.ingestion 2>/dev/null || true
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.signalx.ingestion.plist

# Check status
launchctl print gui/$(id -u)/com.signalx.ingestion | head -40

# Unload
launchctl bootout gui/$(id -u)/com.signalx.ingestion
```

## Run the dashboard

```bash
cd /Users/ratbhatt/Documents/projects/xTrack
uvicorn dashboard.app:app --reload --port 8000
```

Open http://127.0.0.1:8000

- **Mentions** — recent stock mentions, 24h top tickers, filter by ticker/handle
- **Handles** — list tracked accounts and add a new handle (picked up on the next ingest)

## How it controls API cost

X API is pay-per-use. This service:

- Batches multiple handles into a single `recent search` query
  (`from:h1 OR from:h2 OR ...`) instead of one call per handle
- Deduplicates on `tweet_id` so overlapping lookbacks are free on re-runs
- Runs ticker extraction via regex first; LLM fallback is off by default
  (`ENABLE_LLM_EXTRACTION=false`)
- Logs `estimated_cost_usd` per run to `ingestion_runs`

## Extending

- **Sentiment**: tag mentions bullish/bearish/neutral after extraction
- **Price enrichment**: snapshot prices for mentioned tickers
- **Alerts**: webhook when a handle first mentions a ticker
