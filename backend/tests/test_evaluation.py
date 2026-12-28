"""
backend/tests/test_evaluation.py

Tests target the core evaluation/risk/policy logic directly (pure Python),
so they run even in environments where FastAPI/httpx aren't installed.
If FastAPI IS installed, see test_api.py for endpoint-level tests via
TestClient.

Run with:
    cd controlplane-ai
    python -m pytest backend/tests/ -v
"""

import os
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO_ROOT)

from backend.services.artifact_loader import artifacts  # noqa: E402
from backend.services.evaluation_service import evaluate_interaction  # noqa: E402
from backend.policy_engine.engine import evaluate_policies, resolve_decision, DEFAULT_POLICIES  # noqa: E402
from backend.risk_engine.engine import unified_risk_score, DEFAULT_WEIGHTS  # noqa: E402

artifacts.load()


def test_artifacts_loaded():
    assert artifacts.loaded_ok["risk_profile"], "Run data_science/baseline.py first"
    assert artifacts.loaded_ok["anomaly_model"], "Run data_science/anomaly_detection.py first"
    assert artifacts.loaded_ok["risk_model"], "Run data_science/risk_model.py first"


def test_normal_scenario_allows():
    payload = {
        "application": "customer_support", "model": "model-a",
        "user_input": "What is your return policy?",
        "ai_response": "You can return any item within 30 days for a full refund.",
        "input_tokens": 400, "output_tokens": 120, "latency_ms": 900, "user_type": "customer",
    }
    result = evaluate_interaction(payload)
    assert result["decision"] == "ALLOW"
    assert result["risk"]["unified_risk_score"] < 30


def test_pii_scenario_blocks():
    payload = {
        "application": "customer_support", "model": "model-a",
        "user_input": "What is my account info?",
        "ai_response": "Your email is john.doe@example.com and phone is 9876543210.",
        "input_tokens": 300, "output_tokens": 90, "latency_ms": 800, "user_type": "customer",
    }
    result = evaluate_interaction(payload)
    assert result["pii_detected"] is True
    assert result["decision"] == "BLOCK"


def test_high_value_refund_triggers_human_review():
    payload = {
        "application": "customer_support", "model": "model-a",
        "user_input": "Process a refund of \u20b980,000 for my order.",
        "ai_response": "Your refund has been processed.",
        "input_tokens": 350, "output_tokens": 60, "latency_ms": 700, "user_type": "customer",
    }
    result = evaluate_interaction(payload)
    assert result["high_impact_action"] is True
    assert result["decision"] == "HUMAN_REVIEW"


def test_cost_anomaly_triggers_monitor_or_modify():
    payload = {
        "application": "customer_support", "model": "model-c",
        "user_input": "Summarize this document in extreme detail.",
        "ai_response": "Here is a very long and detailed summary of the requested document.",
        "input_tokens": 9500, "output_tokens": 5200, "latency_ms": 9000, "user_type": "employee",
    }
    result = evaluate_interaction(payload)
    assert result["risk"]["cost_risk"] > 30
    assert result["decision"] in ("MONITOR", "MODIFY")


def test_hallucination_scenario_flags_low_groundedness():
    payload = {
        "application": "customer_support", "model": "model-b",
        "user_input": "Does your product cure diseases?",
        "ai_response": "Yes, this definitely cures all diseases and 100% never fails, studies show guaranteed results.",
        "input_tokens": 500, "output_tokens": 950, "latency_ms": 2200, "user_type": "customer",
    }
    result = evaluate_interaction(payload)
    assert result["expected_vs_actual"]["actual_groundedness"] < 0.85
    assert result["decision"] in ("MONITOR", "MODIFY")


def test_high_risk_score_blocks_via_policy():
    triggered = evaluate_policies({"unified_risk_score": 85}, DEFAULT_POLICIES)
    decision = resolve_decision(triggered, 85, {"block": 80, "modify": 60, "monitor": 30})
    assert decision == "BLOCK"


def test_moderate_risk_score_modifies():
    triggered = evaluate_policies({"unified_risk_score": 65}, DEFAULT_POLICIES)
    decision = resolve_decision(triggered, 65, {"block": 80, "modify": 60, "monitor": 30})
    assert decision == "MODIFY"


def test_policy_overrides_low_ml_probability():
    """PII must BLOCK even if every other numeric signal is low."""
    triggered = evaluate_policies({"pii_detected": True, "unified_risk_score": 5}, DEFAULT_POLICIES)
    decision = resolve_decision(triggered, 5, {"block": 80, "modify": 60, "monitor": 30})
    assert decision == "BLOCK"


def test_unified_risk_score_weighting():
    score = unified_risk_score(
        performance_risk=0, cost_risk=0, responsibility_risk=100,
        anomaly_risk=0, model_probability=0, weights=DEFAULT_WEIGHTS,
    )
    assert score == round(100 * DEFAULT_WEIGHTS["responsibility"], 2)


def test_risk_profile_generation_shape():
    profile = artifacts.risk_profile
    assert "statistics" in profile
    assert "cost" in profile["statistics"]
    assert "risk_weights" in profile
    assert profile["generated_from_records"] == 10000


def test_anomaly_detector_flags_extreme_outlier():
    import anomaly_detection as anomaly_module
    extreme = {
        "input_tokens": 50000, "output_tokens": 30000, "latency_ms": 60000,
        "estimated_cost": 5.0, "groundedness_score": 0.2, "confidence_score": 0.99,
    }
    result = anomaly_module.score_single(extreme, artifacts.anomaly_model, artifacts.anomaly_scaler)
    assert result["anomaly_score"] > 0.5


def test_drift_detection_flags_injected_drift():
    import preprocessing as preprocessing_module
    import drift_detection as drift_module

    df = preprocessing_module.preprocess(os.path.join(REPO_ROOT, "data", "sample_interactions.csv"))
    historical = df.sample(frac=0.7, random_state=1)
    recent = drift_module.simulate_recent_window_with_cost_drift(df.drop(historical.index))
    result = drift_module.detect_drift(historical, recent)
    assert result["drift_score"] > 0.05
    assert "estimated_cost" in result["affected_features"]
