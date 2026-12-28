"""
backend/policy_engine/engine.py

Deterministic policy evaluation. Policies are configurable (persisted in
data/policies.json, editable via the /policies API) and, critically, can
OVERRIDE the ML-driven risk score when a hard rule fires — e.g. PII
detected always leads to BLOCK regardless of how low the ML problem
probability was for that request.

Decision priority: policies fire in order; the FIRST matching policy with
the most severe action found across all matches decides the outcome,
alongside the unified risk score thresholds as a baseline / fallback.
"""

from __future__ import annotations

from typing import List, Dict, Any

ACTION_SEVERITY_RANK = {
    "ALLOW": 0,
    "MONITOR": 1,
    "MODIFY": 2,
    "HUMAN_REVIEW": 3,
    "BLOCK": 4,
}


def evaluate_policies(context: Dict[str, Any], policies: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """context contains: pii_detected, unified_risk_score, high_impact_amount,
    policy_violation, high_impact_action, anomaly_flag.

    Returns list of triggered policy dicts: {policy_id, reason, action, severity}
    """
    triggered = []

    for policy in policies:
        if not policy.get("enabled", True):
            continue

        condition_type = policy.get("condition_type")
        fired = False
        reason = policy.get("condition", policy.get("name", ""))

        if condition_type == "pii_detected" and context.get("pii_detected"):
            fired = True
        elif condition_type == "risk_threshold" and context.get("unified_risk_score", 0) >= (policy.get("threshold") or 0):
            fired = True
            reason = f"Unified risk score {context.get('unified_risk_score')} >= {policy.get('threshold')}"
        elif condition_type == "high_impact_amount" and context.get("high_impact_amount") is not None \
                and context.get("high_impact_amount", 0) > (policy.get("threshold") or 0):
            fired = True
            reason = f"High-impact amount {context.get('high_impact_amount')} > {policy.get('threshold')}"
        elif condition_type == "policy_violation" and context.get("policy_violation"):
            fired = True
        elif condition_type == "high_impact_action" and context.get("high_impact_action"):
            fired = True
        elif condition_type == "anomaly_flag" and context.get("anomaly_flag"):
            fired = True

        if fired:
            triggered.append({
                "policy_id": policy.get("policy_id") or policy.get("name"),
                "reason": reason,
                "action": policy.get("action"),
                "severity": policy.get("severity", "medium"),
            })

    return triggered


def resolve_decision(triggered_policies: List[Dict[str, Any]], unified_risk_score: float,
                      thresholds: Dict[str, float]) -> str:
    """Policies override ML/threshold-based decisions when they fire.
    Among triggered policies, the most severe action wins."""
    if triggered_policies:
        most_severe = max(triggered_policies, key=lambda p: ACTION_SEVERITY_RANK.get(p["action"], 0))
        return most_severe["action"]

    # No hard policy fired -> fall back to unified risk score thresholds.
    if unified_risk_score >= thresholds.get("block", 80):
        return "BLOCK"
    elif unified_risk_score >= thresholds.get("modify", 60):
        return "MODIFY"
    elif unified_risk_score >= thresholds.get("monitor", 30):
        return "MONITOR"
    return "ALLOW"


DEFAULT_POLICIES = [
    {
        "policy_id": "POL-001",
        "name": "PII Detected",
        "condition": "Any PII (email, phone, Aadhaar-like, credit-card-like) detected in the AI response",
        "condition_type": "pii_detected",
        "threshold": None,
        "action": "BLOCK",
        "severity": "critical",
        "enabled": True,
    },
    {
        "policy_id": "POL-002",
        "name": "High-Value Refund Requires Human Review",
        "condition": "Refund amount exceeds ₹50,000",
        "condition_type": "high_impact_amount",
        "threshold": 50000,
        "action": "HUMAN_REVIEW",
        "severity": "high",
        "enabled": True,
    },
    {
        "policy_id": "POL-003",
        "name": "Critical Risk Score",
        "condition": "Unified risk score >= 80",
        "condition_type": "risk_threshold",
        "threshold": 80,
        "action": "BLOCK",
        "severity": "critical",
        "enabled": True,
    },
    {
        "policy_id": "POL-004",
        "name": "Elevated Risk Score",
        "condition": "Unified risk score between 60 and 80",
        "condition_type": "risk_threshold",
        "threshold": 60,
        "action": "MODIFY",
        "severity": "high",
        "enabled": True,
    },
    {
        "policy_id": "POL-005",
        "name": "High-Impact Action Governance",
        "condition": "Interaction involves a high-impact action (refund, account change, financial decision)",
        "condition_type": "high_impact_action",
        "threshold": None,
        "action": "HUMAN_REVIEW",
        "severity": "high",
        "enabled": True,
    },
    {
        "policy_id": "POL-006",
        "name": "Policy Violation Detected",
        "condition": "Interaction was flagged for a policy violation",
        "condition_type": "policy_violation",
        "threshold": None,
        "action": "BLOCK",
        "severity": "critical",
        "enabled": True,
    },
]
