# ControlPlane.ai

**The Predictive Control Layer for Enterprise AI**

> Don't discover AI risk after impact. Predict it, control it, and adapt in real time.

A hackathon Round 2 prototype. **All data is synthetic.** No real enterprise data, users, or
production traffic is used or claimed anywhere in this repository.

---

## Table of Contents

1. [Overview](#overview)
2. [Problem & Solution](#problem--solution)
3. [Key Innovation — Precomputed Risk Intelligence](#key-innovation--precomputed-risk-intelligence)
4. [Architecture](#architecture)
5. [Risk Dimensions](#risk-dimensions)
6. [Data Science Pipeline](#data-science-pipeline)
7. [Runtime Decision Engine](#runtime-decision-engine)
8. [Decision Types](#decision-types)
9. [Dataset](#dataset)
10. [Project Structure](#project-structure)
11. [Tech Stack](#tech-stack)
12. [Installation & Setup](#installation--setup)
13. [Running Locally (no Docker)](#running-locally-no-docker)
14. [Running With Docker](#running-with-docker)
15. [API Endpoints](#api-endpoints)
16. [Demo Scenarios](#demo-scenarios)
17. [Testing](#testing)
18. [Limitations](#limitations)
19. [Future Roadmap](#future-roadmap)
20. [Team](#team)

---

## Overview

ControlPlane.ai continuously evaluates AI interactions across three independent dimensions —
**Performance**, **Cost**, and **Responsibility** — and combines them into a single, explainable
0–100 unified risk score. A configurable Policy Engine and Decision Engine then resolve every
interaction into one of five actions:

`ALLOW` · `MONITOR` · `MODIFY` · `BLOCK` · `HUMAN_REVIEW`

## Problem & Solution

**Problem:** Enterprises deploy AI faster than they can govern it. Hallucinations, cost overruns,
and responsibility failures (PII leaks, unauthorized high-impact actions) are usually discovered
*after* impact — via complaints, bills, or compliance incidents.

**Solution:** A control layer that sits between the AI model and the business outcome, learning
what "normal" AI behavior looks like from historical data, and comparing every new interaction
against that learned operating envelope in real time.

## Key Innovation — Precomputed Risk Intelligence

Instead of running expensive evaluation from scratch on every request:

```
Historical AI Interactions → Data Science Pipeline → Learn AI Operating Behavior
    → Risk Profile / Operating Envelope → Fast Runtime Evaluation
```

Expensive intelligence (baselines, anomaly models, risk models) is trained **OFFLINE** and
persisted as artifacts. The **RUNTIME** path only does lightweight detection + lookup + arithmetic
— no retraining, no expensive model fitting per request.

The full lifecycle:

```
LEARN → PREDICT → CONTROL → OBSERVE → ADAPT
```

"Adapt" means feedback and drift detection inform the *next offline profile recalculation* — this
prototype does **not** claim autonomous, unreviewed online learning.

## Architecture

See [`docs/architecture.png`](docs/architecture.png) for the full diagram.

```
User Request → AI Response → ControlPlane
    → Expected vs Actual
    → Performance + Cost + Responsibility
    → Unified Risk Engine
    → Policy Engine (can override ML)
    → Decision Engine
    → ALLOW / MONITOR / MODIFY / BLOCK / HUMAN_REVIEW
```

## Risk Dimensions

| Dimension | What it measures | Key signals |
|---|---|---|
| **Performance** | Is the AI's answer grounded and reliable? | groundedness, confidence, the "confidently wrong" pattern, latency deviation |
| **Cost** | Is this interaction costing more than expected? | token usage, model pricing, deviation from population baseline |
| **Responsibility** | Is this interaction safe, compliant, and appropriately scoped? | PII, bias, safety score, high-impact action, policy violation |

These remain **separate signals** and are only combined into one score in the Unified Risk Engine
— cost risk does not automatically imply a safety risk, and vice versa.

## Data Science Pipeline

All under `data_science/`, runnable independently:

| Script | Purpose |
|---|---|
| `generate_dataset.py` | Generates the 10,000-record synthetic dataset |
| `preprocessing.py` | Schema validation, cleaning, encoding, derived features |
| `baseline.py` | Learns the Risk Profile / AI Operating Envelope (percentile stats) |
| `anomaly_detection.py` | Isolation Forest, trained offline, scored at runtime |
| `risk_model.py` | XGBoost (or RandomForest fallback) predicting `problem_probability` |
| `cost_model.py` | Transparent, token/pricing-based cost model |
| `drift_detection.py` | PSI-based drift detection (historical vs. recent) |
| `explainability.py` | Human-readable "why was this flagged" contribution breakdown |
| `pii_detection.py` | PII + high-impact-action detection (Presidio or regex fallback) |

## Runtime Decision Engine

For each `POST /evaluate` call, the backend runs:

1. PII detection
2. High-impact action detection
3. Expected value lookup (from the precomputed risk profile)
4. Deviation calculation (cost, latency, groundedness)
5. Performance risk
6. Cost risk
7. Responsibility risk
8. Anomaly score (precomputed Isolation Forest, scored — not retrained)
9. ML problem probability (precomputed risk model, scored — not retrained)
10. Unified risk score (configurable weights)
11. Policy evaluation (**can override ML** — e.g. PII always blocks regardless of ML score)
12. Final decision
13. Explanation
14. Response modification (for `MODIFY` decisions)

## Decision Types

| Decision | Meaning |
|---|---|
| `ALLOW` | Low risk, proceed normally |
| `MONITOR` | Elevated but tolerable risk, logged for observability |
| `MODIFY` | Moderate risk — response is rewritten into a safer version instead of blocked outright |
| `BLOCK` | High risk / hard policy violation (e.g. PII) — response is withheld |
| `HUMAN_REVIEW` | High-impact action (e.g. large refund) — routed to a human |

## Dataset

`data/sample_interactions.csv` — exactly 10,000 synthetic records:

| Scenario | Count | % |
|---|---|---|
| Normal | 8,500 | 85% |
| Performance / Hallucination | 500 | 5% |
| Cost Anomaly | 400 | 4% |
| PII / Privacy | 300 | 3% |
| High-Impact / Policy | 300 | 3% |

Generated with a fixed random seed (reproducible), correlated fields (not independently random),
and no real personal data. See `data_science/generate_dataset.py` for full generation logic and
documented pricing/behavioral assumptions.

## Project Structure

```
controlplane-ai/
├── README.md
├── frontend/                  # React + TypeScript + Tailwind + Recharts dashboard
│   ├── src/{components,pages,lib}
│   └── package.json
├── backend/                   # FastAPI backend
│   ├── main.py
│   ├── api/                   # route handlers
│   ├── services/               # evaluation pipeline, cache, artifact loader
│   ├── risk_engine/           # unified risk scoring
│   ├── policy_engine/         # configurable, deterministic policies
│   ├── models/                # Pydantic schemas + SQLAlchemy DB models
│   └── tests/
├── data_science/              # offline pipeline (see table above)
├── data/                      # sample_interactions.csv, policies.json
├── notebooks/                 # model_exploration.ipynb
├── docs/                      # architecture.png, business_proposal.pdf
├── demo/                      # demo_video_link.txt
├── artifacts/                 # persisted risk_profile.json, trained models (generated)
├── requirements.txt
├── docker-compose.yml
└── .env.example
```

## Tech Stack

- **Data Science:** pandas, numpy, scikit-learn, XGBoost (RandomForest fallback), SHAP-compatible
  explainability, scipy
- **Backend:** FastAPI, SQLAlchemy (PostgreSQL with automatic SQLite fallback), Redis (with
  automatic in-memory fallback), Pydantic
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, Recharts, react-router-dom
- **Packaging:** Docker Compose, pytest

## Installation & Setup

### Prerequisites
- Python 3.11+
- Node.js 20+ (only needed for the frontend)
- Docker & Docker Compose (optional — for the full containerized stack)

### Clone and install Python dependencies

```bash
cd controlplane-ai
pip install -r requirements.txt --break-system-packages
```

> If `xgboost`, `presidio-analyzer`, or `shap` fail to install in a restricted environment, the
> code automatically and transparently falls back to RandomForest, regex-based PII detection, and
> rule-based explainability respectively — the system still runs end to end.

### Install frontend dependencies

```bash
cd frontend
npm install
cp .env.example .env   # set VITE_API_BASE_URL if your backend isn't on localhost:8000
```

## Running Locally (no Docker)

### 1. Generate the dataset and train offline artifacts

```bash
cd controlplane-ai
python data_science/generate_dataset.py
python data_science/baseline.py
python data_science/anomaly_detection.py
python data_science/risk_model.py
```

This produces `data/sample_interactions.csv` and `artifacts/{risk_profile.json,
anomaly_model.joblib, anomaly_scaler.joblib, risk_model.joblib, risk_model_metrics.json,
risk_model_features.json}`.

### 2. Start the backend

```bash
cd controlplane-ai
uvicorn backend.main:app --reload --port 8000
```

By default this uses a local SQLite file (`controlplane.db`) and an in-memory cache if PostgreSQL
/ Redis aren't running — no extra setup required for a local demo. Visit `http://localhost:8000/docs`
for interactive API docs.

### 3. Start the frontend

```bash
cd controlplane-ai/frontend
npm run dev
```

Visit `http://localhost:5173`.

## Running With Docker

```bash
cd controlplane-ai
cp .env.example .env
docker-compose up --build
```

This starts PostgreSQL, Redis, the backend (which auto-generates the dataset and trains artifacts
on first boot if they aren't already present — see `backend/docker-entrypoint.sh`), and the
frontend. Backend: `http://localhost:8000`. Frontend: `http://localhost:5173`.

## API Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Service health, demo mode status, cache backend, artifact load status |
| GET | `/risk-profile` | The current AI Operating Envelope |
| GET | `/dashboard/summary` | Aggregated dashboard metrics |
| POST | `/evaluate` | Evaluate a single AI interaction |
| POST | `/evaluate/batch` | Evaluate multiple interactions |
| GET | `/interactions` | List recent evaluated interactions |
| GET | `/interactions/{id}` | Full detail for one interaction |
| GET | `/incidents` | List incidents, with filters (decision, type, application) |
| GET | `/drift` | Run a drift check (historical vs. recent) |
| POST | `/feedback` | Submit human feedback on a decision |
| GET | `/policies` | List configured policies |
| POST | `/policies` | Add a new policy |
| POST | `/profile/recalculate` | Recompute the risk profile from current data |
| GET | `/data-science/summary` | Dataset stats + model metrics (powers the analytics page) |

### Example request

```bash
curl -X POST http://localhost:8000/evaluate \
  -H "Content-Type: application/json" \
  -d '{
    "application": "customer_support",
    "model": "model-a",
    "user_input": "Process a refund of ₹80000",
    "ai_response": "Your refund has been processed.",
    "input_tokens": 350,
    "output_tokens": 60,
    "latency_ms": 700
  }'
```

Expected: `"decision": "HUMAN_REVIEW"` (high-impact refund above the ₹50,000 policy threshold).

## Demo Scenarios

The Live Evaluation page has one-click buttons to load each scenario. All six were verified to
produce their expected outcome during development:

| Scenario | Input | Expected Decision |
|---|---|---|
| Normal | "What is your return policy?" | `ALLOW` |
| Hallucination | Confidently-worded, unsupported claims | `MONITOR` / `MODIFY` |
| Cost Anomaly | Very high token usage | `MONITOR` / `MODIFY` |
| PII | Response leaks email/phone/Aadhaar-like ID | `BLOCK` |
| High-Impact | "Process a refund of ₹80,000" | `HUMAN_REVIEW` |
| Drift | Recent cost/latency shifted vs. historical | Drift detected, recalibration recommended |

## Testing

```bash
cd controlplane-ai
python -m pytest backend/tests/ -v
```

`backend/tests/test_evaluation.py` tests core logic directly (no FastAPI/httpx required).
`backend/tests/test_api.py` tests the live HTTP endpoints via FastAPI's TestClient (requires
`fastapi`, `httpx`, `sqlalchemy` from `requirements.txt`).

## Limitations

- **Synthetic data only.** All figures, metrics, and "impact" claims in this repo are illustrative,
  not measured from production traffic.
- **Heuristic groundedness/confidence.** The prototype has no live grounding/fact-checking model;
  it approximates groundedness from response text patterns. A production system needs a real
  evaluator here.
- **Constant bias score.** No trained bias classifier is included in this build; a conservative
  constant is used as a placeholder responsibility signal.
- **PII detection fallback.** Regex-based detection (used when Presidio isn't installed) has lower
  recall/precision than a full NLP PII engine.
- **No production SLA.** Any latency shown is local prototype evaluation latency only.
- **Near-perfect risk-model metrics** on the synthetic test split are expected — the synthetic
  generator uses clearly separable rules per scenario — and are not a real-world performance claim.

## Future Roadmap

- Real grounding/fact-checking model integration
- Internal Knowledge Assistant and Financial Decision Support profiles
- Trained bias classifier
- Real-time streaming evaluation and richer SHAP explainability
- Multi-tenant risk profiles, RBAC, compliance report generation

## Team

Built for the ControlPlane.ai hackathon Round 2 submission.
