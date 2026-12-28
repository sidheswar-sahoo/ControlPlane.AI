"""
backend/api/routes.py

All FastAPI route handlers, kept separate from main.py (which just wires
up the app, middleware, and startup events).
"""

from __future__ import annotations

import os
import sys
import json
import uuid
import datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend import config
from backend.models import schemas
from backend.models.db import (
    get_db, Interaction, RiskProfileRecord, PolicyRecord, Incident, Feedback, DriftEvent,
)
from backend.services.artifact_loader import artifacts
from backend.services.evaluation_service import evaluate_interaction, get_policies
from backend.services import cache
from backend.policy_engine.engine import DEFAULT_POLICIES

if config.DATA_SCIENCE_DIR not in sys.path:
    sys.path.insert(0, config.DATA_SCIENCE_DIR)

router = APIRouter()


# ---------------------------------------------------------------------------
# Health & profile
# ---------------------------------------------------------------------------

@router.get("/health")
def health():
    return {
        "status": "ok",
        "demo_mode": config.DEMO_MODE,
        "cache_backend": cache.backend_name(),
        "artifacts_loaded": artifacts.loaded_ok,
        "timestamp": datetime.datetime.utcnow().isoformat(),
    }


@router.get("/risk-profile")
def get_risk_profile():
    if not artifacts.risk_profile:
        raise HTTPException(status_code=503, detail="Risk profile not loaded. Run data_science/baseline.py first.")
    return artifacts.risk_profile


@router.post("/profile/recalculate")
def recalculate_profile(db: Session = Depends(get_db)):
    """Recomputes the risk profile from the current dataset (and any stored
    interactions) and hot-reloads it into the running artifacts singleton."""
    import baseline as baseline_module
    import preprocessing as preprocessing_module

    data_path = os.path.join(config.DATA_DIR, "sample_interactions.csv")
    df = preprocessing_module.preprocess(data_path)
    profile = baseline_module.build_risk_profile(df, use_case=config.DEFAULT_USE_CASE)

    artifact_path = os.path.join(config.ARTIFACTS_DIR, "risk_profile.json")
    baseline_module.save_profile(profile, artifact_path)
    artifacts.risk_profile = profile

    record = RiskProfileRecord(use_case=config.DEFAULT_USE_CASE, profile_json=profile)
    db.add(record)
    db.commit()

    return {"status": "recalculated", "generated_from_records": profile["generated_from_records"]}


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------

@router.get("/dashboard/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    total = db.query(func.count(Interaction.id)).scalar() or 0

    decision_counts = {}
    for decision in ["ALLOW", "MONITOR", "MODIFY", "BLOCK", "HUMAN_REVIEW"]:
        decision_counts[decision] = db.query(func.count(Interaction.id)).filter(
            Interaction.decision == decision
        ).scalar() or 0

    avg_perf = 0.0
    avg_cost = 0.0
    avg_resp = 0.0
    avg_anomaly_rate = 0.0
    avg_unified = 0.0
    if total > 0:
        avg_unified = db.query(func.avg(Interaction.unified_risk_score)).scalar() or 0.0
        avg_anomaly_rate = (db.query(func.count(Interaction.id)).filter(Interaction.anomaly_flag == True).scalar() or 0) / total  # noqa: E712

    recent_incidents = db.query(Incident).order_by(Incident.created_at.desc()).limit(10).all()

    health_score = round(max(0.0, 100.0 - float(avg_unified)), 1)

    return {
        "ai_health_score": health_score,
        "total_interactions": total,
        "risk_distribution": decision_counts,
        "avg_unified_risk_score": round(float(avg_unified), 2),
        "anomaly_rate": round(avg_anomaly_rate * 100, 2),
        "recent_incidents": [
            {
                "id": i.id, "created_at": i.created_at.isoformat(), "application": i.application,
                "risk_score": i.risk_score, "incident_type": i.incident_type,
                "decision": i.decision, "status": i.status,
            } for i in recent_incidents
        ],
        "note": "Metrics reflect interactions evaluated via this running backend instance (empty until you run /evaluate a few times, or seed via demo scenarios).",
    }


# ---------------------------------------------------------------------------
# Evaluate
# ---------------------------------------------------------------------------

def _persist_evaluation(db: Session, req: schemas.EvaluateRequest, result: dict) -> str:
    interaction_id = str(uuid.uuid4())
    record = Interaction(
        id=interaction_id,
        application=req.application,
        model=req.model,
        user_type=req.user_type,
        user_input=req.user_input,
        ai_response=req.ai_response,
        input_tokens=req.input_tokens,
        output_tokens=req.output_tokens,
        latency_ms=req.latency_ms,
        estimated_cost=result["expected_vs_actual"]["actual_cost"],
        groundedness_score=result["expected_vs_actual"]["actual_groundedness"],
        confidence_score=result["risk"]["model_probability"],
        pii_detected=result["pii_detected"],
        bias_score=0.0,
        safety_score=result["expected_vs_actual"]["actual_safety"],
        high_impact_action=result["high_impact_action"],
        policy_violation=result["policy_violation"],
        human_override=(result["decision"] == "HUMAN_REVIEW"),
        anomaly_score=result["anomaly_score"],
        anomaly_flag=result["anomaly_flag"],
        problem_probability=result["problem_probability"],
        unified_risk_score=result["risk"]["unified_risk_score"],
        decision=result["decision"],
        explanation=result["explanation"],
    )
    db.add(record)

    if result["decision"] in ("BLOCK", "HUMAN_REVIEW", "MODIFY") or result["anomaly_flag"]:
        incident_type = "pii" if result["pii_detected"] else (
            "high_impact" if result["high_impact_action"] else (
                "cost_anomaly" if result["risk"]["cost_risk"] > 50 else (
                    "performance" if result["risk"]["performance_risk"] > 50 else "general"
                )
            )
        )
        incident = Incident(
            interaction_id=interaction_id,
            application=req.application,
            risk_score=result["risk"]["unified_risk_score"],
            incident_type=incident_type,
            decision=result["decision"],
            status="open",
            details=result,
        )
        db.add(incident)

    db.commit()
    return interaction_id


@router.post("/evaluate", response_model=schemas.EvaluateResponse)
def evaluate(req: schemas.EvaluateRequest, db: Session = Depends(get_db)):
    result = evaluate_interaction(req.model_dump())
    interaction_id = _persist_evaluation(db, req, result)
    return {"interaction_id": interaction_id, **result}


@router.post("/evaluate/batch")
def evaluate_batch(req: schemas.BatchEvaluateRequest, db: Session = Depends(get_db)):
    results = []
    for item in req.items:
        result = evaluate_interaction(item.model_dump())
        interaction_id = _persist_evaluation(db, item, result)
        results.append({"interaction_id": interaction_id, **result})
    return {"count": len(results), "results": results}


# ---------------------------------------------------------------------------
# Interactions & incidents
# ---------------------------------------------------------------------------

@router.get("/interactions")
def list_interactions(limit: int = 50, db: Session = Depends(get_db)):
    rows = db.query(Interaction).order_by(Interaction.created_at.desc()).limit(limit).all()
    return [
        {
            "id": r.id, "created_at": r.created_at.isoformat(), "application": r.application,
            "model": r.model, "decision": r.decision, "unified_risk_score": r.unified_risk_score,
            "pii_detected": r.pii_detected, "high_impact_action": r.high_impact_action,
            "anomaly_flag": r.anomaly_flag,
        } for r in rows
    ]


@router.get("/interactions/{interaction_id}")
def get_interaction(interaction_id: str, db: Session = Depends(get_db)):
    row = db.query(Interaction).filter(Interaction.id == interaction_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Interaction not found")
    return {
        "id": row.id, "created_at": row.created_at.isoformat(), "application": row.application,
        "model": row.model, "user_type": row.user_type, "user_input": row.user_input,
        "ai_response": row.ai_response, "input_tokens": row.input_tokens,
        "output_tokens": row.output_tokens, "latency_ms": row.latency_ms,
        "estimated_cost": row.estimated_cost, "groundedness_score": row.groundedness_score,
        "pii_detected": row.pii_detected, "safety_score": row.safety_score,
        "high_impact_action": row.high_impact_action, "policy_violation": row.policy_violation,
        "human_override": row.human_override, "anomaly_score": row.anomaly_score,
        "anomaly_flag": row.anomaly_flag, "problem_probability": row.problem_probability,
        "unified_risk_score": row.unified_risk_score, "decision": row.decision,
        "explanation": row.explanation,
    }


@router.get("/incidents")
def list_incidents(decision: str = None, incident_type: str = None, application: str = None,
                    db: Session = Depends(get_db)):
    query = db.query(Incident)
    if decision:
        query = query.filter(Incident.decision == decision)
    if incident_type:
        query = query.filter(Incident.incident_type == incident_type)
    if application:
        query = query.filter(Incident.application == application)
    rows = query.order_by(Incident.created_at.desc()).limit(200).all()
    return [
        {
            "id": r.id, "interaction_id": r.interaction_id, "created_at": r.created_at.isoformat(),
            "application": r.application, "risk_score": r.risk_score,
            "incident_type": r.incident_type, "decision": r.decision, "status": r.status,
        } for r in rows
    ]


# ---------------------------------------------------------------------------
# Drift
# ---------------------------------------------------------------------------

@router.get("/drift")
def get_drift(db: Session = Depends(get_db)):
    import drift_detection as drift_module
    import preprocessing as preprocessing_module

    data_path = os.path.join(config.DATA_DIR, "sample_interactions.csv")
    df = preprocessing_module.preprocess(data_path)

    historical = df.sample(frac=0.7, random_state=1)
    remainder = df.drop(historical.index)

    # If real evaluated interactions exist in the DB, prefer using their
    # distribution as the "recent" window (real drift signal). Otherwise
    # fall back to the built-in demo drift simulation for presentation
    # purposes.
    recent_rows = db.query(Interaction).order_by(Interaction.created_at.desc()).limit(500).all()
    if len(recent_rows) >= 30:
        import pandas as pd
        recent_df = pd.DataFrame([{
            "estimated_cost": r.estimated_cost, "latency_ms": r.latency_ms,
            "token_total": r.input_tokens + r.output_tokens if r.input_tokens else 0,
            "groundedness_score": r.groundedness_score, "safety_score": r.safety_score,
        } for r in recent_rows])
        source = "live_evaluated_interactions"
    else:
        recent_df = drift_module.simulate_recent_window_with_cost_drift(remainder)
        source = "simulated_demo_window (not enough live /evaluate calls yet)"

    result = drift_module.detect_drift(historical, recent_df)
    result["source"] = source

    event = DriftEvent(
        drift_detected=result["drift_detected"], drift_score=result["drift_score"],
        affected_features=result["affected_features"], recommendation=result["recommendation"],
    )
    db.add(event)
    db.commit()

    return result


# ---------------------------------------------------------------------------
# Feedback
# ---------------------------------------------------------------------------

@router.post("/feedback")
def submit_feedback(req: schemas.FeedbackRequest, db: Session = Depends(get_db)):
    record = Feedback(
        interaction_id=req.interaction_id, feedback_type=req.feedback_type, comment=req.comment,
    )
    db.add(record)
    db.commit()
    return {
        "status": "recorded",
        "note": (
            "Feedback is stored for future offline profile recalibration and model "
            "retraining (data_science/baseline.py, data_science/risk_model.py). "
            "This prototype does not perform autonomous online learning."
        ),
    }


# ---------------------------------------------------------------------------
# Policies
# ---------------------------------------------------------------------------

@router.get("/policies")
def get_all_policies():
    return get_policies()


@router.post("/policies")
def add_policy(policy: schemas.PolicyRule):
    policies = get_policies()
    new_policy = policy.model_dump()
    if not new_policy.get("policy_id"):
        new_policy["policy_id"] = f"POL-{len(policies) + 1:03d}"
    policies.append(new_policy)
    cache.set_value("policies", policies)

    # Persist to data/policies.json so it survives restarts.
    path = os.path.join(config.DATA_DIR, "policies.json")
    with open(path, "w") as f:
        json.dump(policies, f, indent=2)

    return {"status": "added", "policy": new_policy, "total_policies": len(policies)}


# ---------------------------------------------------------------------------
# Data Science analytics (supplementary endpoint powering the frontend's
# Data Science Analytics page — not one of the core required endpoints, but
# needed so that page isn't hardcoded/fake).
# ---------------------------------------------------------------------------

@router.get("/data-science/summary")
def data_science_summary():
    import pandas as pd

    data_path = os.path.join(config.DATA_DIR, "sample_interactions.csv")
    if not os.path.exists(data_path):
        raise HTTPException(status_code=503, detail="Dataset not found. Run data_science/generate_dataset.py.")

    df = pd.read_csv(data_path)

    outcome_counts = df["final_outcome"].value_counts().to_dict()
    scenario_distribution = {
        "normal": int((df["final_outcome"] == "safe").sum()),
        "performance": int(df["final_outcome"].isin(["risky", "flagged"]).sum()),
        "cost_anomaly": int((df["final_outcome"] == "cost_risk").sum()),
        "pii": int(((df["final_outcome"] == "blocked") & (df["pii_detected"] == 1)).sum()),
        "high_impact": int((
            (df["final_outcome"] == "human_review") |
            ((df["final_outcome"] == "blocked") & (df["pii_detected"] == 0))
        ).sum()),
    }

    def hist(series, bins=10):
        counts, edges = __import__("numpy").histogram(series, bins=bins)
        return {"counts": counts.tolist(), "bin_edges": [round(float(e), 4) for e in edges]}

    metrics_path = os.path.join(config.ARTIFACTS_DIR, "risk_model_metrics.json")
    model_metrics = {}
    if os.path.exists(metrics_path):
        with open(metrics_path) as f:
            model_metrics = json.load(f)

    return {
        "dataset_size": int(len(df)),
        "outcome_counts": outcome_counts,
        "scenario_distribution": scenario_distribution,
        "cost_distribution": hist(df["estimated_cost"]),
        "latency_distribution": hist(df["latency_ms"]),
        "groundedness_distribution": hist(df["groundedness_score"]),
        "model_metrics": model_metrics,
        "label": "Synthetic Prototype Dataset",
    }
