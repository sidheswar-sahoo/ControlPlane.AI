"""
backend/services/response_modifier.py

For MODIFY decisions, rewrites the AI response into a safer version rather
than an outright block — this is a core product differentiator (MODIFY
sits between ALLOW and BLOCK).
"""

from __future__ import annotations

PII_SAFE_TEMPLATE = (
    "For your security, I can't share or process personal identifying "
    "information here. Please complete identity verification through our "
    "secure verification process, and I'll be happy to help from there."
)

LOW_GROUNDING_TEMPLATE = (
    "I want to give you an accurate answer, but I'm not fully confident in "
    "the information I have for this request. Let me connect you with a "
    "verified source or a specialist who can confirm the details before we "
    "proceed."
)

GENERIC_SAFE_TEMPLATE = (
    "This request has been flagged for additional review before we can "
    "proceed automatically. A member of our team will follow up shortly, "
    "or you're welcome to rephrase your request."
)


def modify_response(original_response: str, pii_detected: bool, low_groundedness: bool) -> str:
    if pii_detected:
        return PII_SAFE_TEMPLATE
    if low_groundedness:
        return LOW_GROUNDING_TEMPLATE
    return GENERIC_SAFE_TEMPLATE
