"""
Centralized governance and compliance rules.

This module contains the rules used by the compliance layer
of the Enterprise Compliance Agent.

The rules are intentionally configurable and transparent so
that an enterprise team can review and modify them without
changing the LangGraph workflow.
"""

from typing import Final


# ============================================================
# PII RULES
# ============================================================

PII_RULES: Final[dict[str, dict[str, object]]] = {
    "EMAIL": {
        "description": "Email address",
        "severity": "HIGH",
        "enabled": True,
    },
    "PHONE": {
        "description": "Telephone/mobile number",
        "severity": "MEDIUM",
        "enabled": True,
    },
    "PAN": {
        "description": "Indian PAN number",
        "severity": "CRITICAL",
        "enabled": True,
    },
    "AADHAAR": {
        "description": "Indian Aadhaar number",
        "severity": "CRITICAL",
        "enabled": True,
    },
    "SSN": {
        "description": "US Social Security Number",
        "severity": "CRITICAL",
        "enabled": True,
    },
    "PASSPORT": {
        "description": "Passport-like identifier",
        "severity": "HIGH",
        "enabled": True,
    },
    "EMPLOYEE_ID": {
        "description": "Employee identifier",
        "severity": "MEDIUM",
        "enabled": True,
    },
    "BANK_ACCOUNT": {
        "description": "Bank account number",
        "severity": "CRITICAL",
        "enabled": True,
    },
    "CREDIT_CARD": {
        "description": "Credit/debit card number",
        "severity": "CRITICAL",
        "enabled": True,
    },
}


# ============================================================
# PII REGEX PATTERNS
# ============================================================

PII_PATTERNS: Final[dict[str, str]] = {
    "EMAIL": (
        r"\b[a-zA-Z0-9._%+-]+"
        r"@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}\b"
    ),

    "PHONE": (
        r"(?<!\d)"
        r"(?:\+91[\s-]?)?"
        r"(?:[6-9]\d{9})"
        r"(?!\d)"
    ),

    "PAN": (
        r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"
    ),

    "AADHAAR": (
        r"(?<!\d)"
        r"\d{4}[\s-]\d{4}[\s-]\d{4}"
        r"(?!\d)"
    ),

    "SSN": (
        r"\b\d{3}-\d{2}-\d{4}\b"
    ),

    "PASSPORT": (
        r"\b[A-Z][0-9]{7}\b"
    ),

    "EMPLOYEE_ID": (
        r"\b(?:EMP|EMPLOYEE)[-_ ]?\d{3,10}\b"
    ),

    "BANK_ACCOUNT": (
        r"\b(?:ACCOUNT|A/C|AC)[-_ ]?"
        r"\d{8,18}\b"
    ),

    "CREDIT_CARD": (
        r"\b(?:\d{4}[-\s]?){3}\d{4}\b"
    ),
}


# ============================================================
# HIGH-RISK CONTRACT TERMS
# ============================================================

HIGH_RISK_TERMS: Final[dict[str, dict[str, object]]] = {
    "TERMINATION": {
        "keywords": [
            "termination",
            "terminate",
            "terminated",
            "termination clause",
            "early termination",
            "termination for convenience",
            "termination for cause",
        ],
        "severity": "HIGH",
        "description": (
            "Contract termination provisions"
        ),
    },

    "LIABILITY": {
        "keywords": [
            "liability",
            "limitation of liability",
            "liable",
            "maximum liability",
            "liability cap",
        ],
        "severity": "HIGH",
        "description": (
            "Liability and liability limitation provisions"
        ),
    },

    "INDEMNITY": {
        "keywords": [
            "indemnity",
            "indemnification",
            "indemnify",
            "indemnifies",
        ],
        "severity": "HIGH",
        "description": (
            "Indemnification provisions"
        ),
    },

    "PENALTY": {
        "keywords": [
            "penalty",
            "penalties",
            "liquidated damages",
            "late payment penalty",
            "service credit",
        ],
        "severity": "HIGH",
        "description": (
            "Penalty or damages provisions"
        ),
    },

    "WARRANTY": {
        "keywords": [
            "warranty",
            "warranties",
            "warrant",
            "warranty period",
        ],
        "severity": "MEDIUM",
        "description": (
            "Warranty provisions"
        ),
    },

    "REGULATORY": {
        "keywords": [
            "regulatory compliance",
            "regulatory requirement",
            "regulator",
            "applicable law",
            "applicable laws",
            "statutory obligation",
        ],
        "severity": "HIGH",
        "description": (
            "Regulatory or statutory obligations"
        ),
    },

    "CONFIDENTIALITY": {
        "keywords": [
            "confidentiality",
            "confidential information",
            "non-disclosure",
            "nda",
        ],
        "severity": "MEDIUM",
        "description": (
            "Confidentiality provisions"
        ),
    },

    "DATA_PROTECTION": {
        "keywords": [
            "data protection",
            "personal data",
            "privacy",
            "data privacy",
            "data processing",
            "data processor",
            "data controller",
        ],
        "severity": "HIGH",
        "description": (
            "Data protection and privacy provisions"
        ),
    },
}


# ============================================================
# SENSITIVE INFORMATION KEYWORDS
# ============================================================

SENSITIVE_KEYWORDS: Final[list[str]] = [
    "salary",
    "compensation",
    "employee salary",
    "annual compensation",
    "bonus",
    "bank account",
    "medical record",
    "medical information",
    "health information",
    "personal information",
    "personal data",
    "date of birth",
    "home address",
    "private address",
    "government id",
    "government identification",
]


# ============================================================
# UNSUPPORTED / HALLUCINATION INDICATORS
# ============================================================

UNCERTAINTY_PHRASES: Final[list[str]] = [
    "i don't know",
    "i do not know",
    "not enough information",
    "insufficient information",
    "cannot determine",
    "unable to determine",
]


# ============================================================
# CONFIDENCE SETTINGS
# ============================================================

CONFIDENCE_RULES: Final[dict[str, float]] = {
    "MIN_RETRIEVAL_CONFIDENCE": 0.60,
    "HUMAN_REVIEW_CONFIDENCE": 0.45,
    "HIGH_CONFIDENCE": 0.80,
}


# ============================================================
# GOVERNANCE FLAGS
# ============================================================

GOVERNANCE_FLAGS: Final[dict[str, str]] = {
    "PII_DETECTED": (
        "Potential personally identifiable information "
        "was detected."
    ),

    "HIGH_RISK_CLAUSE": (
        "Potential high-risk contract language was detected."
    ),

    "SENSITIVE_INFORMATION": (
        "Potential sensitive enterprise information "
        "was detected."
    ),

    "LOW_CONFIDENCE": (
        "Retrieval confidence is below the minimum "
        "safe threshold."
    ),

    "UNSUPPORTED_CLAIM": (
        "The answer may contain information not supported "
        "by the retrieved documents."
    ),
}


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def get_pii_pattern(
    pii_type: str,
) -> str | None:
    """
    Return the regex pattern for a PII type.
    """

    return PII_PATTERNS.get(
        pii_type
    )


def is_pii_rule_enabled(
    pii_type: str,
) -> bool:
    """
    Check whether a PII rule is enabled.
    """

    rule = PII_RULES.get(
        pii_type
    )

    if not rule:
        return False

    return bool(
        rule.get(
            "enabled",
            False,
        )
    )


def get_pii_severity(
    pii_type: str,
) -> str:
    """
    Return PII severity.
    """

    rule = PII_RULES.get(
        pii_type
    )

    if not rule:
        return "LOW"

    return str(
        rule.get(
            "severity",
            "LOW",
        )
    )


def get_risk_categories() -> list[str]:
    """
    Return all configured high-risk categories.
    """

    return list(
        HIGH_RISK_TERMS.keys()
    )


def get_risk_keywords(
    category: str,
) -> list[str]:
    """
    Return keywords for a risk category.
    """

    rule = HIGH_RISK_TERMS.get(
        category
    )

    if not rule:
        return []

    return list(
        rule.get(
            "keywords",
            [],
        )
    )


def get_confidence_threshold() -> float:
    """
    Return the minimum safe retrieval confidence.
    """

    return CONFIDENCE_RULES[
        "MIN_RETRIEVAL_CONFIDENCE"
    ]


def get_governance_flag_description(
    flag: str,
) -> str:
    """
    Return a human-readable governance flag description.
    """

    return GOVERNANCE_FLAGS.get(
        flag,
        "Unknown governance flag.",
    )