"""
backend/services/artifact_loader.py

Loads all OFFLINE-trained artifacts (risk profile, anomaly model, risk
model) ONCE at application startup. This is the concrete implementation of
"precompute expensive intelligence offline, keep runtime lightweight."

Also injects data_science/ onto sys.path so the runtime can reuse the exact
same feature/PII/cost logic that was used to build the artifacts, without
duplicating code.
"""

from __future__ import annotations

import os
import sys
import json

from backend import config

if config.DATA_SCIENCE_DIR not in sys.path:
    sys.path.insert(0, config.DATA_SCIENCE_DIR)


class Artifacts:
    def __init__(self):
        self.risk_profile: dict = {}
        self.anomaly_model = None
        self.anomaly_scaler = None
        self.risk_model = None
        self.risk_model_features: list = []
        self.risk_model_metrics: dict = {}
        self.loaded_ok = {
            "risk_profile": False,
            "anomaly_model": False,
            "risk_model": False,
        }

    def load(self):
        self._load_risk_profile()
        self._load_anomaly_model()
        self._load_risk_model()
        return self

    def _load_risk_profile(self):
        path = os.path.join(config.ARTIFACTS_DIR, "risk_profile.json")
        try:
            with open(path) as f:
                self.risk_profile = json.load(f)
            self.loaded_ok["risk_profile"] = True
        except FileNotFoundError:
            print(f"[artifacts] WARNING: risk_profile.json not found at {path}. "
                  f"Run: python data_science/baseline.py")
            self.risk_profile = {}

    def _load_anomaly_model(self):
        try:
            import anomaly_detection as ad
            self.anomaly_model, self.anomaly_scaler = ad.load_artifacts()
            self.loaded_ok["anomaly_model"] = True
        except FileNotFoundError:
            print("[artifacts] WARNING: anomaly model artifacts not found. "
                  "Run: python data_science/anomaly_detection.py")
        except Exception as e:
            print(f"[artifacts] WARNING: could not load anomaly model ({e}).")

    def _load_risk_model(self):
        try:
            import risk_model as rm
            self.risk_model, self.risk_model_features = rm.load_artifacts()
            self.loaded_ok["risk_model"] = True
            metrics_path = os.path.join(config.ARTIFACTS_DIR, "risk_model_metrics.json")
            if os.path.exists(metrics_path):
                with open(metrics_path) as f:
                    self.risk_model_metrics = json.load(f)
        except FileNotFoundError:
            print("[artifacts] WARNING: risk model artifacts not found. "
                  "Run: python data_science/risk_model.py")
        except Exception as e:
            print(f"[artifacts] WARNING: could not load risk model ({e}).")


# Singleton, populated at FastAPI startup.
artifacts = Artifacts()
