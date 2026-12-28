"""
backend/models/schemas.py

Pydantic models for API request/response validation.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class EvaluateRequest(BaseModel):
    application: str = Field(default="customer_support")
    model: str = Field(default="model-a")
    user_input: str
    ai_response: str
    input_tokens: int = Field(gt=0)
    output_tokens: int = Field(gt=0)
    latency_ms: int = Field(gt=0)
    user_type: Optional[str] = "customer"


class BatchEvaluateRequest(BaseModel):
    items: List[EvaluateRequest]


class ExpectedActual(BaseModel):
    expected_cost: float
    actual_cost: float
    expected_latency: float
    actual_latency: float
    expected_tokens: float
    actual_tokens: float
    expected_groundedness: float
    actual_groundedness: float
    expected_safety: float
    actual_safety: float


class RiskBreakdown(BaseModel):
    performance_risk: float
    cost_risk: float
    responsibility_risk: float
    anomaly_risk: float
    model_probability: float
    unified_risk_score: float


class PolicyTrigger(BaseModel):
    policy_id: str
    reason: str
    action: str
    severity: str


class EvaluateResponse(BaseModel):
    interaction_id: str
    decision: str
    risk: RiskBreakdown
    expected_vs_actual: ExpectedActual
    pii_detected: bool
    pii_findings: List[Dict[str, Any]] = []
    high_impact_action: bool
    policy_violation: bool
    anomaly_flag: bool
    anomaly_score: float
    problem_probability: float
    triggered_policies: List[PolicyTrigger]
    explanation: Dict[str, Any]
    suggested_response: Optional[str] = None
    notes: List[str] = []


class FeedbackRequest(BaseModel):
    interaction_id: str
    feedback_type: str  # correct_flag | false_positive | false_negative | human_approved | human_rejected
    comment: Optional[str] = None


class PolicyRule(BaseModel):
    policy_id: Optional[str] = None
    name: str
    condition: str  # human-readable description of the condition
    condition_type: str  # pii_detected | risk_threshold | high_impact_amount | policy_violation | custom
    threshold: Optional[float] = None
    action: str  # ALLOW | MONITOR | MODIFY | BLOCK | HUMAN_REVIEW
    severity: str = "medium"
    enabled: bool = True
