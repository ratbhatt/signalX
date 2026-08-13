"""
Hourly ingestion job.

Usage:
    python main.py

Schedule this with cron, a systemd timer, or a cloud scheduler
(see README.md for examples).
"""
from datetime import datetime

import config
import db
import x_client
import extract


def parse_created_at(created_at_str):
    return datetime.strptime(created_at_str, "%Y-%m-%dT%H:%M:%S.%fZ") if "." in created_at_str \
        else datetime.strptime(created_at_str, "%Y-%m-%dT%H:%M:%SZ")


def run():
    api_calls_made = 0
    tweets_fetched = 0
    new_tweets_stored = 0
    mentions_extracted = 0
    handles = []
    error = None

    try:
        with db.get_conn() as conn:
            handle_rows = db.get_active_handles(conn)
            handles = [r["handle"] for r in handle_rows]

        if not handles:
            print("No active handles configured. Add rows to tracked_handles.")
            return

        batches = x_client.chunk_handles(handles)
        print(f"Fetching {len(handles)} handles in {len(batches)} API call batch(es)")

        for batch in batches:
            tweets, calls = x_client.fetch_recent_tweets(batch)
            api_calls_made += calls
            tweets_fetched += len(tweets)

            with db.get_conn() as conn:
                for tweet in tweets:
                    is_new = db.upsert_raw_tweet(
                        conn,
                        tweet_id=tweet["id"],
                        handle=tweet["handle"],
                        author_id=tweet["author_id"],
                        text=tweet["text"],
                        created_at=parse_created_at(tweet["created_at"]),
                        raw_json=tweet["raw"],
                    )
                    if not is_new:
                        continue  # already processed this tweet in a prior run
                    new_tweets_stored += 1

                    tickers = extract.extract_tickers(tweet["text"])
                    for ticker, method in tickers.items():
                        db.insert_mention(conn, tweet["id"], tweet["handle"], ticker, method)
                        mentions_extracted += 1

                db.mark_handles_run(conn, batch)

        print(
            f"Done. {tweets_fetched} tweets fetched, {new_tweets_stored} new, "
            f"{mentions_extracted} mentions, {api_calls_made} API calls."
        )

    except Exception as e:
        error = str(e)
        print(f"Ingestion run failed: {error}")
        raise

    finally:
        # billed per tweet read, not per API call
        estimated_cost = tweets_fetched * config.COST_PER_READ_USD
        with db.get_conn() as conn:
            db.log_run(
                conn,
                handles_checked=len(handles),
                api_calls_made=api_calls_made,
                tweets_fetched=tweets_fetched,
                new_tweets_stored=new_tweets_stored,
                mentions_extracted=mentions_extracted,
                estimated_cost_usd=round(estimated_cost, 4),
                error=error,
            )


if __name__ == "__main__":
    run()
