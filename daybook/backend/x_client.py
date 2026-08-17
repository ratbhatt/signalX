"""
Wraps the X API v2 'recent search' endpoint.

Instead of one request per handle, we combine several handles into a single
query like: (from:handle1 OR from:handle2 OR from:handle3) since_time:...
This cuts API calls (and therefore cost) roughly N-fold versus per-handle polling.
"""
import time
import requests
from datetime import datetime, timedelta, timezone

import config


def chunk_handles(handles, max_query_length=config.MAX_QUERY_LENGTH):
    """Group handles into batches whose combined query fits the length limit."""
    batches = []
    current = []
    # Reserve some room for "()" wrapping and " OR " joins
    base_overhead = 10

    def query_len(handle_list):
        return base_overhead + sum(len(f"from:{h} OR ") for h in handle_list)

    for h in handles:
        trial = current + [h]
        if query_len(trial) > max_query_length and current:
            batches.append(current)
            current = [h]
        else:
            current = trial
    if current:
        batches.append(current)
    return batches


def build_query(handle_batch):
    clause = " OR ".join(f"from:{h}" for h in handle_batch)
    return f"({clause}) -is:retweet"


def fetch_recent_tweets(handle_batch, lookback_minutes=config.LOOKBACK_MINUTES):
    """
    Fetches recent tweets for a batch of handles.
    Returns (tweets, api_calls_made) where each tweet is a dict with
    id, text, created_at, author_id, and a resolved 'handle'.
    """
    start_time = (datetime.now(timezone.utc) - timedelta(minutes=lookback_minutes)).strftime(
        "%Y-%m-%dT%H:%M:%SZ"
    )
    query = build_query(handle_batch)
    url = f"{config.X_API_BASE}/tweets/search/recent"
    headers = {"Authorization": f"Bearer {config.X_BEARER_TOKEN}"}
    params = {
        "query": query,
        "start_time": start_time,
        "max_results": 100,
        "tweet.fields": "created_at,author_id",
        "expansions": "author_id",
        "user.fields": "username",
    }

    tweets = []
    api_calls = 0
    next_token = None

    while True:
        if next_token:
            params["next_token"] = next_token

        resp = requests.get(url, headers=headers, params=params, timeout=30)
        api_calls += 1

        if resp.status_code == 429:
            reset = int(resp.headers.get("x-rate-limit-reset", time.time() + 60))
            wait = max(reset - time.time(), 1)
            print(f"Rate limited, sleeping {wait:.0f}s")
            time.sleep(wait)
            continue

        resp.raise_for_status()
        data = resp.json()

        users_by_id = {
            u["id"]: u["username"] for u in data.get("includes", {}).get("users", [])
        }

        for t in data.get("data", []):
            username = users_by_id.get(t["author_id"], "").lower()
            tweets.append(
                {
                    "id": int(t["id"]),
                    "text": t["text"],
                    "created_at": t["created_at"],
                    "author_id": t["author_id"],
                    "handle": username,
                    "raw": t,
                }
            )

        next_token = data.get("meta", {}).get("next_token")
        if not next_token:
            break

    return tweets, api_calls
