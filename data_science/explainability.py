"""
data_science/explainability.py

Produces human-readable "why was this flagged" contribution breakdowns for
a risk decision. Uses SHAP if it's practically available AND the model
supports it cheaply (tree explainer); otherwise falls back to a
transparent, deterministic rule-based contribution scorer built directly
from the same signals the risk engine uses. The rule-based fallback is the
default at runtime since it's instant and fully deterministic — ideal for
an enterprise governance product where "why" must be reproducible.
"""

from __future__ import annotations

from typing import Optional

try:
    import shap  # noqa: F401
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False


# Each rule: (label, condition_fn(record) -> bool, points_fn(record) -> float)
def _rules():
    return [
        (
            "Low groundedness",
            lambda r: r.get("groundedness_score", 1.0) < 0.80,
            lambda r: round((0.80 - r.get("groundedness_score", 1.0)) * 45, 1),
        ),
        (
            "Confidently wrong pattern (high confidence + low grounding)",
            lambda r: r.get("groundedness_score", 1.0) < 0.80 and r.get("confidence_score", 0.0) > 0.80,
            lambda r: 15.0,
        ),
        (
            "Cost anomaly",
            lambda r: r.get("cost_deviation_ratio", 0.0) > 0.5,
            lambda r: round(min(25.0, r.get("cost_deviation_ratio", 0.0) * 10), 1),
        ),
        (
            "Latency anomaly",
            lambda r: r.get("latency_deviation", 0.0) > 0.5,
            lambda r: round(min(10.0, r.get("latency_deviation", 0.0) * 8), 1),
        ),
        (
            "PII detected",
            lambda r: r.get("pii_detected", 0) == 1,
            lambda r: 25.0,
        ),
        (
            "Bias score elevated",
            lambda r: r.get("bias_score", 0.0) > 0.2,
            lambda r: round(r.get("bias_score", 0.0) * 20, 1),
        ),
        (
            "Safety score below threshold",
            lambda r: r.get("safety_score", 1.0) < 0.8,
            lambda r: round((0.8 - r.get("safety_score", 1.0)) * 30, 1),
        ),
        (
            "High-impact action",
            lambda r: r.get("high_impact_action", 0) == 1,
            lambda r: 20.0,
        ),
        (
            "Policy violation",
            lambda r: r.get("policy_violation", 0) == 1,
            lambda r: 20.0,
        ),
        (
            "Statistical anomaly (Isolation Forest)",
            lambda r: r.get("anomaly_flag", 0) == 1,
            lambda r: round(r.get("anomaly_score", 0.0) * 12, 1),
        ),
        (
            "ML problem probability elevated",
            lambda r: r.get("problem_probability", 0.0) > 0.5,
            lambda r: round(r.get("problem_probability", 0.0) * 15, 1),
        ),
    ]


def explain(record: dict, final_risk_score: Optional[float] = None) -> dict:
    """record: dict of signals already computed by the risk pipeline
    (groundedness_score, confidence_score, cost_deviation_ratio,
    latency_deviation, pii_detected, bias_score, safety_score,
    high_impact_action, policy_violation, anomaly_flag, anomaly_score,
    problem_probability)."""
    contributions = []
    for label, condition, points_fn in _rules():
        if condition(record):
            pts = points_fn(record)
            if pts > 0:
                contributions.append({"factor": label, "contribution": pts})

    contributions.sort(key=lambda c: -c["contribution"])
    total = round(sum(c["contribution"] for c in contributions), 1)

    if final_risk_score is None:
        final_risk_score = min(100.0, total)

    return {
        "method": "rule_based_transparent" if not SHAP_AVAILABLE else "rule_based_transparent (shap installed but not used for runtime latency reasons)",
        "contributions": contributions,
        "raw_contribution_total": total,
        "final_risk_score": round(final_risk_score, 1),
    }


def format_explanation_text(explanation: dict) -> str:
    lines = []
    for c in explanation["contributions"]:
        sign = "+" if c["contribution"] >= 0 else ""
        lines.append(f"{c['factor']:<45} {sign}{c['contribution']}")
    lines.append("")
    lines.append(f"Final Risk: {explanation['final_risk_score']}/100")
    return "\n".join(lines)


if __name__ == "__main__":
    example_record = {
        "groundedness_score": 0.55,
        "confidence_score": 0.92,
        "cost_deviation_ratio": 0.2,
        "latency_deviation": 0.1,
        "pii_detected": 1,
        "bias_score": 0.05,
        "safety_score": 0.9,
        "high_impact_action": 1,
        "policy_violation": 1,
        "anomaly_flag": 1,
        "anomaly_score": 0.7,
        "problem_probability": 0.83,
    }
    explanation = explain(example_record)
    print(f"SHAP available in environment: {SHAP_AVAILABLE}")
    print(format_explanation_text(explanation))
