"""
backend/services/cache.py

Caches risk profiles, policies, and model config. Tries Redis first; if
Redis is unreachable (very likely in a hackathon local/demo environment),
falls back to a simple process-local in-memory dict automatically. Callers
never need to know which backend is active.
"""

from __future__ import annotations

import json
from typing import Any, Optional

from backend import config

_memory_store: dict = {}
_redis_client = None
_redis_available = False

try:
    import redis  # type: ignore
    _redis_client = redis.from_url(config.REDIS_URL, socket_connect_timeout=0.5)
    _redis_client.ping()
    _redis_available = True
    print(f"[cache] Connected to Redis at {config.REDIS_URL}")
except Exception as e:
    _redis_client = None
    _redis_available = False
    print(f"[cache] Redis unavailable ({e}). Falling back to in-memory cache.")


def set_value(key: str, value: Any) -> None:
    payload = json.dumps(value)
    if _redis_available:
        try:
            _redis_client.set(key, payload)
            return
        except Exception:
            pass
    _memory_store[key] = payload


def get_value(key: str) -> Optional[Any]:
    if _redis_available:
        try:
            raw = _redis_client.get(key)
            if raw is not None:
                return json.loads(raw)
        except Exception:
            pass
    raw = _memory_store.get(key)
    return json.loads(raw) if raw is not None else None


def backend_name() -> str:
    return "redis" if _redis_available else "in_memory_fallback"
