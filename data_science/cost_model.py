"""
data_science/cost_model.py

A simple, transparent (non-black-box) cost model. Cost risk is derived
deterministically from token usage and per-model pricing assumptions,
NOT from a trained regressor — this keeps cost predictions fully
explainable, which matters for an enterprise governance product.

IMPORTANT: cost_deviation_ratio being high does NOT automatically imply a
safety/responsibility risk. Cost and Responsibility remain separate signals
that are only combined later, in the backend's unified risk engine.
"""

from __future__ import annotations

import os
import pandas as pd

from preprocessing import preprocess

# Synthetic, hackathon-illustrative pricing assumptions (USD per 1K tokens).
# model-a = lower cost tier, model-b = medium, model-c = higher cost tier.
MODEL_PRICING = {
    "model-a": {"input_rate": 0.0015, "output_rate": 0.0020},
    "model-b": {"input_rate": 0.0050, "output_rate": 0.0080},
    "model-c": {"input_rate": 0.0150, "output_rate": 0.0250},
}

# Deviation ratio thresholds used to classify cost risk buckets.
COST_RISK_THRESHOLDS = {
    "low": 0.5,     # deviation ratio below this -> low cost risk
    "moderate": 1.5,  # below this -> moderate; above -> high
}


def expected_cost(input_tokens: float, output_tokens: float, model: str) -> float:
    pricing = MODEL_PRICING.get(model, MODEL_PRICING["model-b"])
    return (input_tokens / 1000.0) * pricing["input_rate"] + \
           (output_tokens / 1000.0) * pricing["output_rate"]


def cost_deviation_ratio(actual_cost: float, exp_cost: float) -> float:
    if exp_cost <= 0:
        return 0.0
    return (actual_cost - exp_cost) / exp_cost


def cost_risk_score(deviation_ratio: float) -> float:
    """Maps a deviation ratio to a 0-100 cost risk score using a smooth,
    monotonic, explainable curve (no black-box regression)."""
    if deviation_ratio <= 0:
        return max(0.0, min(10.0, deviation_ratio * 10 + 10))
    # Linear ramp up to 8x deviation = risk 100, capped.
    score = min(100.0, (deviation_ratio / 8.0) * 100.0)
    return round(score, 2)


def cost_risk_bucket(deviation_ratio: float) -> str:
    if deviation_ratio < COST_RISK_THRESHOLDS["low"]:
        return "low"
    elif deviation_ratio < COST_RISK_THRESHOLDS["moderate"]:
        return "moderate"
    return "high"


def evaluate_cost(input_tokens: float, output_tokens: float, model: str, actual_cost: float) -> dict:
    exp_cost = expected_cost(input_tokens, output_tokens, model)
    ratio = cost_deviation_ratio(actual_cost, exp_cost)
    return {
        "expected_cost": round(exp_cost, 6),
        "actual_cost": round(actual_cost, 6),
        "cost_deviation_ratio": round(ratio, 4),
        "cost_risk_score": cost_risk_score(ratio),
        "cost_risk_bucket": cost_risk_bucket(ratio),
    }


def summarize_dataset_cost(df: pd.DataFrame) -> dict:
    evaluated = df.apply(
        lambda r: evaluate_cost(r["input_tokens"], r["output_tokens"], r["model"], r["estimated_cost"]),
        axis=1,
        result_type="expand",
    )
    return {
        "avg_expected_cost": round(float(evaluated["expected_cost"].mean()), 6),
        "avg_actual_cost": round(float(evaluated["actual_cost"].mean()), 6),
        "avg_deviation_ratio": round(float(evaluated["cost_deviation_ratio"].mean()), 4),
        "high_cost_risk_count": int((evaluated["cost_risk_bucket"] == "high").sum()),
        "moderate_cost_risk_count": int((evaluated["cost_risk_bucket"] == "moderate").sum()),
        "low_cost_risk_count": int((evaluated["cost_risk_bucket"] == "low").sum()),
    }


if __name__ == "__main__":
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_PATH = os.path.join(PROJECT_ROOT, "data", "sample_interactions.csv")
    df = preprocess(DATA_PATH)

    summary = summarize_dataset_cost(df)
    print("Cost model evaluation (synthetic pricing assumptions).")
    print(f"Pricing tiers: {MODEL_PRICING}")
    print(f"\n{summary}")

    example = evaluate_cost(input_tokens=9000, output_tokens=4200, model="model-c", actual_cost=0.65)
    print(f"\nExample cost-anomaly evaluation: {example}")
