import re
import json
from pathlib import Path

import config

CASHTAG_RE = re.compile(r"\$([A-Za-z]{1,5})\b")

# Load a known-ticker whitelist if you have one (e.g. all NYSE/NASDAQ symbols).
# Without it, cashtag extraction still works but may pick up incidental $WORDS.
# Put a newline-separated list of tickers in tickers.txt (next to this file)
# to enable filtering.
_TICKERS_PATH = Path(__file__).parent / "tickers.txt"
try:
    with open(_TICKERS_PATH) as f:
        KNOWN_TICKERS = {line.strip().upper() for line in f if line.strip()}
except FileNotFoundError:
    KNOWN_TICKERS = None


def extract_cashtags(text):
    """Fast, free, catches most finance-Twitter conventions like $AAPL."""
    found = set()
    for match in CASHTAG_RE.findall(text):
        ticker = match.upper()
        if KNOWN_TICKERS is not None and ticker not in KNOWN_TICKERS:
            continue
        found.add(ticker)
    return found


def extract_via_llm(text):
    """
    Fallback for tweets that discuss a company by name without a cashtag
    (e.g. 'Nvidia's earnings crushed it'). Only called when
    config.ENABLE_LLM_EXTRACTION is True. Batch this over many tweets at
    once in production rather than calling per-tweet to control cost.
    """
    import anthropic

    client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    prompt = f"""Extract US stock ticker symbols mentioned or clearly implied in this tweet.
Only return tickers for real, currently-listed US companies you are confident about.
Respond with ONLY a JSON array of ticker strings, e.g. ["AAPL","TSLA"]. If none, return [].

Tweet: {text}"""

    resp = client.messages.create(
        model="claude-sonnet-5",
        max_tokens=100,
        messages=[{"role": "user", "content": prompt}],
    )
    raw = resp.content[0].text.strip()
    try:
        tickers = json.loads(raw)
        return {t.upper() for t in tickers if isinstance(t, str)}
    except (json.JSONDecodeError, TypeError):
        return set()


def extract_tickers(text):
    """
    Returns a dict of {ticker: extraction_method}.
    Tries cheap regex first; only falls back to the LLM if enabled and
    nothing was found via cashtags.
    """
    results = {t: "cashtag_regex" for t in extract_cashtags(text)}

    if not results and config.ENABLE_LLM_EXTRACTION:
        for t in extract_via_llm(text):
            results[t] = "llm"

    return results
