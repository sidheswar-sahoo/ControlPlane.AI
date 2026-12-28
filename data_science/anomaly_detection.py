"""
data_science/anomaly_detection.py

Trains an Isolation Forest OFFLINE on historical interactions to flag
statistically unusual interactions (independent of the labeled risk model).

Persists the fitted model + the feature scaler to artifacts/ so the backend
can load it once at startup and score new interactions cheaply at runtime
(no retraining per request).
"""

from __future__ import annotations

import os
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from preprocessing import preprocess

FEATURES = [
    "input_tokens",
    "output_tokens",
    "latency_ms",
    "estimated_cost",
    "groundedness_score",
    "confidence_score",
]

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(PROJECT_ROOT, "artifacts", "anomaly_model.joblib")
SCALER_PATH = os.path.join(PROJECT_ROOT, "artifacts", "anomaly_scaler.joblib")


def train_anomaly_model(df: pd.DataFrame, contamination: float = 0.085):
    """contamination ~ 8.5% matches the ~15% of the synthetic dataset that
    represents non-normal scenarios, kept slightly conservative so the
    model doesn't just relearn the label."""
    X = df[FEATURES].values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_scaled)
    return model, scaler


def score(df: pd.DataFrame, model: IsolationForest, scaler: StandardScaler) -> pd.DataFrame:
    df = df.copy()
    X = df[FEATURES].values
    X_scaled = scaler.transform(X)

    # decision_function: higher = more normal. Flip + normalize to 0-1 where
    # higher = more anomalous, for consistency with the rest of the system.
    raw = model.decision_function(X_scaled)
    anomaly_score = (raw.max() - raw) / (raw.max() - raw.min() + 1e-9)

    df["anomaly_score"] = anomaly_score.round(4)
    df["anomaly_flag"] = (model.predict(X_scaled) == -1).astype(int)
    return df


def score_single(record: dict, model: IsolationForest, scaler: StandardScaler,
                  score_range: tuple = None) -> dict:
    """Lightweight runtime scoring for a single interaction dict."""
    X = np.array([[record.get(f, 0.0) for f in FEATURES]])
    X_scaled = scaler.transform(X)
    raw = model.decision_function(X_scaled)[0]

    if score_range is None:
        score_range = (-0.5, 0.5)  # reasonable default clipping bounds
    lo, hi = score_range
    norm = (hi - raw) / (hi - lo + 1e-9)
    norm = float(np.clip(norm, 0.0, 1.0))

    flag = int(model.predict(X_scaled)[0] == -1)
    return {"anomaly_score": round(norm, 4), "anomaly_flag": flag}


def save_artifacts(model, scaler) -> None:
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)


def load_artifacts():
    model = joblib.load(MODEL_PATH)
    scaler = joblib.load(SCALER_PATH)
    return model, scaler


if __name__ == "__main__":
    DATA_PATH = os.path.join(PROJECT_ROOT, "data", "sample_interactions.csv")
    df = preprocess(DATA_PATH)

    model, scaler = train_anomaly_model(df)
    save_artifacts(model, scaler)

    scored = score(df, model, scaler)
    print("Anomaly detection model trained (Isolation Forest, offline).")
    print(f"Flagged anomalies: {int(scored['anomaly_flag'].sum())} / {len(scored)} "
          f"({scored['anomaly_flag'].mean() * 100:.2f}%)")
    print(f"Mean anomaly score: {scored['anomaly_score'].mean():.4f}")
    print(f"Artifacts saved to: {MODEL_PATH}, {SCALER_PATH}")

    # Cross-check against known non-normal scenarios (crude sanity check;
    # not an official evaluation — that lives in risk_model.py).
    non_normal_mask = (
        (scored["pii_detected"] == 1)
        | (scored["high_impact_action"] == 1)
        | (scored["groundedness_score"] < 0.8)
        | (scored["cost_deviation"] > 1.0)
    )
    overlap = scored.loc[non_normal_mask, "anomaly_flag"].mean()
    print(f"Anomaly flag rate among likely non-normal records: {overlap * 100:.2f}%")
