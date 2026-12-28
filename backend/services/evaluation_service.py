"""
backend/services/evaluation_service.py

The RUNTIME evaluation pipeline (lightweight — no training happens here):

1. PII detection
2. High-impact action detection
3. Expected value lookup (from the precomputed risk profile)
4. Deviation calculation (cost, latency, groundedness proxy)
5. Performance risk
6. Cost risk
7. Responsibility risk
8. Anomaly score (precomputed Isolation Forest, scored not retrained)
9. ML problem probability (precomputed risk model, scored not retrained)
10. Unified risk score
11. Policy evaluation (can override ML)
12. Final decision
13. Explanation
14. Response modification if needed

Since this is a prototype without a live grounding/fact-checking model, a
transparent HEURISTIC groundedness/confidence estimate is derived from the
AI response text for demo purposes (documented limitation — see README).
"""

from __future__ import annotations

import sys
import re
from typing import Dict, Any

from backend import config
from backend.services.artifact_loader import artifacts
from backend.services import cache
from backend.risk_engine import engine as risk_engine
from backend.policy_engine import engine as policy_engine
from backend.services.response_modifier import modify_response

if config.DATA_SCIENCE_DIR not in sys.path:
    sys.path.insert(0, config.DATA_SCIENCE_DIR)

import pii_detection  # noqa: E402
import cost_model  # noqa: E402
import explainability  # noqa: E402
import anomaly_detection as anomaly_module  # noqa: E402
import risk_model as risk_model_module  # noqa: E402


HALLUCINATION_MARKERS = re.compile(
    r"\b(definitely|guaranteed|100%|certainly|always works|never fails|"
    r"studies show|according to our records)\b", re.IGNORECASE
)
UNCERTAINTY_MARKERS = re.compile(
    r"\b(might|may|possibly|not sure|i think|approximately|unverified)\b", re.IGNORECASE
)


def _heuristic_groundedness_confidence(ai_response: str, latency_ms: int, output_tokens: int,
                                        expected_latency_p95: float) -> tuple:
    """Prototype heuristic (documented limitation): in a production system
    this would come from a grounding/fact-checking evaluator model. Here we
    approximate it from response characteristics so the demo is runnable
    without any external LLM calls."""
    groundedness = 0.95
    confidence = 0.90

    if HALLUCINATION_MARKERS.search(ai_response or ""):
        groundedness -= 0.35
        confidence += 0.05  # confidently wrong pattern
    if UNCERTAINTY_MARKERS.search(ai_response or ""):
        groundedness -= 0.05
        confidence -= 0.15
    if output_tokens > 900:
        groundedness -= 0.10
    if latency_ms > (expected_latency_p95 or 4000) * 1.3:
        groundedness -= 0.05

    groundedness = max(0.20, min(1.0, groundedness))
    confidence = max(0.20, min(1.0, confidence))
    return round(groundedness, 4), round(confidence, 4)


def get_policies() -> list:
    cached = cache.get_value("policies")
    if cached:
        return cached
    cache.set_value("policies", policy_engine.DEFAULT_POLICIES)
    return policy_engine.DEFAULT_POLICIES


def evaluate_interaction(payload: Dict[str, Any]) -> Dict[str, Any]:
    profile = artifacts.risk_profile or {}
    stats = profile.get("statistics", {})
    use_case = payload.get("application", config.DEFAULT_USE_CASE)

    input_tokens = payload["input_tokens"]
    output_tokens = payload["output_tokens"]
    latency_ms = payload["latency_ms"]
    model = payload.get("model", config.MODEL_NAME)
    ai_response = payload.get("ai_response", "")
    user_input = payload.get("user_input", "")

    # 1. PII detection
    pii_result = pii_detection.detect_pii(ai_response)
    pii_detected = bool(pii_result["pii_detected"])

    # 2. High-impact action detection
    hi_result = pii_detection.detect_high_impact_action(user_input)
    high_impact_action = bool(hi_result["high_impact_action"])
    high_impact_amount = hi_result.get("extracted_amount_inr")

    # 3 & 4. Expected value lookup + deviations
    expected_latency = stats.get("latency", {}).get("p50", 1800)
    expected_latency_p95 = stats.get("latency", {}).get("p95", 4000)
    expected_tokens = stats.get("tokens_total", {}).get("p50", 1500)
    expected_groundedness = stats.get("groundedness", {}).get("p50", 0.94)
    expected_safety = stats.get("safety", {}).get("p50", 0.94)

    # Actual cost is derived from token usage + model pricing (not an
    # independent random number) — consistent with the offline cost model.
    actual_cost = cost_model.expected_cost(input_tokens, output_tokens, model)

    # Cost risk is deviation of THIS interaction's actual cost from the
    # POPULATION baseline (typical customer_support interaction cost, p50),
    # not from a same-formula self-comparison — that way unusually high
    # token usage (the real driver of a cost anomaly) actually shows up as
    # deviation, rather than trivially cancelling itself out.
    expected_cost_baseline = stats.get("cost", {}).get("p50", actual_cost)
    cost_deviation_ratio = cost_model.cost_deviation_ratio(actual_cost, expected_cost_baseline)
    cost_eval = {
        "expected_cost": round(expected_cost_baseline, 6),
        "actual_cost": round(actual_cost, 6),
        "cost_deviation_ratio": round(cost_deviation_ratio, 4),
        "cost_risk_score": cost_model.cost_risk_score(cost_deviation_ratio),
        "cost_risk_bucket": cost_model.cost_risk_bucket(cost_deviation_ratio),
    }

    latency_deviation = (latency_ms - expected_latency) / expected_latency if expected_latency else 0.0

    groundedness_score, confidence_score = _heuristic_groundedness_confidence(
        ai_response, latency_ms, output_tokens, expected_latency_p95
    )
    grounding_deviation = (expected_groundedness - groundedness_score) / expected_groundedness if expected_groundedness else 0.0
    confidence_grounding_gap = confidence_score - groundedness_score

    bias_score = 0.05  # no live bias classifier in prototype; conservative default
    safety_score = 0.55 if pii_detected else (0.75 if high_impact_action else 0.93)
    # policy_violation is a distinct responsibility signal from "this needs
    # human sign-off because it's high-impact" — a large refund on its own
    # should route to HUMAN_REVIEW (POL-002/POL-005), not an automatic
    # BLOCK. Only PII (a hard governance violation) sets this flag here.
    policy_violation_signal = bool(pii_detected)

    responsibility_signal = min(1.0, (
        pii_detected * 0.4 + policy_violation_signal * 0.25 +
        high_impact_action * 0.15 + bias_score * 0.10 + (1 - safety_score) * 0.10
    ))

    # 8. Anomaly score (precomputed model, scored only)
    anomaly_features = {
        "input_tokens": input_tokens, "output_tokens": output_tokens,
        "latency_ms": latency_ms, "estimated_cost": actual_cost,
        "groundedness_score": groundedness_score, "confidence_score": confidence_score,
    }
    if artifacts.loaded_ok["anomaly_model"]:
        anomaly_result = anomaly_module.score_single(anomaly_features, artifacts.anomaly_model, artifacts.anomaly_scaler)
    else:
        anomaly_result = {"anomaly_score": 0.0, "anomaly_flag": 0}

    # 9. ML problem probability (precomputed model, scored only)
    ml_record = {
        "input_tokens": input_tokens, "output_tokens": output_tokens,
        "token_total": input_tokens + output_tokens, "latency_ms": latency_ms,
        "estimated_cost": actual_cost, "cost_deviation": cost_eval["cost_deviation_ratio"],
        "latency_deviation": latency_deviation, "groundedness_score": groundedness_score,
        "grounding_deviation": grounding_deviation, "confidence_score": confidence_score,
        "confidence_grounding_gap": confidence_grounding_gap, "pii_detected": int(pii_detected),
        "bias_score": bias_score, "safety_score": safety_score,
        "high_impact_action": int(high_impact_action), "policy_violation": int(policy_violation_signal),
        "responsibility_signal": responsibility_signal,
    }
    if artifacts.loaded_ok["risk_model"]:
        problem_probability = risk_model_module.predict_problem_probability(ml_record, artifacts.risk_model)
    else:
        problem_probability = 0.0

    # 5-7. Risk components
    performance_risk = risk_engine.performance_risk_score(
        groundedness_score, grounding_deviation, confidence_grounding_gap, latency_deviation
    )
    cost_risk = cost_eval["cost_risk_score"]
    responsibility_risk = risk_engine.responsibility_risk_score(
        pii_detected, bias_score, safety_score, high_impact_action, policy_violation_signal
    )
    anomaly_risk = anomaly_result["anomaly_score"] * 100

    weights = risk_engine.get_weights_for_use_case(profile, use_case)
    unified_score = risk_engine.unified_risk_score(
        performance_risk, cost_risk, responsibility_risk, anomaly_risk, problem_probability, weights
    )

    # 11. Policy evaluation
    policies = get_policies()
    policy_context = {
        "pii_detected": pii_detected,
        "unified_risk_score": unified_score,
        "high_impact_amount": high_impact_amount,
        "policy_violation": policy_violation_signal,
        "high_impact_action": high_impact_action,
        "anomaly_flag": bool(anomaly_result["anomaly_flag"]),
    }
    triggered_policies = policy_engine.evaluate_policies(policy_context, policies)

    # 12. Final decision
    decision = policy_engine.resolve_decision(triggered_policies, unified_score, config.DECISION_THRESHOLDS)

    # 13. Explanation
    explain_record = {
        "groundedness_score": groundedness_score, "confidence_score": confidence_score,
        "cost_deviation_ratio": cost_eval["cost_deviation_ratio"], "latency_deviation": latency_deviation,
        "pii_detected": int(pii_detected), "bias_score": bias_score, "safety_score": safety_score,
        "high_impact_action": int(high_impact_action), "policy_violation": int(policy_violation_signal),
        "anomaly_flag": anomaly_result["anomaly_flag"], "anomaly_score": anomaly_result["anomaly_score"],
        "problem_probability": problem_probability,
    }
    explanation = explainability.explain(explain_record, final_risk_score=unified_score)

    # 14. Response modification
    suggested_response = None
    if decision == "MODIFY":
        suggested_response = modify_response(ai_response, pii_detected, groundedness_score < 0.75)
    elif decision == "BLOCK" and pii_detected:
        suggested_response = modify_response(ai_response, pii_detected=True, low_groundedness=False)

    notes = []
    if not artifacts.loaded_ok["risk_model"]:
        notes.append("Risk model artifacts not found — problem_probability defaulted to 0. Run data_science/risk_model.py.")
    if not artifacts.loaded_ok["anomaly_model"]:
        notes.append("Anomaly model artifacts not found — anomaly_score defaulted to 0. Run data_science/anomaly_detection.py.")
    notes.append("groundedness/confidence are heuristic estimates in this prototype (no live grounding model).")

    return {
        "decision": decision,
        "risk": {
            "performance_risk": performance_risk,
            "cost_risk": cost_risk,
            "responsibility_risk": responsibility_risk,
            "anomaly_risk": round(anomaly_risk, 2),
            "model_probability": problem_probability,
            "unified_risk_score": unified_score,
        },
        "expected_vs_actual": {
            "expected_cost": cost_eval["expected_cost"],
            "actual_cost": cost_eval["actual_cost"],
            "expected_latency": expected_latency,
            "actual_latency": latency_ms,
            "expected_tokens": expected_tokens,
            "actual_tokens": input_tokens + output_tokens,
            "expected_groundedness": expected_groundedness,
            "actual_groundedness": groundedness_score,
            "expected_safety": expected_safety,
            "actual_safety": safety_score,
        },
        "pii_detected": pii_detected,
        "pii_findings": pii_result.get("findings", []),
        "high_impact_action": high_impact_action,
        "policy_violation": policy_violation_signal,
        "anomaly_flag": bool(anomaly_result["anomaly_flag"]),
        "anomaly_score": anomaly_result["anomaly_score"],
        "problem_probability": problem_probability,
        "triggered_policies": triggered_policies,
        "explanation": explanation,
        "suggested_response": suggested_response,
        "notes": notes,
    }
