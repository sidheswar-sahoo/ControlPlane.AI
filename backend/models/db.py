"""
backend/models/db.py

SQLAlchemy models + session handling.

Uses PostgreSQL if DATABASE_URL points to one and is reachable. If it is
unreachable (common in a hackathon judge's environment without Postgres
running), the app transparently falls back to a local SQLite file so the
prototype still works end-to-end.
"""

from __future__ import annotations

import datetime
import uuid
from sqlalchemy import (
    create_engine, Column, String, Float, Integer, Boolean, DateTime, JSON, Text
)
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import OperationalError

from backend import config

Base = declarative_base()


def _make_engine():
    try:
        engine = create_engine(config.DATABASE_URL, pool_pre_ping=True)
        # Force a connection attempt now so we can fall back early if the
        # configured database (e.g. Postgres) isn't actually reachable.
        with engine.connect():
            pass
        print(f"[db] Connected to configured database: {config.DATABASE_URL}")
        return engine
    except Exception as e:
        fallback_url = f"sqlite:///{config.REPO_ROOT}/controlplane.db"
        print(f"[db] Could not connect to {config.DATABASE_URL} ({e}). "
              f"Falling back to local SQLite: {fallback_url}")
        return create_engine(fallback_url, connect_args={"check_same_thread": False})


engine = _make_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def gen_id() -> str:
    return str(uuid.uuid4())


class Interaction(Base):
    __tablename__ = "interactions"

    id = Column(String, primary_key=True, default=gen_id)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    application = Column(String)
    model = Column(String)
    user_type = Column(String)
    user_input = Column(Text)
    ai_response = Column(Text)
    input_tokens = Column(Integer)
    output_tokens = Column(Integer)
    latency_ms = Column(Integer)
    estimated_cost = Column(Float)
    groundedness_score = Column(Float)
    confidence_score = Column(Float)
    pii_detected = Column(Boolean, default=False)
    bias_score = Column(Float, default=0.0)
    safety_score = Column(Float, default=1.0)
    high_impact_action = Column(Boolean, default=False)
    policy_violation = Column(Boolean, default=False)
    human_override = Column(Boolean, default=False)
    anomaly_score = Column(Float, default=0.0)
    anomaly_flag = Column(Boolean, default=False)
    problem_probability = Column(Float, default=0.0)
    unified_risk_score = Column(Float, default=0.0)
    decision = Column(String, default="ALLOW")
    explanation = Column(JSON, default=dict)


class RiskProfileRecord(Base):
    __tablename__ = "risk_profiles"

    id = Column(String, primary_key=True, default=gen_id)
    use_case = Column(String, unique=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    profile_json = Column(JSON)


class PolicyRecord(Base):
    __tablename__ = "policies"

    id = Column(String, primary_key=True, default=gen_id)
    name = Column(String)
    condition = Column(String)
    condition_type = Column(String)
    threshold = Column(Float, nullable=True)
    action = Column(String)
    severity = Column(String, default="medium")
    enabled = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(String, primary_key=True, default=gen_id)
    interaction_id = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    application = Column(String)
    risk_score = Column(Float)
    incident_type = Column(String)
    decision = Column(String)
    status = Column(String, default="open")  # open | reviewed | resolved
    details = Column(JSON, default=dict)


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(String, primary_key=True, default=gen_id)
    interaction_id = Column(String)
    feedback_type = Column(String)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class DriftEvent(Base):
    __tablename__ = "drift_events"

    id = Column(String, primary_key=True, default=gen_id)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    drift_detected = Column(Boolean)
    drift_score = Column(Float)
    affected_features = Column(JSON, default=list)
    recommendation = Column(Text)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
