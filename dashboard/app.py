"""
Local dashboard for xTrack stock mentions.

Run from the project root:
    uvicorn dashboard.app:app --reload --port 8000
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from urllib.parse import quote

from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import db

TEMPLATES_DIR = Path(__file__).parent / "templates"
STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="xTrack")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/", response_class=HTMLResponse)
def mentions_page(
    request: Request,
    ticker: str | None = Query(default=None),
    handle: str | None = Query(default=None),
):
    ticker_filter = ticker.strip().lstrip("$").upper() if ticker else None
    handle_filter = handle.strip().lstrip("@") if handle else None

    with db.get_conn() as conn:
        mentions = db.list_mentions(conn, ticker=ticker_filter, handle=handle_filter)
        top = db.top_tickers(conn, hours=24, limit=15)
        last_run = db.latest_ingestion_run(conn)
        handles = db.list_handles(conn)

    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "mentions": mentions,
            "top_tickers": top,
            "last_run": last_run,
            "handles": handles,
            "ticker_filter": ticker_filter or "",
            "handle_filter": handle_filter or "",
        },
    )


@app.get("/handles", response_class=HTMLResponse)
def handles_page(request: Request, message: str | None = None, error: str | None = None):
    with db.get_conn() as conn:
        handles = db.list_handles(conn)

    return templates.TemplateResponse(
        request,
        "handles.html",
        {
            "handles": handles,
            "message": message,
            "error": error,
        },
    )


@app.post("/handles")
def create_handle(handle: str = Form(...), display_name: str = Form(default="")):
    try:
        with db.get_conn() as conn:
            row, created = db.add_handle(
                conn,
                handle=handle,
                display_name=display_name.strip() or None,
            )
        if created:
            msg = f"Added @{row['handle']}. It will be included on the next ingestion run."
        else:
            msg = f"@{row['handle']} was already tracked; marked active."
        return RedirectResponse(
            url=f"/handles?message={quote(msg)}",
            status_code=303,
        )
    except ValueError as exc:
        return RedirectResponse(
            url=f"/handles?error={quote(str(exc))}",
            status_code=303,
        )
