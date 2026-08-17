# xTrack

Personal tools, one repo. Both live under [`daybook/`](daybook/README.md) now,
sharing one design system (warm paper, indigo accent, the enso mark):

1. **[Daybook](daybook/README.md)** — a private trading journal, daily
   reflection journal, and habit checklist. Static, `localStorage` only, no
   backend.
2. **signalX** — an X (Twitter) stock-mention tracker: hourly ingestion into
   Postgres, plus a small dashboard to browse mentions and manage tracked
   handles. Setup and day-to-day running: [`daybook/backend/README.md`](daybook/backend/README.md).

## Quick start (signalX)

```bash
# Bring up Postgres, the hourly ingest agent, and the dashboard
./scripts/start.sh

# Shut everything down
./scripts/stop.sh
```

Dashboard: http://127.0.0.1:8000

First time on a fresh machine? See the one-time Postgres/`.env`/schema setup
in [`daybook/backend/README.md`](daybook/backend/README.md).

## Repo layout

```
xTrack/
├── daybook/
│   ├── README.md          # design spec for the whole daybook/ suite
│   ├── frontend/           # everything browser-facing (both apps)
│   └── backend/             # signalX's Postgres + FastAPI backend
├── scripts/
│   ├── start.sh              # Postgres + ingest agent + dashboard, all up
│   ├── stop.sh                # all three down
│   └── com.signalx.ingestion.plist  # hourly launchd agent (installed to
│                                       ~/Library/LaunchAgents)
└── run.log                      # ingestion run output (launchd stdout/stderr)
```

The Daybook journal app has no dependency on signalX or Postgres — it's a
static page. signalX's dashboard depends on Postgres and the ingestion
pipeline in `daybook/backend/`; see that directory's README for everything
operational (one-time setup, running ingestion manually, the launchd
schedule, API cost controls).
