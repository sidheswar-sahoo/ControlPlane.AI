"""
backend/config.py

Central configuration. Reads from environment variables (see .env.example)
with safe local-demo fallbacks so the prototype runs out of the box:

- DATABASE_URL: defaults to a local SQLite file if not set / Postgres
  unreachable, so judges don't need Postgres running to try the demo.
- REDIS_URL: if unset or Redis is unreachable, the app transparently falls
  back to an in-memory cache (services/cache.py handles this).
- LLM_API_KEY: optional. If absent, DEMO MODE is used (predefined AI
  responses) so the whole system works without any paid API key.
"""

import os
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(PROJECT_ROOT)
ARTIFACTS_DIR = os.path.join(REPO_ROOT, "artifacts")
DATA_SCIENCE_DIR = os.path.join(REPO_ROOT, "data_science")
DATA_DIR = os.path.join(REPO_ROOT, "data")

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{os.path.join(REPO_ROOT, 'controlplane.db')}")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
MODEL_NAME = os.getenv("MODEL_NAME", "model-a")
DEMO_MODE = LLM_API_KEY == ""

DEFAULT_USE_CASE = "customer_support"

# Decision thresholds on the 0-100 unified risk score. Policies can still
# override these deterministically (see policy_engine/).
DECISION_THRESHOLDS = {
    "block": 80,
    "modify": 60,
    "monitor": 30,
    # below "monitor" -> allow
}
