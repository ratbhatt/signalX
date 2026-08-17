# Daybook

A small suite of personal tools sharing one minimalist design system: warm
paper, an indigo accent, serif + system-sans type, and the enso brand mark.

1. **Journal** ([`frontend/journal`](frontend/journal)) — a private trading
   journal, daily reflection journal, and habit checklist. Static,
   single-file, `localStorage` only, no backend. This is "Daybook" proper.
2. **signalX dashboard** ([`frontend/dashboard`](frontend/dashboard) +
   [`backend`](backend)) — an X (Twitter) stock-mention tracker: hourly
   ingestion into Postgres, and a small server-rendered dashboard to browse
   mentions and manage tracked handles. Originally a separate project; folded
   in here and restyled to match, since both are tools the same person uses
   daily.

The two are independent at runtime (one is a static page, the other a FastAPI
server against Postgres) but share a `frontend/` + `backend/` split and one
visual language, documented below.

- **Live journal app:** https://claude.ai/code/artifact/a2232168-6b80-4ccb-8311-db97c0ff061e
- **Wireframes:** https://claude.ai/code/artifact/3672f87d-e740-4642-bdfb-fe2a77e65bcc
- **Dashboard setup / running it:** [`backend/README.md`](backend/README.md)
- **Frontend layout:** [`frontend/README.md`](frontend/README.md)

This document is the design spec for the whole suite: if the source were
lost, this file plus the wireframes is enough to rebuild the journal app from
scratch, and `backend/README.md` covers rebuilding the dashboard's operations.

## Concept

The owner is a trader (not an investor) with a philosophy/spirituality
interest and a strong preference for minimal, uncluttered design. Daybook
gives them three things in one place, on white pages that behave like an
actual notebook rather than a dashboard:

1. **Journal** — a daily freeform reflection, prompted by "What are you
   noticing today?", not "log your mood."
2. **Trades** — a minimal trade log (symbol, direction, P&L, one-line note),
   not a full broker-grade journal.
3. **Habits** — a short, fixed daily checklist. Deliberately not open-ended,
   on the theory that a small kept list beats a long abandoned one.

Every screen leans on one real infographic instead of decorative chrome: a
28-day dot-grid streak for the journal, a cumulative P&L curve for trades, and
a 21-day per-habit heatmap for habits.

## Brand mark

The logo is an **enso** — the Japanese Zen circle, brushed open rather than
closed — chosen over the literal four-circle ikigai Venn diagram because the
Venn reads as busy and slide-deck-y, against the "no clutter" brief. The enso
is one continuous stroke with a deliberate gap: presence, imperfection, the
current moment. It appears as an inline SVG `<symbol id="ensoMark">`, sized by
`.brandmark`, colored via `currentColor` so it follows the `--accent` token in
both themes. Source: `frontend/assets/logo.svg` (fixed indigo `#2f3e63`, for
use outside the themed pages). The same inline symbol is duplicated into the
dashboard's `base.html` template so it renders without a network request
there too — small, intentional duplication rather than a shared-partial
system for two templates.

## Design tokens

Warm white paper, deep indigo accent, serif display paired with system sans.
Both light and dark palettes are real, not an inverted afterthought.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--paper` | `#fafaf9` | `#15171c` | page background |
| `--paper-raised` | `#ffffff` | `#1b1e24` | inputs, cards |
| `--ink` | `#181a1f` | `#ecebe6` | primary text |
| `--muted` | `#6e7178` | `#9a9da6` | secondary text |
| `--faint` | `#9a9da3` | `#6b6e76` | labels, captions |
| `--line` | `#e7e3da` | `#2a2d35` | hairlines, borders |
| `--accent` | `#2f3e63` | `#8b9ad1` | CTAs, active states, mark |
| `--gain` | `#1e7355` | `#56b78c` | positive P&L |
| `--loss` | `#ae3b3b` | `#db7d7d` | negative P&L |

Theme resolution follows the three-state pattern: bare `:root` defines light,
`@media (prefers-color-scheme: dark)` scoped to `:root:not([data-theme="light"])`
handles system dark mode, and `:root[data-theme="dark"]` handles an explicit
toggle. `body` sets an explicit `background` — never transparent.

**Type**
- Display (`.display`): `"Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif` — headings, wordmark, hero.
- Body/UI: `-apple-system, "Segoe UI", system-ui, sans-serif`.
- Numbers use `font-variant-numeric: tabular-nums` wherever they line up in columns (stats, table P&L, form inputs).

No web fonts are loaded — both stacks are system fonts, so there's nothing to
inline and nothing that can silently fall back.

**The dashboard uses the same tokens.** `frontend/dashboard/static/styles.css`
defines the identical `:root` / dark-media / `[data-theme]` block as the
journal app, with the same three-state resolution. It adds a few
dashboard-only tokens on top of the shared set:

| Extra use | Token(s) reused |
|---|---|
| Ticker chips, table rows | `--paper-raised`, `--line` |
| Active/inactive handle badges | `--gain` / `--loss` (same meaning: positive vs. negative signal) |
| Flash banners (ok/err) | `--gain` / `--loss`, tinted via `color-mix()` |

The dashboard's topbar, tab nav, buttons, ghost-link, and table are styled
identically to the journal app's — same class names and CSS where the
pattern is literally the same component (`.topbar`, `nav.tabs`,
`button.primary`, `.ghost-btn`, `table`/`th`/`td`). This was a deliberate
choice: rather than two design systems that merely resemble each other, the
dashboard reuses the journal app's actual component patterns.

## Information architecture

```
Landing (default view)
 └─ "Enter Daybook" → App shell
      ├─ tab: Journal (default active)
      ├─ tab: Trades
      └─ tab: Habits
App shell wordmark → back to Landing
```

One HTML file, one `<div id="landing">`, one `<div id="app">`. Navigating
between them just toggles `display: none/block` on those two containers — no
router, no page reload. Tabs within the app work the same way, toggling
`.active` on `section.panel` elements and `aria-selected` on the tab buttons.

See `frontend/docs/wireframes.html` for the boxed-out layout of all four
screens (Landing, Journal, Trades, Habits).

## Screens (journal app)

### Landing
Left-aligned editorial hero: wordmark, headline ("Trade the market. Journal
the trader."), one-sentence pitch, "Enter Daybook" CTA. Right side is an
ambient canvas animation — a slow sine-wave line tapered at both ends, meant
to read as both a heartbeat and an equity curve, frozen when
`prefers-reduced-motion` is set. Below the hero, three "chapters" (I/II/III,
in the display serif) introduce Journal / Trades / Habits like a table of
contents in an actual ledger book. A second CTA and a one-line privacy note
close the page.

### Journal
- Textarea prompted "What are you noticing today?" + "Save entry" button.
- A 28-day dot grid (14 columns × 2 rows) showing which of the last 28 days
  have an entry; today's cell gets an inset ring.
- Entries listed newest-first below, each showing a formatted date and the
  full text (`white-space: pre-wrap`).

### Trades
- Quick-add form: Symbol (text, uppercased on submit), Direction (long/short
  select), P&L (number), Note (text, optional).
- Three stats: Net P&L (colored gain/loss), Win rate (% of trades with
  `pnl > 0`), Trades logged (count).
- Canvas line chart of cumulative P&L across trades in entry order, with a
  faint zero baseline when the curve crosses zero, and an emphasized endpoint
  dot colored by whether the running total is currently positive.
- Table of all trades, newest first, with an inline delete (✕) per row.

### Habits
- Fixed checklist, default four items (see Data model), rendered as
  checkboxes against *today's* log entry.
- "Edit list" (a text link, not a button) opens a `prompt()` for a newline-
  separated list to replace the habit set — deliberately low-ceremony since
  this is meant to be edited rarely.
- 21-day heatmap, one row per habit, one dot per day, filled if that habit
  was checked that day.

## Screens (dashboard)

Two Jinja2-templated pages, server-rendered by `backend/app.py`, using the
same topbar + tab-nav shell as the journal app (wordmark reads "signalX ·
Daybook" to signal the shared suite without implying they're the same app).

### Mentions (`/`)
- Status line: last ingest time, tweets fetched, mentions extracted, API
  calls, plus a "Refresh" button that triggers `POST /refresh` (runs
  ingestion synchronously, then redirects back).
- Top tickers, 24h — chip row, each chip a link that filters the table below.
- Filter form — ticker / handle text inputs, Apply + a ghost-link "Clear"
  (only shown when a filter is active).
- Recent mentions table — ticker, handle, tweet text, timestamp; ticker and
  handle cells are links that apply that filter.

### Handles (`/handles`)
- Add-handle form — X handle (required) + optional display name.
- Tracked handles table — handle, display name, active/inactive badge, last
  run, added date.

## Data model (journal app)

Everything lives under one `localStorage` key, `daybook.v1`, as a single JSON
blob:

```ts
{
  journal: Array<{ date: "YYYY-MM-DD", text: string, ts: number }>,
  trades: Array<{
    date: "YYYY-MM-DD",
    symbol: string,       // uppercased
    direction: "long" | "short",
    pnl: number,
    note: string,
    ts: number
  }>,
  habitConfig: string[],  // ordered list of habit names; default:
                           // ["Reviewed trades objectively",
                           //  "Sized positions before entering",
                           //  "Sat with a loss instead of reacting",
                           //  "Ten quiet minutes"]
  habitLog: {
    [date: "YYYY-MM-DD"]: { [habitName: string]: true }
  }
}
```

Notes for a rebuild:
- Habits are keyed **by name**, not by index — renaming a habit in
  `habitConfig` orphans its history under the old name. This was a
  deliberate simplicity trade-off, not an oversight.
- `load()` defensively rebuilds the shape key-by-key from whatever is in
  storage (falling back to defaults per-field) so a corrupted or partial blob
  never throws.
- Dates are local calendar days (`getFullYear/getMonth/getDate`), not UTC or
  ISO timestamps — the streak grids depend on this matching the trader's
  actual day boundary.
- Nothing is ever sent over the network. The footer says so; keep it true if
  you extend this.

## File structure

```
daybook/
├── README.md                    # this file — design spec for the whole suite
├── frontend/
│   ├── README.md
│   ├── journal/
│   │   └── index.html            # the journal app: markup, styles, script
│   │                                (self-contained, no backend)
│   ├── dashboard/
│   │   ├── templates/             # Jinja2 templates, rendered by backend/app.py
│   │   │   ├── base.html
│   │   │   ├── index.html
│   │   │   └── handles.html
│   │   └── static/
│   │       └── styles.css          # same design tokens as the journal app
│   ├── assets/
│   │   └── logo.svg                 # shared enso mark
│   └── docs/
│       └── wireframes.html
└── backend/
    ├── README.md                     # setup, running, LaunchAgent, cost controls
    ├── app.py                         # FastAPI app (serves frontend/dashboard)
    ├── main.py, db.py, x_client.py,
    │   extract.py, config.py           # ingestion pipeline
    ├── schema.sql, requirements.txt
    └── .env / .env.example              # secrets (gitignored) / template
```

`frontend/journal/index.html` is intentionally kept as one file rather than
split into `styles.css` / `app.js`. It needs to stay byte-for-byte
re-publishable as a
[Claude Artifact](https://claude.ai/code/artifact/a2232168-6b80-4ccb-8311-db97c0ff061e),
and Artifacts must be fully self-contained (inline CSS/JS, no external
requests) — splitting the files would mean maintaining a second, synced
version just for publishing. `frontend/dashboard` is templates+CSS only by
contrast, because it's rendered server-side and was never meant to be
published standalone.

## Running the journal app locally

No build step, no dependencies.

```bash
cd daybook/frontend/journal
python3 -m http.server 8080
```

Then open `http://localhost:8080/`. Opening `index.html` directly via
`file://` mostly works too, but some browsers restrict `localStorage` under
`file://` — prefer a local server.

For the dashboard (Postgres + FastAPI), see
[`backend/README.md`](backend/README.md).

## Rebuilding / redeploying the journal app

- To change the app, edit `frontend/journal/index.html` directly —
  everything (tokens, markup, logic) is in that one file, organized
  top-to-bottom as: CSS custom properties → component styles → landing
  markup → app markup → script.
- To republish as a Claude Artifact, the file must stay self-contained (no
  external stylesheets, fonts, or scripts) and must not include a leading
  `<!doctype html>`/`<html>`/`<head>`/`<body>` wrapper — the Artifact tool
  adds that wrapper itself. The copy that ships in this repo *does* include
  the full document wrapper (so it works as a normal static page); strip the
  `<!doctype html><html><head>…</head><body>` / `</body></html>` shell before
  publishing it as an Artifact, and keep the `<title>` tag.
- Favicon on the published Artifact is the 🕯️ emoji (candle — doubles as
  candlestick chart and quiet contemplation). Keep it stable across
  redeploys per the Artifact tool's own convention; only change it on a
  genuine pivot in what the page is.

## Known limitations (journal app)

- **No sync.** Data lives in one browser's `localStorage`. Clearing site data,
  switching browsers, or switching devices loses it. There is currently no
  export/import.
- **No history/undo** beyond the per-row delete on trades.
- **`prompt()` for habit editing** is intentionally minimal UI, not a
  placeholder for something fancier — revisit only if it becomes a real
  friction point.

## Possible extensions (journal app, not built)

- Export/import the `daybook.v1` blob as JSON, for backup or moving devices.
- A read-only monthly rollup view (net P&L by month, win rate trend).
- Per-trade tags/setup field, if the "minimal" trade-log fields stop being
  enough — the design plan above deliberately chose *minimal* over *fuller*
  fields, so revisit that decision explicitly rather than creeping into it.
