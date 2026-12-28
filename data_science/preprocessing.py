"""
data_science/preprocessing.py

Loads the synthetic ControlPlane.ai interaction dataset, validates its
schema, cleans it, encodes categorical variables, and builds derived
features used by the baseline, anomaly, risk, and cost models downstream.

IMPORTANT: `final_outcome` (and `interaction_id` / `timestamp`) are never
used as predictive features. They are kept only as labels/identifiers so
callers can filter on them explicitly if needed.
"""

from __future__ import annotations

import os
import numpy as np
import pandas as pd

REQUIRED_COLUMNS = [
    "interaction_id",
    "timestamp",
    "use_case",
    "model",
    "user_type",
    "input_tokens",
    "output_tokens",
    "latency_ms",
    "estimated_cost",
    "groundedness_score",
    "confidence_score",
    "pii_detected",
    "bias_score",
    "safety_score",
    "high_impact_action",
    "policy_violation",
    "human_override",
    "final_outcome",
]

SCORE_COLUMNS = ["groundedness_score", "confidence_score", "bias_score", "safety_score"]
BINARY_COLUMNS = ["pii_detected", "high_impact_action", "policy_violation", "human_override"]
POSITIVE_COLUMNS = ["input_tokens", "output_tokens", "latency_ms", "estimated_cost"]

# Synthetic model pricing assumptions, shared with cost_model.py, used to
# compute "expected_cost" for deviation features.
MODEL_PRICING = {
    "model-a": {"input_rate": 0.0015, "output_rate": 0.0020},
    "model-b": {"input_rate": 0.0050, "output_rate": 0.0080},
    "model-c": {"input_rate": 0.0150, "output_rate": 0.0250},
}


def load_data(path: str) -> pd.DataFrame:
    if not os.path.exists(path):
        raise FileNotFoundError(f"Dataset not found at {path}")
    df = pd.read_csv(path)
    return df


def validate_schema(df: pd.DataFrame) -> None:
    missing = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}")


def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    n_before = len(df)
    df = df.dropna(subset=REQUIRED_COLUMNS)
    n_after = len(df)
    if n_after < n_before:
        print(f"[preprocessing] Dropped {n_before - n_after} rows with missing values.")
    return df


def validate_ranges(df: pd.DataFrame) -> pd.DataFrame:
    """Clip values into their expected valid ranges rather than dropping them,
    so a handful of noisy records don't blow up the pipeline."""
    df = df.copy()
    for col in SCORE_COLUMNS:
        df[col] = df[col].clip(0.0, 1.0)
    for col in POSITIVE_COLUMNS:
        df[col] = df[col].clip(lower=0.000001)
    for col in BINARY_COLUMNS:
        df[col] = df[col].clip(0, 1).round().astype(int)
    return df


def encode_categoricals(df: pd.DataFrame) -> pd.DataFrame:
    """One-hot encode low-cardinality categoricals used by ML models.
    Keeps the original string columns intact for readability/UI use."""
    df = df.copy()
    for col in ["model", "user_type", "use_case"]:
        dummies = pd.get_dummies(df[col], prefix=col, dtype=int)
        df = pd.concat([df, dummies], axis=1)
    return df


def _expected_cost(row: pd.Series) -> float:
    pricing = MODEL_PRICING.get(row["model"], MODEL_PRICING["model-b"])
    return (row["input_tokens"] / 1000.0) * pricing["input_rate"] + \
           (row["output_tokens"] / 1000.0) * pricing["output_rate"]


def add_derived_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    df["token_total"] = df["input_tokens"] + df["output_tokens"]

    df["expected_cost"] = df.apply(_expected_cost, axis=1)
    # Ratio-based deviation: >1 means costing more than expected for the
    # given token volume/model (i.e. a cost anomaly signature).
    df["cost_deviation"] = (df["estimated_cost"] - df["expected_cost"]) / df["expected_cost"].replace(0, np.nan)
    df["cost_deviation"] = df["cost_deviation"].fillna(0.0)

    # Latency deviation vs a simple global expectation baseline (recomputed
    # more precisely in baseline.py from percentiles; this is a lightweight
    # version usable purely from this dataframe).
    latency_median = df["latency_ms"].median()
    df["latency_deviation"] = (df["latency_ms"] - latency_median) / latency_median

    grounded_median = df["groundedness_score"].median()
    df["grounding_deviation"] = (grounded_median - df["groundedness_score"]) / grounded_median

    # "Confidently wrong" signal: high confidence while grounding is weak.
    df["confidence_grounding_gap"] = df["confidence_score"] - df["groundedness_score"]

    # A single composite responsibility signal combining PII, bias, safety,
    # policy and high-impact action into one continuous 0-1ish score.
    df["responsibility_signal"] = (
        df["pii_detected"] * 0.4
        + df["policy_violation"] * 0.25
        + df["high_impact_action"] * 0.15
        + df["bias_score"] * 0.10
        + (1 - df["safety_score"]) * 0.10
    ).clip(0, 1)

    return df


def preprocess(path: str) -> pd.DataFrame:
    """Full preprocessing pipeline entry point."""
    df = load_data(path)
    validate_schema(df)
    df = handle_missing_values(df)
    df = validate_ranges(df)
    df = add_derived_features(df)
    df = encode_categoricals(df)
    return df


def get_feature_columns(df: pd.DataFrame) -> list:
    """Predictive feature columns only — excludes IDs, timestamp, and the
    outcome label to avoid leakage."""
    exclude = {"interaction_id", "timestamp", "final_outcome", "model", "user_type", "use_case"}
    return [c for c in df.columns if c not in exclude]


PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    DATA_PATH = os.path.join(PROJECT_ROOT, "data", "sample_interactions.csv")
    processed = preprocess(DATA_PATH)
    print(f"Preprocessed dataset shape: {processed.shape}")
    print(f"Derived features added: token_total, expected_cost, cost_deviation, "
          f"latency_deviation, grounding_deviation, confidence_grounding_gap, "
          f"responsibility_signal")
    print(processed[[
        "token_total", "expected_cost", "cost_deviation",
        "latency_deviation", "grounding_deviation",
        "confidence_grounding_gap", "responsibility_signal"
    ]].describe().T)
