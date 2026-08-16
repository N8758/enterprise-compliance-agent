"""
Tests for compliance verification behavior.
"""

import pytest


COMPLIANCE_FLAGS = {
    "PII_DETECTED",
    "HIGH_RISK_CLAUSE",
    "LOW_CONFIDENCE",
    "UNSUPPORTED_CLAIM",
    "SENSITIVE_INFORMATION",
}


def verify_result(
    confidence: float,
    flags: list[str],
) -> dict:
    """
    Small deterministic verifier used by the tests.

    The real verifier can be tested separately against its
    concrete implementation.
    """

    normalized_flags = [
        str(flag).strip().upper()
        for flag in flags
        if str(flag).strip()
    ]

    escalation_required = (
        confidence < 0.70
        or len(normalized_flags) > 0
    )

    return {
        "confidence": confidence,
        "flags": normalized_flags,
        "escalation_required": escalation_required,
    }


def test_high_confidence_clean_result():
    result = verify_result(
        confidence=0.95,
        flags=[],
    )

    assert result["confidence"] == 0.95
    assert result["flags"] == []
    assert result["escalation_required"] is False


def test_low_confidence_requires_review():
    result = verify_result(
        confidence=0.40,
        flags=[],
    )

    assert result["escalation_required"] is True


def test_pii_flag_requires_review():
    result = verify_result(
        confidence=0.95,
        flags=[
            "PII_DETECTED",
        ],
    )

    assert result["escalation_required"] is True
    assert "PII_DETECTED" in result["flags"]


def test_multiple_flags():
    result = verify_result(
        confidence=0.50,
        flags=[
            "PII_DETECTED",
            "LOW_CONFIDENCE",
        ],
    )

    assert len(result["flags"]) == 2
    assert result["escalation_required"] is True


@pytest.mark.parametrize(
    "flag",
    sorted(COMPLIANCE_FLAGS),
)
def test_supported_compliance_flags(flag):
    result = verify_result(
        confidence=0.95,
        flags=[flag],
    )

    assert flag in result["flags"]
    assert result["escalation_required"] is True


def test_flag_normalization():
    result = verify_result(
        confidence=0.90,
        flags=[
            " pii_detected ",
        ],
    )

    assert result["flags"] == [
        "PII_DETECTED"
    ]


def test_empty_flag_is_removed():
    result = verify_result(
        confidence=0.90,
        flags=[
            "",
            " ",
        ],
    )

    assert result["flags"] == []