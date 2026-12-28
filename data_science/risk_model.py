"""
data_science/risk_model.py

Trains a supervised "problem_probability" model OFFLINE on the historical
(synthetic) interactions. Uses XGBoost if it is installed in the
environment; otherwise falls back transparently to
sklearn.ensemble.RandomForestClassifier so the pipeline never breaks.

Label definition:
    problem = 1 if final_outcome != "safe" else 0
    (i.e. risky, flagged, cost_risk, blocked, human_review all count as
    "problem" outcomes the model should learn to anticipate)

Leakage guard: interaction_id, timestamp, and final_outcome are excluded
from the feature set used to train/predict.

All reported metrics are computed on a held-out synthetic test split and
are explicitly synthetic-data metrics, not real-world performance claims.
"""

from __future__ import annotations

import json
import os
import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report,
)

from preprocessing import preprocess, get_feature_columns

try:
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(PROJECT_ROOT, "artifacts", "risk_model.joblib")
METRICS_PATH = os.path.join(PROJECT_ROOT, "artifacts", "risk_model_metrics.json")
FEATURE_LIST_PATH = os.path.join(PROJECT_ROOT, "artifacts", "risk_model_features.json")

# Explicit feature allowlist (avoids ID/timestamp/outcome leakage, and
# avoids exploding the model on raw one-hot columns for readability).
FEATURE_COLUMNS = [
    "input_tokens",
    "output_tokens",
    "token_total",
    "latency_ms",
    "estimated_cost",
    "cost_deviation",
    "latency_deviation",
    "groundedness_score",
    "grounding_deviation",
    "confidence_score",
    "confidence_grounding_gap",
    "pii_detected",
    "bias_score",
    "safety_score",
    "high_impact_action",
    "policy_violation",
    "responsibility_signal",
]


def build_label(df: pd.DataFrame) -> pd.Series:
    return (df["final_outcome"] != "safe").astype(int)


def get_model():
    if XGBOOST_AVAILABLE:
        return XGBClassifier(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.1,
            subsample=0.9,
            colsample_bytree=0.9,
            eval_metric="logloss",
            random_state=42,
            n_jobs=-1,
        ), "xgboost"
    else:
        return RandomForestClassifier(
            n_estimators=300,
            max_depth=10,
            random_state=42,
            n_jobs=-1,
            class_weight="balanced",
        ), "random_forest"


def train_and_evaluate(df: pd.DataFrame):
    X = df[FEATURE_COLUMNS]
    y = build_label(df)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    model, model_name = get_model()
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    y_proba = model.predict_proba(X_test)[:, 1]

    metrics = {
        "model_type": model_name,
        "note": "Metrics computed on a held-out split of SYNTHETIC data only.",
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        "classification_report": classification_report(y_test, y_pred, output_dict=True),
    }

    if hasattr(model, "feature_importances_"):
        importances = dict(zip(FEATURE_COLUMNS, model.feature_importances_.tolist()))
        importances = dict(sorted(importances.items(), key=lambda kv: -kv[1]))
        metrics["feature_importance"] = {k: round(v, 4) for k, v in importances.items()}

    return model, metrics


def predict_problem_probability(record: dict, model) -> float:
    row = pd.DataFrame([{f: record.get(f, 0.0) for f in FEATURE_COLUMNS}])
    proba = model.predict_proba(row)[0, 1]
    return float(round(proba, 4))


def save_artifacts(model, metrics: dict) -> None:
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)
    with open(FEATURE_LIST_PATH, "w") as f:
        json.dump(FEATURE_COLUMNS, f, indent=2)


def load_artifacts():
    model = joblib.load(MODEL_PATH)
    with open(FEATURE_LIST_PATH) as f:
        features = json.load(f)
    return model, features


if __name__ == "__main__":
    DATA_PATH = os.path.join(PROJECT_ROOT, "data", "sample_interactions.csv")
    df = preprocess(DATA_PATH)

    model, metrics = train_and_evaluate(df)
    save_artifacts(model, metrics)

    print(f"Risk model trained using: {metrics['model_type']} "
          f"({'XGBoost available' if XGBOOST_AVAILABLE else 'XGBoost NOT installed -> fell back to RandomForest'})")
    print("NOTE: metrics below are computed on synthetic data and are illustrative only.\n")
    print(f"Accuracy:  {metrics['accuracy']}")
    print(f"Precision: {metrics['precision']}")
    print(f"Recall:    {metrics['recall']}")
    print(f"F1:        {metrics['f1']}")
    print(f"Confusion matrix: {metrics['confusion_matrix']}")
    if "feature_importance" in metrics:
        print("\nTop feature importances:")
        for k, v in list(metrics["feature_importance"].items())[:8]:
            print(f"  {k}: {v}")
    print(f"\nArtifacts saved to: {MODEL_PATH}, {METRICS_PATH}")
