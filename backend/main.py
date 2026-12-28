"""
backend/main.py

ControlPlane.ai backend entrypoint.

Startup sequence (the "precomputed intelligence" principle in code):
    1. Load persisted risk profile, anomaly model, and risk model artifacts
       ONCE (these were trained OFFLINE by the data_science/ pipeline).
    2. Initialize the database (creating tables if needed; falls back to
       SQLite automatically if Postgres is unreachable).
    3. Load policies (from data/policies.json, or defaults) into cache
       (Redis if available, else in-memory).

Run with:
    uvicorn backend.main:app --reload --port 8000
(from the controlplane-ai/ repo root, with the repo root's parent on
PYTHONPATH — see README for exact commands.)
"""

from __future__ import annotations

import os
import json
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend import config
from backend.models.db import init_db
from backend.services.artifact_loader import artifacts
from backend.services import cache
from backend.policy_engine.engine import DEFAULT_POLICIES
from backend.api.routes import router

app = FastAPI(
    title="ControlPlane.ai",
    description="The Predictive Control Layer for Enterprise AI — prototype backend.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # hackathon prototype: open CORS for local frontend dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup_event():
    print("=" * 70)
    print("ControlPlane.ai backend starting up")
    print(f"DEMO MODE: {config.DEMO_MODE} (no LLM_API_KEY set -> using predefined demo responses on the frontend)")
    print("=" * 70)

    init_db()
    print("[startup] Database initialized.")

    artifacts.load()
    print(f"[startup] Artifacts loaded: {artifacts.loaded_ok}")

    policies_path = os.path.join(config.DATA_DIR, "policies.json")
    if os.path.exists(policies_path):
        with open(policies_path) as f:
            policies = json.load(f)
    else:
        policies = DEFAULT_POLICIES
        os.makedirs(config.DATA_DIR, exist_ok=True)
        with open(policies_path, "w") as f:
            json.dump(policies, f, indent=2)
    cache.set_value("policies", policies)
    print(f"[startup] Loaded {len(policies)} policies into {cache.backend_name()} cache.")
    print("=" * 70)


app.include_router(router)


@app.get("/")
def root():
    return {
        "service": "ControlPlane.ai",
        "tagline": "The Predictive Control Layer for Enterprise AI",
        "docs": "/docs",
        "health": "/health",
    }
