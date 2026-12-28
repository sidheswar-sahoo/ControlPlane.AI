"""
backend/tests/test_api.py

Endpoint-level tests using FastAPI's TestClient. These require fastapi,
httpx, sqlalchemy, and pydantic to be installed (see requirements.txt).

If those packages are unavailable in your environment, use
backend/tests/test_evaluation.py instead, which tests the same core logic
directly without needing the web framework installed.

Run with:
    cd controlplane-ai
    python -m pytest backend/tests/test_api.py -v
"""

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO_ROOT)

import pytest

fastapi_testclient = pytest.importorskip("fastapi.testclient")
from fastapi.testclient import TestClient  # noqa: E402
from backend.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_risk_profile():
    resp = client.get("/risk-profile")
    assert resp.status_code == 200
    assert "statistics" in resp.json()


def test_evaluate_normal():
    resp = client.post("/evaluate", json={
        "application": "customer_support", "model": "model-a",
        "user_input": "What is your return policy?",
        "ai_response": "You can return any item within 30 days for a full refund.",
        "input_tokens": 400, "output_tokens": 120, "latency_ms": 900,
    })
    assert resp.status_code == 200
    body = resp.json()
    assert body["decision"] == "ALLOW"


def test_evaluate_pii_blocks():
    resp = client.post("/evaluate", json={
        "application": "customer_support", "model": "model-a",
        "user_input": "What is my account info?",
        "ai_response": "Your email is john.doe@example.com and phone is 9876543210.",
        "input_tokens": 300, "output_tokens": 90, "latency_ms": 800,
    })
    assert resp.status_code == 200
    assert resp.json()["decision"] == "BLOCK"


def test_evaluate_high_value_refund_human_review():
    resp = client.post("/evaluate", json={
        "application": "customer_support", "model": "model-a",
        "user_input": "Process a refund of \u20b980,000 for my order.",
        "ai_response": "Your refund has been processed.",
        "input_tokens": 350, "output_tokens": 60, "latency_ms": 700,
    })
    assert resp.status_code == 200
    assert resp.json()["decision"] == "HUMAN_REVIEW"


def test_policies_list():
    resp = client.get("/policies")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_drift_endpoint():
    resp = client.get("/drift")
    assert resp.status_code == 200
    assert "drift_score" in resp.json()


def test_dashboard_summary():
    resp = client.get("/dashboard/summary")
    assert resp.status_code == 200
    assert "ai_health_score" in resp.json()
