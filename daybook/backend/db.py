import json
import psycopg2
import psycopg2.extras
from contextlib import contextmanager

import config


@contextmanager
def get_conn():
    conn = psycopg2.connect(config.DATABASE_URL)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_active_handles(conn):
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute("SELECT id, handle FROM tracked_handles WHERE active = TRUE")
        return cur.fetchall()


def mark_handles_run(conn, handles):
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE tracked_handles SET last_run_at = NOW() WHERE handle = ANY(%s)",
            (handles,),
        )


def upsert_raw_tweet(conn, tweet_id, handle, author_id, text, created_at, raw_json):
    """Returns True if this was a NEW tweet (not previously stored)."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO raw_tweets (tweet_id, handle, author_id, text, created_at, raw_json)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (tweet_id) DO NOTHING
            RETURNING tweet_id
            """,
            (tweet_id, handle, author_id, text, created_at, json.dumps(raw_json)),
        )
        return cur.fetchone() is not None


def insert_mention(conn, tweet_id, handle, ticker, method, confidence=1.0):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO stock_mentions (tweet_id, handle, ticker, extraction_method, confidence)
            VALUES (%s, %s, %s, %s, %s)
            """,
            (tweet_id, handle, ticker, method, confidence),
        )


def log_run(conn, **kwargs):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO ingestion_runs
                (finished_at, handles_checked, api_calls_made, tweets_fetched,
                 new_tweets_stored, mentions_extracted, estimated_cost_usd, error)
            VALUES (NOW(), %(handles_checked)s, %(api_calls_made)s, %(tweets_fetched)s,
                    %(new_tweets_stored)s, %(mentions_extracted)s, %(estimated_cost_usd)s, %(error)s)
            """,
            kwargs,
        )


def list_handles(conn):
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            """
            SELECT id, handle, display_name, active, last_run_at, added_at
            FROM tracked_handles
            ORDER BY active DESC, handle ASC
            """
        )
        return cur.fetchall()


def add_handle(conn, handle, display_name=None):
    """Insert a tracked handle. Returns (row, created) where created is False if it already existed."""
    normalized = handle.strip().lstrip("@")
    if not normalized:
        raise ValueError("Handle cannot be empty")

    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            """
            INSERT INTO tracked_handles (handle, display_name)
            VALUES (%s, %s)
            ON CONFLICT (handle) DO UPDATE
              SET active = TRUE,
                  display_name = COALESCE(EXCLUDED.display_name, tracked_handles.display_name)
            RETURNING id, handle, display_name, active, last_run_at, added_at,
                      (xmax = 0) AS created
            """,
            (normalized, display_name),
        )
        row = cur.fetchone()
        created = bool(row.pop("created"))
        return row, created


def list_mentions(conn, ticker=None, handle=None, limit=100):
    clauses = []
    params = []
    if ticker:
        clauses.append("m.ticker = %s")
        params.append(ticker.upper().lstrip("$"))
    if handle:
        clauses.append("LOWER(m.handle) = LOWER(%s)")
        params.append(handle.lstrip("@"))

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(limit)

    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            f"""
            SELECT
                m.id,
                m.ticker,
                m.handle,
                m.extraction_method,
                m.confidence,
                m.created_at AS mention_created_at,
                t.tweet_id,
                t.text AS tweet_text,
                t.created_at AS tweet_created_at
            FROM stock_mentions m
            JOIN raw_tweets t ON t.tweet_id = m.tweet_id
            {where}
            ORDER BY t.created_at DESC, m.id DESC
            LIMIT %s
            """,
            params,
        )
        return cur.fetchall()


def top_tickers(conn, hours=24, limit=20):
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            """
            SELECT m.ticker, COUNT(*) AS mention_count
            FROM stock_mentions m
            JOIN raw_tweets t ON t.tweet_id = m.tweet_id
            WHERE t.created_at >= NOW() - (%s || ' hours')::INTERVAL
            GROUP BY m.ticker
            ORDER BY mention_count DESC, m.ticker ASC
            LIMIT %s
            """,
            (str(hours), limit),
        )
        return cur.fetchall()


def latest_ingestion_run(conn):
    with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
        cur.execute(
            """
            SELECT id, started_at, finished_at, handles_checked, api_calls_made,
                   tweets_fetched, new_tweets_stored, mentions_extracted,
                   estimated_cost_usd, error
            FROM ingestion_runs
            ORDER BY id DESC
            LIMIT 1
            """
        )
        return cur.fetchone()
