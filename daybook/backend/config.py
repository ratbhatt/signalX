import os
from pathlib import Path

# Automatically load .env file if present
_env_path = Path(__file__).parent / ".env"
if _env_path.exists():
    with open(_env_path, "r", encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _key, _val = _line.split("=", 1)
                os.environ.setdefault(_key.strip(), _val.strip().strip("'\""))

# X API
X_BEARER_TOKEN = os.environ["X_BEARER_TOKEN"]
X_API_BASE = "https://api.twitter.com/2"

# X API v2 recent-search query string length limit (Basic/pay-per-use tier).
# We batch handles into groups that fit under this so one API call covers
# several handles at once instead of one call per handle.
MAX_QUERY_LENGTH = 512

# Postgres
DATABASE_URL = os.environ["DATABASE_URL"]  # e.g. postgresql://user:pass@host:5432/dbname

# How far back to look each run. Should be >= your schedule interval
# (e.g. 70 min if running hourly) to cover clock drift / late runs.
LOOKBACK_MINUTES = int(os.environ.get("LOOKBACK_MINUTES", 70))

# Rough cost accounting (pay-per-use pricing, verify current rates before relying on this)
COST_PER_READ_USD = float(os.environ.get("COST_PER_READ_USD", 0.005))

# Optional: LLM extraction for tweets without a $CASHTAG
ENABLE_LLM_EXTRACTION = os.environ.get("ENABLE_LLM_EXTRACTION", "false").lower() == "true"
ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY")
