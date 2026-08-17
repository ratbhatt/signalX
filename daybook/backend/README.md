# signalX backend

X (Twitter) ingestion + Postgres storage + a FastAPI server for the mentions
dashboard. This directory is self-contained: every module it needs
(`db.py`, `main.py`, `extract.py`, `x_client.py`, `config.py`) lives here
alongside `app.py`, so nothing here imports from outside this folder.

The HTML it serves lives in the sibling
[`../frontend/dashboard`](../frontend/dashboard) directory — this is the
frontend/backend split for the Daybook suite.

## What runs

1. **Ingestion** (`main.py`) — fetches recent tweets for tracked handles, extracts `$TICKER` cashtags, stores rows in Postgres.
2. **Dashboard server** (`app.py`) — FastAPI app serving the Mentions and Handles pages at `http://127.0.0.1:8000`.
3. **Hourly schedule** — macOS `launchd` agent `com.signalx.ingestion` (every 3600s), defined in [`../../scripts/com.signalx.ingestion.plist`](../../scripts/com.signalx.ingestion.plist).

## Start / stop everything

From the repo root:

```bash
./scripts/start.sh   # Postgres, hourly ingest agent, dashboard
./scripts/stop.sh    # shuts all three down
```

Dashboard: http://127.0.0.1:8000

## Prerequisites

- Homebrew Postgres 16
- Python 3 with deps from `requirements.txt` (in this directory)
- `.env` in this directory with `X_BEARER_TOKEN` and `DATABASE_URL` (see `.env.example`)

## One-time setup

```bash
cd daybook/backend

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

# Seed handles (or add them later from the dashboard's Handles page)
psql stocks_dashboard <<'SQL'
INSERT INTO tracked_handles (handle) VALUES
  ('gpaisa7')
ON CONFLICT (handle) DO NOTHING;
SQL
```

Optional: put a newline-separated NYSE/NASDAQ ticker list in `tickers.txt`
(in this directory) to filter incidental `$WORD` false positives.

## Run ingestion once

```bash
cd daybook/backend
python3 main.py
```

Example output:

```
Fetching 12 handles in 1 API call batch(es)
Done. 14 tweets fetched, 14 new, 6 mentions, 1 API calls.
```

## Run the dashboard server

```bash
cd daybook/backend
uvicorn app:app --reload --port 8000
```

Or from the repo root, without changing directory:

```bash
uvicorn app:app --app-dir daybook/backend --reload --port 8000
```

Open http://127.0.0.1:8000

- **Mentions** — recent stock mentions, 24h top tickers, filter by ticker/handle
- **Handles** — list tracked accounts and add a new handle (picked up on the next ingest)

`app.py` mounts two static routes: `/static` (this app's own CSS, from
`../frontend/dashboard/static`) and `/assets` (the shared Daybook brand
assets, from `../frontend/assets`, currently just the enso mark used for the
favicon).

## Hourly schedule (macOS launchd)

A LaunchAgent is installed at `~/Library/LaunchAgents/com.signalx.ingestion.plist`
(source copy: [`../../scripts/com.signalx.ingestion.plist`](../../scripts/com.signalx.ingestion.plist)).
It invokes `python3 daybook/backend/main.py` directly — since Python adds a
script's own directory to `sys.path` on direct execution, `main.py` resolves
its sibling imports (`config`, `db`, `x_client`, `extract`) correctly
regardless of the LaunchAgent's working directory. Logs append to `run.log`
at the repo root.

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

## How it controls API cost

X API is pay-per-use. This service:

- Batches multiple handles into a single `recent search` query
  (`from:h1 OR from:h2 OR ...`) instead of one call per handle
- Deduplicates on `tweet_id` so overlapping lookbacks are free on re-runs
- Runs ticker extraction via regex first; LLM fallback is off by default
  (`ENABLE_LLM_EXTRACTION=false`)
- Logs `estimated_cost_usd` per run to `ingestion_runs`

## Files

```
backend/
├── app.py             # FastAPI app: routes, template rendering, static mounts
├── main.py             # hourly ingestion entrypoint (python3 main.py)
├── db.py                # all Postgres access (psycopg2)
├── x_client.py           # X API v2 recent-search wrapper, handle batching
├── extract.py             # $CASHTAG regex extraction (+ optional LLM fallback)
├── config.py               # env loading (.env) and settings
├── schema.sql               # one-time DB schema
├── requirements.txt          # pip dependencies
└── .env / .env.example        # secrets (gitignored) / template
```

## Extending

- **Sentiment**: tag mentions bullish/bearish/neutral after extraction
- **Price enrichment**: snapshot prices for mentioned tickers
- **Alerts**: webhook when a handle first mentions a ticker
