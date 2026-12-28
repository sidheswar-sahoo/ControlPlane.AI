"""One-off script to render docs/business_proposal.pdf using reportlab."""

from reportlab.lib.pagesizes import letter
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, ListFlowable, ListItem
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT

OUT_PATH = "/home/claude/controlplane-ai/docs/business_proposal.pdf"

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="H1", fontSize=20, leading=24, spaceAfter=14, textColor=colors.HexColor("#0b0f14"), fontName="Helvetica-Bold"))
styles.add(ParagraphStyle(name="H2", fontSize=14, leading=18, spaceBefore=18, spaceAfter=8, textColor=colors.HexColor("#12466b"), fontName="Helvetica-Bold"))
styles.add(ParagraphStyle(name="Body", fontSize=10.2, leading=15, spaceAfter=8, alignment=TA_LEFT))
styles.add(ParagraphStyle(name="Small", fontSize=8.5, leading=12, textColor=colors.HexColor("#555555")))
styles.add(ParagraphStyle(name="Tag", fontSize=9, leading=13, textColor=colors.HexColor("#a15c00"), fontName="Helvetica-Oblique"))

story = []

story.append(Paragraph("ControlPlane.ai", styles["H1"]))
story.append(Paragraph("The Predictive Control Layer for Enterprise AI", styles["Body"]))
story.append(Paragraph("Business Proposal — Hackathon Round 2 Prototype", styles["Small"]))
story.append(Spacer(1, 6))
story.append(Paragraph(
    "IMPORTANT: This document describes a hackathon prototype. All datasets, model metrics, and "
    "financial figures referenced here are SYNTHETIC and illustrative unless explicitly stated "
    "otherwise. This is not a claim of production readiness, validated ROI, or real enterprise "
    "deployment results.",
    styles["Tag"],
))
story.append(Spacer(1, 10))

def h2(text):
    story.append(Paragraph(text, styles["H2"]))

def body(text):
    story.append(Paragraph(text, styles["Body"]))

def bullets(items):
    story.append(ListFlowable(
        [ListItem(Paragraph(i, styles["Body"]), leftIndent=6) for i in items],
        bulletType="bullet", start="•", leftIndent=14,
    ))

# 1. Problem
h2("1. Problem")
body(
    "Enterprises are deploying AI systems into customer-facing and internal workflows faster than "
    "they can govern them. Performance regressions (hallucinations), runaway cost, and responsibility "
    "failures (PII leakage, unauthorized high-impact actions) are typically discovered only after "
    "impact — via customer complaints, cost overruns, or compliance incidents — rather than predicted "
    "and prevented in real time."
)

# 2. Enterprise context
h2("2. Enterprise Context")
body(
    "AI adoption in enterprise customer support, internal knowledge assistance, and financial "
    "decision support is accelerating, but most organizations lack a dedicated control layer that "
    "sits between the AI model and the business outcome. Existing observability tools log what "
    "happened; they rarely predict risk before a response reaches a customer or triggers an action."
)

# 3. Solution
h2("3. Solution")
body(
    "ControlPlane.ai is a context-aware AI control layer that continuously evaluates AI interactions "
    "across three independent dimensions — Performance, Cost, and Responsibility — and combines them "
    "into a single, explainable, unified risk score. A configurable Policy Engine and Decision Engine "
    "then resolve every interaction into one of five actions: ALLOW, MONITOR, MODIFY, BLOCK, or "
    "HUMAN_REVIEW."
)

# 4. Innovation
h2("4. Innovation — Precomputed Risk Intelligence")
body(
    "Instead of running expensive evaluation from scratch on every request, ControlPlane.ai learns "
    "an AI Operating Envelope offline from historical interaction data (baselines, anomaly patterns, "
    "responsibility thresholds), persists it, and performs a lightweight, fast lookup-and-compare at "
    "runtime. This LEARN → PREDICT → CONTROL → OBSERVE → ADAPT lifecycle means governance scales with "
    "request volume without scaling compute cost per request."
)

# 5. Target users
h2("5. Target Users")
bullets([
    "AI Platform / Governance teams responsible for enterprise-wide AI risk oversight.",
    "Customer Support leaders deploying AI agents at scale.",
    "Risk, Compliance, and Trust & Safety teams needing auditable, explainable AI decisions.",
    "Engineering teams needing a drop-in evaluation layer rather than building one from scratch.",
])

# 6. Architecture
h2("6. Architecture")
body(
    "See docs/architecture.png for the full diagram. In summary: historical interactions feed an "
    "offline Data Science Engine (preprocessing, baseline generation, anomaly detection, risk "
    "modeling, cost modeling) that produces a persisted Risk Profile. At runtime, each AI request/"
    "response pair flows through lightweight detection, Expected-vs-Actual deviation calculation, "
    "the Unified Risk Engine, the Policy Engine (which can deterministically override ML), and the "
    "Decision Engine, producing an explainable decision with a suggested safe response where relevant."
)

# 7. Data science approach
h2("7. Data Science Approach")
bullets([
    "10,000-record synthetic historical dataset with realistic, correlated risk conditions "
    "(85% normal, 5% performance/hallucination, 4% cost anomaly, 3% PII, 3% high-impact/policy).",
    "Baseline generation: percentile-based Operating Envelope (p5/p50/p95) per metric, not a single "
    "hardcoded threshold.",
    "Isolation Forest for unsupervised anomaly detection, trained offline.",
    "Supervised risk model (XGBoost, with a RandomForest fallback) predicting problem probability, "
    "evaluated via accuracy/precision/recall/F1/confusion matrix on a held-out synthetic split.",
    "Transparent, deterministic cost model tied to token usage and per-model pricing assumptions.",
    "Population Stability Index (PSI) based drift detection comparing historical vs. recent windows.",
    "Rule-based, human-readable explainability (SHAP-compatible design) for every decision.",
])

# 8. Business value
h2("8. Business Value")
bullets([
    "Reduced incident response time: risk is flagged before a response reaches a customer, not "
    "after a complaint.",
    "Cost governance: cost anomalies are caught via Expected-vs-Actual deviation before they "
    "accumulate into a large bill.",
    "Compliance posture: PII and high-impact actions are governed by deterministic policy, with "
    "an audit trail (interactions, incidents, feedback) for every decision.",
    "Configurability: risk weights and policies are adjustable per use case (customer support, "
    "internal knowledge assistant, financial decision support) without code changes.",
])

story.append(PageBreak())

# 9. Impact
h2("9. Impact (Illustrative, Prototype-Stage)")
body(
    "On the synthetic evaluation dataset used in this prototype, the offline risk model achieves "
    "strong separation between 'safe' and 'problem' interactions, and the rule-based policy layer "
    "correctly routes all six demo scenarios (normal, hallucination, cost anomaly, PII, high-impact "
    "refund, and injected drift) to their expected decisions. These results reflect synthetic data "
    "designed to exercise the system's logic, not measured outcomes from a live enterprise deployment."
)

# 10. Risks
h2("10. Risks")
bullets([
    "Synthetic data may not capture the full distribution of real production AI failure modes.",
    "The prototype's groundedness/confidence signal is a heuristic derived from response text, not "
    "a validated grounding/fact-checking model — a production version would need a real grounding "
    "evaluator.",
    "Policy misconfiguration risk: overly aggressive BLOCK policies could degrade legitimate user "
    "experience if not tuned carefully.",
    "Model/data drift: risk profiles must be recalibrated periodically as real AI behavior evolves.",
])

# 11. Mitigations
h2("11. Mitigations")
bullets([
    "Human-in-the-loop feedback (correct flag / false positive / false negative / human approved / "
    "human rejected) feeds future offline recalibration — never autonomous, unreviewed online learning.",
    "MODIFY exists as a middle ground between ALLOW and BLOCK, reducing false-positive user impact.",
    "Drift detection triggers explicit recalibration recommendations rather than silent model decay.",
    "Policies are versioned, configurable, and auditable via the Policy Engine API.",
])

# 12. Roadmap
h2("12. Roadmap")
bullets([
    "Near-term: integrate a real grounding/fact-checking evaluator to replace the heuristic; add "
    "support for Internal Knowledge Assistant and Financial Decision Support profiles.",
    "Mid-term: multi-tenant risk profiles, real-time streaming evaluation, richer SHAP-based "
    "explainability, automated A/B policy testing.",
    "Long-term: cross-application risk correlation, enterprise SSO/RBAC, compliance report "
    "generation (SOC2 / internal audit-ready), model-agnostic evaluator marketplace.",
])

# 13. Prototype limitations
h2("13. Prototype Limitations")
bullets([
    "Runs against synthetic data only; no real enterprise interaction data was used or is claimed.",
    "Groundedness/confidence detection is a text-heuristic stand-in for a production grounding model.",
    "Bias scoring uses a conservative constant rather than a trained bias classifier in this build.",
    "PII detection falls back to regex patterns when Microsoft Presidio is not installed; regex "
    "detection has a narrower recall/precision profile than a full NLP-based PII engine.",
    "No production SLA is claimed; latency figures shown in the UI are local prototype evaluation "
    "latency only.",
])

# 14. Future expansion
h2("14. Future Expansion")
body(
    "The architecture is intentionally use-case-agnostic: the same Risk Profile / Risk Engine / "
    "Policy Engine / Decision Engine pipeline that governs Customer Support today can be pointed at "
    "an Internal Knowledge Assistant or Financial Decision Support profile simply by learning a new "
    "Risk Profile from that use case's historical data and configuring its risk weights and policies "
    "— no architectural changes required."
)

story.append(Spacer(1, 16))
story.append(Paragraph(
    "\"Don't discover AI risk after impact. Predict it, control it, and adapt in real time.\"",
    styles["Tag"],
))

doc = SimpleDocTemplate(
    OUT_PATH, pagesize=letter,
    leftMargin=0.85 * inch, rightMargin=0.85 * inch,
    topMargin=0.85 * inch, bottomMargin=0.85 * inch,
    title="ControlPlane.ai Business Proposal",
)
doc.build(story)
print(f"Saved {OUT_PATH}")
