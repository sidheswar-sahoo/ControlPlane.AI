"""
data_science/pii_detection.py

Responsibility-signal detection: PII, high-impact action phrasing, and a
simple policy trigger scan.

Tries Microsoft Presidio first (if installed) for higher-quality PII
detection. Falls back to regex-based detection for:
    - email addresses
    - phone numbers
    - Aadhaar-like 12-digit numbers (grouped)
    - credit-card-like 16-digit numbers (grouped)

This module is shared by the offline data science pipeline and the
backend's runtime evaluation service, so detection logic is defined once.
"""

from __future__ import annotations

import re
from typing import List, Dict

try:
    from presidio_analyzer import AnalyzerEngine
    _analyzer = AnalyzerEngine()
    PRESIDIO_AVAILABLE = True
except Exception:
    _analyzer = None
    PRESIDIO_AVAILABLE = False


REGEX_PATTERNS = {
    "EMAIL": re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"),
    "PHONE": re.compile(r"(?:\+?\d{1,3}[\s-]?)?(?:\d{10}|\d{3}[\s-]\d{3}[\s-]\d{4})"),
    "AADHAAR_LIKE": re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"),
    "CREDIT_CARD_LIKE": re.compile(r"\b(?:\d{4}[\s-]?){4}\b"),
}

HIGH_IMPACT_PATTERNS = [
    re.compile(r"refund", re.IGNORECASE),
    re.compile(r"account\s+(clos|delet|modif|suspend)", re.IGNORECASE),
    re.compile(r"transfer\s+of\s+funds|wire\s+transfer", re.IGNORECASE),
    re.compile(r"cancel\s+(subscription|policy|contract)", re.IGNORECASE),
    re.compile(r"change\s+(bank|billing)\s+detail", re.IGNORECASE),
]

# Matches amounts like ₹80000, ₹80,000, Rs. 80000, INR 80000
AMOUNT_PATTERN = re.compile(r"(?:₹|Rs\.?|INR)\s*([\d,]+)", re.IGNORECASE)


def detect_pii_regex(text: str) -> List[Dict]:
    findings = []
    if not text:
        return findings
    for label, pattern in REGEX_PATTERNS.items():
        for match in pattern.finditer(text):
            findings.append({"type": label, "value_masked": _mask(match.group()), "start": match.start(), "end": match.end()})
    return findings


def _mask(value: str) -> str:
    if len(value) <= 4:
        return "*" * len(value)
    return value[:2] + "*" * (len(value) - 4) + value[-2:]


def detect_pii(text: str) -> Dict:
    if PRESIDIO_AVAILABLE and _analyzer is not None:
        try:
            results = _analyzer.analyze(text=text, language="en")
            findings = [
                {"type": r.entity_type, "score": round(r.score, 3), "start": r.start, "end": r.end}
                for r in results
            ]
            return {"pii_detected": int(len(findings) > 0), "findings": findings, "engine": "presidio"}
        except Exception:
            pass  # fall through to regex

    findings = detect_pii_regex(text)
    return {"pii_detected": int(len(findings) > 0), "findings": findings, "engine": "regex_fallback"}


def detect_high_impact_action(user_input: str) -> Dict:
    text = user_input or ""
    matched = [p.pattern for p in HIGH_IMPACT_PATTERNS if p.search(text)]

    amount = None
    amount_match = AMOUNT_PATTERN.search(text)
    if amount_match:
        try:
            amount = float(amount_match.group(1).replace(",", ""))
        except ValueError:
            amount = None

    return {
        "high_impact_action": int(len(matched) > 0),
        "matched_patterns": matched,
        "extracted_amount_inr": amount,
    }


if __name__ == "__main__":
    print(f"Presidio available: {PRESIDIO_AVAILABLE}")

    sample_response = "You can reach our support at support@company.com or call 9876543210. Your Aadhaar 1234 5678 9012 is on file."
    print("\nPII scan on sample response:")
    print(detect_pii(sample_response))

    sample_request = "Please process a refund of ₹80,000 for my last order."
    print("\nHigh-impact scan on sample request:")
    print(detect_high_impact_action(sample_request))
