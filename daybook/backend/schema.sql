-- Run this once to set up the database.

CREATE TABLE IF NOT EXISTS tracked_handles (
    id SERIAL PRIMARY KEY,
    handle TEXT UNIQUE NOT NULL,          -- without the '@'
    display_name TEXT,
    active BOOLEAN DEFAULT TRUE,
    last_run_at TIMESTAMP,
    added_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS raw_tweets (
    tweet_id BIGINT PRIMARY KEY,
    handle TEXT NOT NULL,
    author_id TEXT,
    text TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL,
    fetched_at TIMESTAMP DEFAULT NOW(),
    raw_json JSONB
);

CREATE TABLE IF NOT EXISTS stock_mentions (
    id SERIAL PRIMARY KEY,
    tweet_id BIGINT REFERENCES raw_tweets(tweet_id),
    handle TEXT NOT NULL,
    ticker TEXT NOT NULL,
    extraction_method TEXT NOT NULL,      -- 'cashtag_regex' | 'llm'
    confidence REAL DEFAULT 1.0,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ingestion_runs (
    id SERIAL PRIMARY KEY,
    started_at TIMESTAMP DEFAULT NOW(),
    finished_at TIMESTAMP,
    handles_checked INT,
    api_calls_made INT,
    tweets_fetched INT,
    new_tweets_stored INT,
    mentions_extracted INT,
    estimated_cost_usd NUMERIC(10,4),
    error TEXT
);

CREATE INDEX IF NOT EXISTS idx_stock_mentions_ticker ON stock_mentions(ticker);
CREATE INDEX IF NOT EXISTS idx_stock_mentions_created_at ON stock_mentions(created_at);
CREATE INDEX IF NOT EXISTS idx_raw_tweets_handle ON raw_tweets(handle);
