#!/bin/sh
set -e

# Ensure offline artifacts exist (dataset + trained models). If they were
# already baked into the image (e.g. copied in from a pre-built artifacts/
# directory) this is skipped; otherwise it generates them once at
# container startup so the container is fully self-contained.

if [ ! -f "/app/data/sample_interactions.csv" ]; then
  echo "[entrypoint] Generating synthetic dataset..."
  python data_science/generate_dataset.py
fi

if [ ! -f "/app/artifacts/risk_profile.json" ]; then
  echo "[entrypoint] Building risk profile (baseline)..."
  cd data_science && python baseline.py && cd ..
fi

if [ ! -f "/app/artifacts/anomaly_model.joblib" ]; then
  echo "[entrypoint] Training anomaly detection model..."
  cd data_science && python anomaly_detection.py && cd ..
fi

if [ ! -f "/app/artifacts/risk_model.joblib" ]; then
  echo "[entrypoint] Training risk model..."
  cd data_science && python risk_model.py && cd ..
fi

echo "[entrypoint] Starting ControlPlane.ai backend..."
exec "$@"
