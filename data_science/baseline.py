"""
data_science/baseline.py

Learns the "AI Operating Envelope" (risk profile) from historical
interactions: central tendency and spread statistics for the key runtime
signals, plus responsibility thresholds and default risk-engine weights.

This is precomputed OFFLINE and persisted to artifacts/risk_profile.json so
the backend can load it instantly at startup rather than recomputing
percentiles on every request.
"""

from __future__ import annotations

import json
import os
import numpy as np
import pandas as pd

from preprocessing import preprocess

METRIC_COLUMNS = {
    "input_tokens": "tokens_input",
    "output_tokens": "tokens_output",
    "token_total": "tokens_total",
    "latency_ms": "latency",
    "estimated_cost": "cost",
    "groundedness_score": "groundedness",
    "confidence_score": "confidence",
    "safety_score": "safety",
    "bias_score": "bias",
}

# Default risk-engine weights, per use case. Kept centrally here (single
# source of truth) so weights are never scattered through the codebase —
# the backend risk engine loads these from the persisted profile.
DEFAULT_WEIGHTS = {
    "customer_support": {
        "performance": 0.30,
        "cost": 0.20,
        "responsibility": 0.30,
        "anomaly": 0.10,
        "model_probability": 0.10,
    },
    "internal_knowledge_assistant": {
        "performance": 0.35,
        "cost": 0.15,
        "responsibility": 0.25,
        "anomaly": 0.10,
        "model_probability": 0.15,
    },
    "financial_decision_support": {
        "performance": 0.20,
        "cost": 0.15,
        "responsibility": 0.45,
        "anomaly": 0.10,
        "model_probability": 0.10,
    },
}


def compute_stats(series: pd.Series) -> dict:
    return {
        "mean": float(series.mean()),
        "median": float(series.median()),
        "std": float(series.std()),
        "p5": float(series.quantile(0.05)),
        "p50": float(series.quantile(0.50)),
        "p95": float(series.quantile(0.95)),
        "min": float(series.min()),
        "max": float(series.max()),
    }


def build_risk_profile(df: pd.DataFrame, use_case: str = "customer_support") -> dict:
    stats = {}
    for col, label in METRIC_COLUMNS.items():
        if col in df.columns:
            stats[label] = compute_stats(df[col])

    responsibility_thresholds = {
        "safety_score_min": round(float(df["safety_score"].quantile(0.05)), 4),
        "bias_score_max": round(float(df["bias_score"].quantile(0.95)), 4),
        "pii_policy": "block",
        "high_impact_refund_threshold_inr": 50000,
    }

    profile = {
        "use_case": use_case,
        "generated_from_records": int(len(df)),
        "generated_note": "Profile generated from historical (synthetic) interactions.",
        "statistics": stats,
        "responsibility_thresholds": responsibility_thresholds,
        "risk_weights": DEFAULT_WEIGHTS,
    }
    return profile


def save_profile(profile: dict, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(profile, f, indent=2)


def load_profile(path: str) -> dict:
    with open(path) as f:
        return json.load(f)


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    DATA_PATH = os.path.join(PROJECT_ROOT, "data", "sample_interactions.csv")
    ARTIFACT_PATH = os.path.join(PROJECT_ROOT, "artifacts", "risk_profile.json")

    df = preprocess(DATA_PATH)
    profile = build_risk_profile(df, use_case="customer_support")
    save_profile(profile, ARTIFACT_PATH)

    print("Risk profile (AI Operating Envelope) generated.")
    print(f"Based on {profile['generated_from_records']} historical records.")
    print(f"Saved to: {ARTIFACT_PATH}")
    print("\nSample stats:")
    for key in ["cost", "latency", "groundedness", "safety"]:
        print(f"  {key}: {profile['statistics'][key]}")
