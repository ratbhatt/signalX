"""
Backend for the signalX stock-mentions dashboard, part of the Daybook suite.

This directory is self-contained: db.py, main.py, extract.py, x_client.py,
and config.py all live alongside app.py, so no path into the frontend
directory is needed for imports. Templates and static assets live in the
sibling frontend/dashboard directory instead (frontend/backend separation).

Run from the project root:
    uvicorn app:app --reload --port 8000 --app-dir daybook/backend

Or from this directory:
    cd daybook/backend && uvicorn app:app --reload --port 8000
"""
from pathlib import Path

from urllib.parse import quote

from fastapi import FastAPI, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

import db
import main as ingest

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dashboard"
TEMPLATES_DIR = FRONTEND_DIR / "templates"
STATIC_DIR = FRONTEND_DIR / "static"
SHARED_ASSETS_DIR = Path(__file__).resolve().parent.parent / "frontend" / "assets"

app = FastAPI(title="signalX")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/assets", StaticFiles(directory=str(SHARED_ASSETS_DIR)), name="assets")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _mentions_redirect(message: str | None = None, error: str | None = None) -> RedirectResponse:
    params = []
    if message:
        params.append(f"message={quote(message)}")
    if error:
        params.append(f"error={quote(error)}")
    qs = f"?{'&'.join(params)}" if params else ""
    return RedirectResponse(url=f"/{qs}", status_code=303)


@app.get("/", response_class=HTMLResponse)
def mentions_page(
    request: Request,
    ticker: str | None = Query(default=None),
    handle: str | None = Query(default=None),
    message: str | None = Query(default=None),
    error: str | None = Query(default=None),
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
            "message": message,
            "error": error,
        },
    )


@app.post("/refresh")
def refresh_ingest():
    """Force an immediate ingestion run, then reload the mentions page."""
    try:
        ingest.run()
        with db.get_conn() as conn:
            last_run = db.latest_ingestion_run(conn)
        if last_run and last_run.get("error"):
            return _mentions_redirect(error=f"Ingest finished with error: {last_run['error']}")
        tweets = (last_run or {}).get("tweets_fetched") or 0
        new = (last_run or {}).get("new_tweets_stored") or 0
        mentions = (last_run or {}).get("mentions_extracted") or 0
        return _mentions_redirect(
            message=f"Ingest complete: {tweets} tweets fetched, {new} new, {mentions} mentions."
        )
    except Exception as exc:
        return _mentions_redirect(error=f"Ingest failed: {exc}")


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
