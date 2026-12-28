"""
backend/risk_engine/engine.py

Combines the independent Performance / Cost / Responsibility / Anomaly /
ML-probability signals into ONE unified 0-100 risk score, using
configurable, use-case-specific weights loaded from the risk profile
artifact (single source of truth — see data_science/baseline.py
DEFAULT_WEIGHTS). Weights are never hardcoded elsewhere in the codebase.
"""

from __future__ import annotations

from typing import Dict

DEFAULT_WEIGHTS = {
    "performance": 0.30,
    "cost": 0.20,
    "responsibility": 0.30,
    "anomaly": 0.10,
    "model_probability": 0.10,
}


def get_weights_for_use_case(risk_profile: dict, use_case: str) -> Dict[str, float]:
    weights_by_use_case = risk_profile.get("risk_weights", {})
    return weights_by_use_case.get(use_case, DEFAULT_WEIGHTS)


def performance_risk_score(groundedness: float, grounding_deviation: float,
                            confidence_grounding_gap: float, latency_deviation: float) -> float:
    """0-100. Rewards good grounding, penalizes low grounding, the
    'confidently wrong' pattern, and unusually elevated latency."""
    score = 0.0
    score += max(0.0, (0.85 - groundedness)) * 100  # weight low grounding heavily
    score += max(0.0, grounding_deviation) * 40
    if confidence_grounding_gap > 0.15:
        score += 20  # confidently wrong bonus penalty
    score += max(0.0, latency_deviation) * 15
    return round(min(100.0, score), 2)


def responsibility_risk_score(pii_detected: bool, bias_score: float, safety_score: float,
                               high_impact_action: bool, policy_violation: bool) -> float:
    score = 0.0
    if pii_detected:
        score += 45
    score += bias_score * 25
    score += max(0.0, (0.85 - safety_score)) * 60
    if high_impact_action:
        score += 20
    if policy_violation:
        score += 25
    return round(min(100.0, score), 2)


def unified_risk_score(performance_risk: float, cost_risk: float, responsibility_risk: float,
                        anomaly_risk: float, model_probability: float,
                        weights: Dict[str, float]) -> float:
    model_prob_component = model_probability * 100
    score = (
        performance_risk * weights.get("performance", DEFAULT_WEIGHTS["performance"])
        + cost_risk * weights.get("cost", DEFAULT_WEIGHTS["cost"])
        + responsibility_risk * weights.get("responsibility", DEFAULT_WEIGHTS["responsibility"])
        + anomaly_risk * weights.get("anomaly", DEFAULT_WEIGHTS["anomaly"])
        + model_prob_component * weights.get("model_probability", DEFAULT_WEIGHTS["model_probability"])
    )
    return round(min(100.0, max(0.0, score)), 2)
