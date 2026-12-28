"""
data_science/drift_detection.py

Compares a "historical" distribution window against a "recent" distribution
window for key runtime signals, using Population Stability Index (PSI) —
a standard, explainable, widely-used drift metric (no black box).

PSI interpretation (common industry rule of thumb):
    < 0.1  -> no significant drift
    0.1-0.25 -> moderate drift, worth monitoring
    > 0.25 -> significant drift, recalibration recommended
"""

from __future__ import annotations

import os
import numpy as np
import pandas as pd

MONITORED_FEATURES = ["estimated_cost", "latency_ms", "token_total", "groundedness_score", "safety_score"]

PSI_MODERATE_THRESHOLD = 0.10
PSI_SIGNIFICANT_THRESHOLD = 0.25


def _psi_for_feature(expected: pd.Series, actual: pd.Series, buckets: int = 10) -> float:
    """Population Stability Index between two samples of the same feature."""
    expected = expected.dropna().values
    actual = actual.dropna().values
    if len(expected) == 0 or len(actual) == 0:
        return 0.0

    breakpoints = np.linspace(0, 100, buckets + 1)
    cut_points = np.percentile(expected, breakpoints)
    cut_points[0] = -np.inf
    cut_points[-1] = np.inf
    cut_points = np.unique(cut_points)
    if len(cut_points) < 3:
        return 0.0

    expected_counts, _ = np.histogram(expected, bins=cut_points)
    actual_counts, _ = np.histogram(actual, bins=cut_points)

    expected_pct = expected_counts / max(1, expected_counts.sum())
    actual_pct = actual_counts / max(1, actual_counts.sum())

    # avoid div-by-zero / log(0)
    expected_pct = np.where(expected_pct == 0, 1e-4, expected_pct)
    actual_pct = np.where(actual_pct == 0, 1e-4, actual_pct)

    psi = np.sum((actual_pct - expected_pct) * np.log(actual_pct / expected_pct))
    return float(round(psi, 4))


def detect_drift(historical_df: pd.DataFrame, recent_df: pd.DataFrame) -> dict:
    feature_psi = {}
    for feat in MONITORED_FEATURES:
        if feat in historical_df.columns and feat in recent_df.columns:
            feature_psi[feat] = _psi_for_feature(historical_df[feat], recent_df[feat])

    affected_features = [f for f, v in feature_psi.items() if v >= PSI_MODERATE_THRESHOLD]
    overall_score = round(float(np.mean(list(feature_psi.values()))), 4) if feature_psi else 0.0
    drift_detected = overall_score >= PSI_MODERATE_THRESHOLD or any(
        v >= PSI_SIGNIFICANT_THRESHOLD for v in feature_psi.values()
    )

    if overall_score >= PSI_SIGNIFICANT_THRESHOLD:
        recommendation = "AI BEHAVIOR DRIFT DETECTED. Recalibrate Risk Profile."
    elif overall_score >= PSI_MODERATE_THRESHOLD:
        recommendation = "Moderate drift observed. Continue monitoring; consider recalibration soon."
    else:
        recommendation = "No significant drift detected. Risk profile remains valid."

    return {
        "drift_detected": bool(drift_detected),
        "drift_score": overall_score,
        "feature_psi": feature_psi,
        "affected_features": affected_features,
        "recommendation": recommendation,
        "method": "Population Stability Index (PSI), 10-bucket, historical-quantile binning",
    }


def simulate_recent_window_with_cost_drift(df: pd.DataFrame, n: int = 500, cost_multiplier: float = 2.5) -> pd.DataFrame:
    """Demo helper: builds a synthetic 'recent' window with an injected cost
    increase, used to power the Drift demo scenario in the UI."""
    sample = df.sample(n=min(n, len(df)), random_state=7).copy()
    sample["estimated_cost"] = sample["estimated_cost"] * cost_multiplier
    sample["latency_ms"] = (sample["latency_ms"] * 1.3).round()
    return sample


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from preprocessing import preprocess

    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_PATH = os.path.join(PROJECT_ROOT, "data", "sample_interactions.csv")
    df = preprocess(DATA_PATH)

    historical = df.sample(frac=0.7, random_state=1)
    recent_normal = df.drop(historical.index).sample(frac=1.0, random_state=2)
    result_no_drift = detect_drift(historical, recent_normal)
    print("No-drift check (recent = random remaining slice):")
    print(result_no_drift)

    recent_drifted = simulate_recent_window_with_cost_drift(df)
    result_drift = detect_drift(historical, recent_drifted)
    print("\nSimulated cost-drift scenario:")
    print(result_drift)
