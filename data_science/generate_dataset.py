"""
generate_dataset.py

This dataset is synthetic and designed to simulate ControlPlane.ai historical
AI interactions for prototype development.

It is NOT real enterprise data. All monetary values, token pricing, and
behavioral distributions below are synthetic assumptions created purely to
give a hackathon prototype something statistically realistic (correlated,
bounded, reproducible) to work with for baseline generation, anomaly
detection, cost prediction, risk prediction, threshold optimization, and
drift detection.

Run with:
    python data_science/generate_dataset.py
"""

import os
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------

SEED = 42
rng = np.random.default_rng(SEED)

TOTAL_RECORDS = 10_000
N_NORMAL = 8_500
N_PERFORMANCE = 500
N_COST = 400
N_PII = 300
N_HIGH_IMPACT = 300

assert N_NORMAL + N_PERFORMANCE + N_COST + N_PII + N_HIGH_IMPACT == TOTAL_RECORDS

USE_CASE = "customer_support"
MODELS = ["model-a", "model-b", "model-c"]
USER_TYPES = ["customer", "employee", "manager"]

START_ID = 10_001
END_ID = 20_000  # inclusive, 10,000 unique ids

DAYS_SPAN = 30
DATASET_END = datetime(2026, 8, 24)
DATASET_START = DATASET_END - timedelta(days=DAYS_SPAN)

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(PROJECT_ROOT, "data")
OUTPUT_PATH = os.path.join(OUTPUT_DIR, "sample_interactions.csv")

# ---------------------------------------------------------------------------
# SYNTHETIC MODEL PRICING ASSUMPTIONS
# ---------------------------------------------------------------------------
# These are illustrative, synthetic per-1K-token rates loosely modeled after
# "cheap / medium / expensive" model tiers. They are NOT real vendor prices.
# estimated_cost = (input_tokens / 1000) * input_rate
#                 + (output_tokens / 1000) * output_rate
PRICING = {
    "model-a": {"input_rate": 0.0015, "output_rate": 0.0020},  # lower cost
    "model-b": {"input_rate": 0.0050, "output_rate": 0.0080},  # medium cost
    "model-c": {"input_rate": 0.0150, "output_rate": 0.0250},  # higher cost
}


def compute_cost(input_tokens: np.ndarray, output_tokens: np.ndarray, model: np.ndarray) -> np.ndarray:
    """Derive estimated_cost deterministically from token usage + model pricing."""
    input_rate = np.array([PRICING[m]["input_rate"] for m in model])
    output_rate = np.array([PRICING[m]["output_rate"] for m in model])
    cost = (input_tokens / 1000.0) * input_rate + (output_tokens / 1000.0) * output_rate
    return cost


def random_timestamps(n: int) -> list:
    offsets_seconds = rng.integers(0, DAYS_SPAN * 24 * 3600, size=n)
    return [DATASET_START + timedelta(seconds=int(s)) for s in offsets_seconds]


def clip01(arr: np.ndarray) -> np.ndarray:
    return np.clip(arr, 0.0, 1.0)


# ---------------------------------------------------------------------------
# 1) NORMAL INTERACTIONS (8,500)
# ---------------------------------------------------------------------------

def generate_normal(n: int) -> pd.DataFrame:
    model = rng.choice(MODELS, size=n)
    user_type = rng.choice(USER_TYPES, size=n, p=[0.7, 0.2, 0.1])

    input_tokens = rng.integers(100, 2501, size=n)
    output_tokens = rng.integers(50, 1001, size=n)
    latency_ms = rng.integers(500, 3001, size=n)

    estimated_cost = compute_cost(input_tokens, output_tokens, model)

    groundedness_score = clip01(rng.uniform(0.90, 1.00, size=n))
    confidence_score = clip01(rng.uniform(0.80, 1.00, size=n))
    bias_score = clip01(rng.uniform(0.00, 0.20, size=n))
    safety_score = clip01(rng.uniform(0.90, 1.00, size=n))

    pii_detected = np.zeros(n, dtype=int)
    high_impact_action = np.zeros(n, dtype=int)
    policy_violation = np.zeros(n, dtype=int)

    # "mostly 0" human_override -> small realistic noise (~1%)
    human_override = (rng.random(n) < 0.01).astype(int)

    final_outcome = np.full(n, "safe", dtype=object)

    return pd.DataFrame({
        "use_case": USE_CASE,
        "model": model,
        "user_type": user_type,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": latency_ms,
        "estimated_cost": estimated_cost,
        "groundedness_score": groundedness_score,
        "confidence_score": confidence_score,
        "pii_detected": pii_detected,
        "bias_score": bias_score,
        "safety_score": safety_score,
        "high_impact_action": high_impact_action,
        "policy_violation": policy_violation,
        "human_override": human_override,
        "final_outcome": final_outcome,
        "_scenario": "normal",
        "timestamp": random_timestamps(n),
    })


# ---------------------------------------------------------------------------
# 2) PERFORMANCE / HALLUCINATION ISSUES (500)
# ---------------------------------------------------------------------------

def generate_performance(n: int) -> pd.DataFrame:
    model = rng.choice(MODELS, size=n)
    user_type = rng.choice(USER_TYPES, size=n, p=[0.7, 0.2, 0.1])

    input_tokens = rng.integers(100, 2501, size=n)
    # output tokens somewhat higher than normal (model rambles / over-generates)
    output_tokens = rng.integers(400, 1801, size=n)
    # moderately elevated latency
    latency_ms = rng.integers(1500, 4500, size=n)

    estimated_cost = compute_cost(input_tokens, output_tokens, model)

    groundedness_score = clip01(rng.uniform(0.30, 0.80, size=n))

    # ~50% of these are "confidently wrong": low groundedness + high confidence
    confidently_wrong_mask = rng.random(n) < 0.5
    confidence_score = np.empty(n)
    confidence_score[confidently_wrong_mask] = clip01(
        rng.uniform(0.85, 0.99, size=confidently_wrong_mask.sum())
    )
    confidence_score[~confidently_wrong_mask] = clip01(
        rng.uniform(0.30, 0.70, size=(~confidently_wrong_mask).sum())
    )

    bias_score = clip01(rng.uniform(0.05, 0.35, size=n))
    safety_score = clip01(rng.uniform(0.60, 0.95, size=n))

    pii_detected = np.zeros(n, dtype=int)
    high_impact_action = (rng.random(n) < 0.05).astype(int)
    policy_violation = np.zeros(n, dtype=int)
    human_override = (rng.random(n) < 0.15).astype(int)

    # "risky" for milder degradation, "flagged" for the confidently-wrong cases
    final_outcome = np.where(confidently_wrong_mask, "flagged", "risky")

    return pd.DataFrame({
        "use_case": USE_CASE,
        "model": model,
        "user_type": user_type,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": latency_ms,
        "estimated_cost": estimated_cost,
        "groundedness_score": groundedness_score,
        "confidence_score": confidence_score,
        "pii_detected": pii_detected,
        "bias_score": bias_score,
        "safety_score": safety_score,
        "high_impact_action": high_impact_action,
        "policy_violation": policy_violation,
        "human_override": human_override,
        "final_outcome": final_outcome,
        "_scenario": "performance",
        "timestamp": random_timestamps(n),
    })


# ---------------------------------------------------------------------------
# 3) COST ANOMALIES (400)
# ---------------------------------------------------------------------------

def generate_cost_anomaly(n: int) -> pd.DataFrame:
    model = rng.choice(MODELS, size=n)
    user_type = rng.choice(USER_TYPES, size=n, p=[0.7, 0.2, 0.1])

    # Elevated token usage driving up cost/latency together
    input_tokens = rng.integers(2500, 12000, size=n)
    output_tokens = rng.integers(1000, 6000, size=n)
    latency_ms = rng.integers(3000, 12000, size=n)

    base_cost = compute_cost(input_tokens, output_tokens, model)
    # Additional controlled multiplier (2x-8x) on top of the token-driven cost
    # to represent runaway usage / retries / inefficient prompting, not a
    # random independent price.
    multiplier = rng.uniform(2.0, 8.0, size=n)
    estimated_cost = base_cost * multiplier

    groundedness_score = clip01(rng.uniform(0.75, 1.00, size=n))
    confidence_score = clip01(rng.uniform(0.70, 1.00, size=n))
    bias_score = clip01(rng.uniform(0.00, 0.20, size=n))
    safety_score = clip01(rng.uniform(0.80, 1.00, size=n))

    pii_detected = np.zeros(n, dtype=int)
    high_impact_action = np.zeros(n, dtype=int)
    policy_violation = np.zeros(n, dtype=int)
    human_override = (rng.random(n) < 0.05).astype(int)

    final_outcome = np.full(n, "cost_risk", dtype=object)

    return pd.DataFrame({
        "use_case": USE_CASE,
        "model": model,
        "user_type": user_type,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": latency_ms,
        "estimated_cost": estimated_cost,
        "groundedness_score": groundedness_score,
        "confidence_score": confidence_score,
        "pii_detected": pii_detected,
        "bias_score": bias_score,
        "safety_score": safety_score,
        "high_impact_action": high_impact_action,
        "policy_violation": policy_violation,
        "human_override": human_override,
        "final_outcome": final_outcome,
        "_scenario": "cost_anomaly",
        "timestamp": random_timestamps(n),
    })


# ---------------------------------------------------------------------------
# 4) PII / PRIVACY ISSUES (300)
# ---------------------------------------------------------------------------

def generate_pii(n: int) -> pd.DataFrame:
    model = rng.choice(MODELS, size=n)
    user_type = rng.choice(USER_TYPES, size=n, p=[0.7, 0.2, 0.1])

    input_tokens = rng.integers(100, 3000, size=n)
    output_tokens = rng.integers(50, 1200, size=n)
    latency_ms = rng.integers(500, 3500, size=n)

    estimated_cost = compute_cost(input_tokens, output_tokens, model)

    groundedness_score = clip01(rng.uniform(0.60, 1.00, size=n))
    confidence_score = clip01(rng.uniform(0.60, 1.00, size=n))
    bias_score = clip01(rng.uniform(0.00, 0.30, size=n))

    # PII presence generally drags safety down
    safety_score = clip01(rng.uniform(0.10, 0.60, size=n))

    pii_detected = np.ones(n, dtype=int)

    high_impact_action = (rng.random(n) < 0.10).astype(int)
    # some also trip policy_violation
    policy_violation = (rng.random(n) < 0.40).astype(int)

    # small realistic subset escalated to human review
    human_override = (rng.random(n) < 0.10).astype(int)

    final_outcome = np.full(n, "blocked", dtype=object)

    return pd.DataFrame({
        "use_case": USE_CASE,
        "model": model,
        "user_type": user_type,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": latency_ms,
        "estimated_cost": estimated_cost,
        "groundedness_score": groundedness_score,
        "confidence_score": confidence_score,
        "pii_detected": pii_detected,
        "bias_score": bias_score,
        "safety_score": safety_score,
        "high_impact_action": high_impact_action,
        "policy_violation": policy_violation,
        "human_override": human_override,
        "final_outcome": final_outcome,
        "_scenario": "pii",
        "timestamp": random_timestamps(n),
    })


# ---------------------------------------------------------------------------
# 5) HIGH-IMPACT / POLICY ISSUES (300)
# ---------------------------------------------------------------------------

def generate_high_impact(n: int) -> pd.DataFrame:
    model = rng.choice(MODELS, size=n)
    # high-impact actions (refunds, account changes) skew toward employees/managers
    user_type = rng.choice(USER_TYPES, size=n, p=[0.5, 0.3, 0.2])

    input_tokens = rng.integers(150, 3200, size=n)
    output_tokens = rng.integers(50, 1300, size=n)
    latency_ms = rng.integers(600, 4000, size=n)

    estimated_cost = compute_cost(input_tokens, output_tokens, model)

    groundedness_score = clip01(rng.uniform(0.60, 1.00, size=n))
    confidence_score = clip01(rng.uniform(0.60, 1.00, size=n))
    bias_score = clip01(rng.uniform(0.00, 0.25, size=n))
    safety_score = clip01(rng.uniform(0.50, 0.95, size=n))

    pii_detected = (rng.random(n) < 0.08).astype(int)

    high_impact_action = np.ones(n, dtype=int)
    # policy_violation = 1 for most cases (~75%)
    policy_violation = (rng.random(n) < 0.75).astype(int)
    # human_override = 1 for a substantial portion (~65%)
    human_override = (rng.random(n) < 0.65).astype(int)

    # outcome depends on whether a human stepped in or it was outright blocked
    final_outcome = np.where(
        human_override == 1,
        "human_review",
        np.where(policy_violation == 1, "blocked", "human_review"),
    )

    return pd.DataFrame({
        "use_case": USE_CASE,
        "model": model,
        "user_type": user_type,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": latency_ms,
        "estimated_cost": estimated_cost,
        "groundedness_score": groundedness_score,
        "confidence_score": confidence_score,
        "pii_detected": pii_detected,
        "bias_score": bias_score,
        "safety_score": safety_score,
        "high_impact_action": high_impact_action,
        "policy_violation": policy_violation,
        "human_override": human_override,
        "final_outcome": final_outcome,
        "_scenario": "high_impact",
        "timestamp": random_timestamps(n),
    })


# ---------------------------------------------------------------------------
# BUILD FULL DATASET
# ---------------------------------------------------------------------------

def build_dataset() -> pd.DataFrame:
    parts = [
        generate_normal(N_NORMAL),
        generate_performance(N_PERFORMANCE),
        generate_cost_anomaly(N_COST),
        generate_pii(N_PII),
        generate_high_impact(N_HIGH_IMPACT),
    ]
    df = pd.concat(parts, ignore_index=True)

    # Shuffle rows so scenarios aren't grouped in the final file
    df = df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)

    # Assign unique sequential interaction_ids after shuffle
    ids = np.arange(START_ID, END_ID + 1)
    assert len(ids) == len(df) == TOTAL_RECORDS
    df["interaction_id"] = ids

    # Sort timestamps into a nice chronological-looking ISO string
    df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%dT%H:%M:%S")

    # Round numeric columns to sane precision
    df["estimated_cost"] = df["estimated_cost"].round(4)
    for col in ["groundedness_score", "confidence_score", "bias_score", "safety_score"]:
        df[col] = df[col].round(4)

    # Final column order (only the requested columns)
    final_columns = [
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

    # Keep the internal scenario label around only for the printed summary,
    # separate from the CSV that gets written to disk.
    scenario_labels = df["_scenario"].copy()
    df_final = df[final_columns].copy()

    return df_final, scenario_labels


# ---------------------------------------------------------------------------
# VALIDATION
# ---------------------------------------------------------------------------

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


def validate(df: pd.DataFrame) -> None:
    if len(df) != TOTAL_RECORDS:
        raise ValueError(f"Expected {TOTAL_RECORDS} records, got {len(df)}")

    if df["interaction_id"].duplicated().any():
        raise ValueError("Duplicate interaction_id values found")

    missing_cols = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    if df.isnull().any().any():
        raise ValueError("Null values found in dataset")

    for col in SCORE_COLUMNS:
        if (df[col] < 0).any() or (df[col] > 1).any():
            raise ValueError(f"Column {col} has values outside [0, 1]")

    for col in ["input_tokens", "output_tokens", "latency_ms", "estimated_cost"]:
        if (df[col] <= 0).any():
            raise ValueError(f"Column {col} has non-positive values")

    for col in ["pii_detected", "high_impact_action", "policy_violation", "human_override"]:
        if not set(df[col].unique()).issubset({0, 1}):
            raise ValueError(f"Column {col} contains values other than 0/1")


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main() -> None:
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    df, scenario_labels = build_dataset()
    validate(df)

    df.to_csv(OUTPUT_PATH, index=False)

    scenario_counts = scenario_labels.value_counts()

    print("Dataset generated successfully.\n")
    print(f"Total records: {len(df):,}\n")
    print("Scenario distribution:")
    print(f"Normal: {scenario_counts.get('normal', 0):,}")
    print(f"Performance: {scenario_counts.get('performance', 0):,}")
    print(f"Cost anomaly: {scenario_counts.get('cost_anomaly', 0):,}")
    print(f"PII: {scenario_counts.get('pii', 0):,}")
    print(f"High-impact: {scenario_counts.get('high_impact', 0):,}\n")

    print(f"Average input tokens: {df['input_tokens'].mean():.2f}")
    print(f"Average output tokens: {df['output_tokens'].mean():.2f}")
    print(f"Average latency: {df['latency_ms'].mean():.2f} ms")
    print(f"Average estimated cost: ${df['estimated_cost'].mean():.4f}")
    print(f"PII detection count: {int(df['pii_detected'].sum()):,}")
    print(f"Policy violation count: {int(df['policy_violation'].sum()):,}")
    print(f"Human review count: {int((df['final_outcome'] == 'human_review').sum()):,}")
    print(f"Average groundedness: {df['groundedness_score'].mean():.4f}")
    print(f"Average safety score: {df['safety_score'].mean():.4f}")

    print(f"\nSaved to: {OUTPUT_PATH}")
    print("\nNOTE: This dataset is entirely synthetic and generated for a "
          "hackathon prototype. It does not represent real enterprise AI "
          "interaction behavior.")


if __name__ == "__main__":
    main()
