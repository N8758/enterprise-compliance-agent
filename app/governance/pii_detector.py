"""
PII detection engine.

This module scans generated answers and retrieved document
content for common personally identifiable information.

It is intentionally rule-based and deterministic so that the
compliance layer can be audited and explained.

Supported examples:
- Email
- Indian phone numbers
- PAN
- Aadhaar
- US SSN
- Passport-like identifiers
- Employee IDs
- Bank account references
- Credit/debit card numbers
"""

import re
from typing import Any

from app.governance.rules import (
    PII_PATTERNS,
    PII_RULES,
    is_pii_rule_enabled,
)


# ============================================================
# PII DETECTOR
# ============================================================

class PIIDetector:
    """
    Deterministic PII detector based on configurable regex rules.
    """

    def __init__(
        self,
        patterns: dict[str, str] | None = None,
    ) -> None:

        self.patterns = (
            patterns
            or PII_PATTERNS
        )

    # ========================================================
    # MAIN DETECTION
    # ========================================================

    def detect(
        self,
        text: str,
    ) -> dict[str, Any]:
        """
        Detect PII in text.

        Returns:

        {
            "detected": True,
            "types": ["EMAIL"],
            "matches": [...],
            "count": 1,
            "severity": "HIGH",
            "reason": "...",
        }
        """

        if not text or not text.strip():
            return self._empty_result()

        matches: list[dict[str, Any]] = []

        for pii_type, pattern in self.patterns.items():

            if not is_pii_rule_enabled(
                pii_type
            ):
                continue

            try:

                found = re.finditer(
                    pattern,
                    text,
                    flags=re.IGNORECASE,
                )

            except re.error:
                continue

            for match in found:

                value = match.group(
                    0
                )

                matches.append(
                    {
                        "type": pii_type,
                        "value": value,
                        "start": match.start(),
                        "end": match.end(),
                        "severity": self._get_severity(
                            pii_type
                        ),
                    }
                )

        # ----------------------------------------------------
        # DEDUPLICATE
        # ----------------------------------------------------

        matches = self._deduplicate_matches(
            matches
        )

        types = list(
            dict.fromkeys(
                match["type"]
                for match in matches
            )
        )

        severity = self._highest_severity(
            matches
        )

        detected = bool(
            matches
        )

        return {
            "detected": detected,
            "types": types,
            "matches": matches,
            "count": len(matches),
            "severity": severity,
            "reason": (
                self._build_reason(
                    types,
                    severity,
                )
                if detected
                else "No PII detected."
            ),
        }

    # ========================================================
    # SAFE DETECTION
    # ========================================================

    def detect_safe(
        self,
        text: str,
    ) -> dict[str, Any]:
        """
        Detect PII but mask the actual values.

        This should be preferred for audit logs so that the
        audit table does not unnecessarily store sensitive data.
        """

        result = self.detect(
            text
        )

        safe_matches = []

        for match in result[
            "matches"
        ]:

            safe_matches.append(
                {
                    "type": match[
                        "type"
                    ],
                    "value": self.mask_value(
                        match[
                            "value"
                        ]
                    ),
                    "severity": match[
                        "severity"
                    ],
                }
            )

        return {
            **result,
            "matches": safe_matches,
        }

    # ========================================================
    # BOOLEAN CHECK
    # ========================================================

    def contains_pii(
        self,
        text: str,
    ) -> bool:
        """
        Return True if PII is detected.
        """

        result = self.detect(
            text
        )

        return bool(
            result["detected"]
        )

    # ========================================================
    # TYPE CHECK
    # ========================================================

    def detect_type(
        self,
        text: str,
        pii_type: str,
    ) -> list[dict[str, Any]]:
        """
        Detect one specific PII type.
        """

        pattern = self.patterns.get(
            pii_type
        )

        if not pattern:
            return []

        if not is_pii_rule_enabled(
            pii_type
        ):
            return []

        matches: list[dict[str, Any]] = []

        try:

            found = re.finditer(
                pattern,
                text,
                flags=re.IGNORECASE,
            )

        except re.error:
            return []

        for match in found:

            matches.append(
                {
                    "type": pii_type,
                    "value": match.group(
                        0
                    ),
                    "start": match.start(),
                    "end": match.end(),
                    "severity": self._get_severity(
                        pii_type
                    ),
                }
            )

        return matches

    # ========================================================
    # MASKING
    # ========================================================

    @staticmethod
    def mask_value(
        value: str,
    ) -> str:
        """
        Mask sensitive values for safe logging.

        Example:

            john@example.com
            ↓
            jo**************om
        """

        if not value:
            return ""

        length = len(
            value
        )

        if length <= 4:
            return "*" * length

        if length <= 8:
            visible = 1
        else:
            visible = 2

        return (
            value[:visible]
            + ("*" * (length - (visible * 2)))
            + value[-visible:]
        )

    # ========================================================
    # REDACT TEXT
    # ========================================================

    def redact(
        self,
        text: str,
    ) -> str:
        """
        Return text with detected PII replaced by [REDACTED].
        """

        if not text:
            return ""

        redacted = text

        # Sort patterns by match length so overlapping patterns
        # are handled more predictably.
        replacements = []

        for pii_type, pattern in self.patterns.items():

            if not is_pii_rule_enabled(
                pii_type
            ):
                continue

            try:

                matches = list(
                    re.finditer(
                        pattern,
                        redacted,
                        flags=re.IGNORECASE,
                    )
                )

            except re.error:
                continue

            for match in matches:
                replacements.append(
                    (
                        match.start(),
                        match.end(),
                        match.group(0),
                    )
                )

        # Replace from right to left so positions stay valid.
        replacements.sort(
            key=lambda item: item[0],
            reverse=True,
        )

        occupied_ranges: list[
            tuple[int, int]
        ] = []

        for start, end, value in replacements:

            overlaps = any(
                start < existing_end
                and end > existing_start
                for existing_start, existing_end
                in occupied_ranges
            )

            if overlaps:
                continue

            redacted = (
                redacted[:start]
                + "[REDACTED]"
                + redacted[end:]
            )

            occupied_ranges.append(
                (
                    start,
                    end,
                )
            )

        return redacted

    # ========================================================
    # HELPERS
    # ========================================================

    @staticmethod
    def _empty_result() -> dict[str, Any]:
        """
        Empty PII detection result.
        """

        return {
            "detected": False,
            "types": [],
            "matches": [],
            "count": 0,
            "severity": "NONE",
            "reason": "No PII detected.",
        }

    @staticmethod
    def _get_severity(
        pii_type: str,
    ) -> str:
        """
        Get severity from the governance rules.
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

    @staticmethod
    def _highest_severity(
        matches: list[dict[str, Any]],
    ) -> str:
        """
        Return the highest severity among detected PII.
        """

        severity_order = {
            "NONE": 0,
            "LOW": 1,
            "MEDIUM": 2,
            "HIGH": 3,
            "CRITICAL": 4,
        }

        highest = "NONE"

        for match in matches:

            severity = str(
                match.get(
                    "severity",
                    "LOW",
                )
            ).upper()

            if (
                severity_order.get(
                    severity,
                    0,
                )
                > severity_order.get(
                    highest,
                    0,
                )
            ):
                highest = severity

        return highest

    @staticmethod
    def _deduplicate_matches(
        matches: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        Remove duplicate PII matches.
        """

        seen: set[
            tuple[str, str, int, int]
        ] = set()

        unique = []

        for match in matches:

            key = (
                str(
                    match["type"]
                ),
                str(
                    match["value"]
                ),
                int(
                    match["start"]
                ),
                int(
                    match["end"]
                ),
            )

            if key in seen:
                continue

            seen.add(
                key
            )

            unique.append(
                match
            )

        return unique

    @staticmethod
    def _build_reason(
        types: list[str],
        severity: str,
    ) -> str:
        """
        Create a readable compliance reason.
        """

        type_text = ", ".join(
            types
        )

        return (
            f"Potential PII detected: "
            f"{type_text}. "
            f"Highest severity: {severity}."
        )


# ============================================================
# SHARED DETECTOR
# ============================================================

_pii_detector: PIIDetector | None = None


def get_pii_detector() -> PIIDetector:
    """
    Return a shared PII detector.
    """

    global _pii_detector

    if _pii_detector is None:
        _pii_detector = PIIDetector()

    return _pii_detector


# ============================================================
# CONVENIENCE FUNCTIONS
# ============================================================

def detect_pii(
    text: str,
) -> dict[str, Any]:
    """
    Convenience function used by verifier_agent.
    """

    return get_pii_detector().detect(
        text
    )


def detect_pii_safe(
    text: str,
) -> dict[str, Any]:
    """
    Detect PII without exposing raw values.
    """

    return get_pii_detector().detect_safe(
        text
    )


def contains_pii(
    text: str,
) -> bool:
    """
    Return True when PII is present.
    """

    return get_pii_detector().contains_pii(
        text
    )


def redact_pii(
    text: str,
) -> str:
    """
    Replace PII with [REDACTED].
    """

    return get_pii_detector().redact(
        text
    )