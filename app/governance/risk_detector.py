"""
Enterprise contract risk detector.

This module detects potentially high-risk contract language
using transparent keyword and phrase rules.

It is intentionally deterministic so the compliance decision
can be explained and audited.

IMPORTANT:
This detector does NOT provide legal advice.
It only identifies language that should receive additional
review.
"""

import re
from typing import Any

from app.governance.rules import (
    HIGH_RISK_TERMS,
)


# ============================================================
# RISK DETECTOR
# ============================================================

class RiskDetector:
    """
    Detect potentially high-risk contract language.
    """

    def __init__(
        self,
        risk_rules: dict[str, dict[str, object]] | None = None,
    ) -> None:

        self.risk_rules = (
            risk_rules
            or HIGH_RISK_TERMS
        )

    # ========================================================
    # MAIN DETECTION
    # ========================================================

    def detect(
        self,
        text: str,
    ) -> dict[str, Any]:
        """
        Detect high-risk contract terms.

        Returns:

        {
            "detected": True,
            "categories": ["TERMINATION"],
            "matches": [...],
            "count": 2,
            "severity": "HIGH",
            "reason": "..."
        }
        """

        if not text or not text.strip():
            return self._empty_result()

        text_lower = text.lower()

        matches: list[dict[str, Any]] = []

        # ----------------------------------------------------
        # CHECK EVERY RISK CATEGORY
        # ----------------------------------------------------

        for category, rule in self.risk_rules.items():

            keywords = rule.get(
                "keywords",
                [],
            )

            severity = str(
                rule.get(
                    "severity",
                    "MEDIUM",
                )
            )

            description = str(
                rule.get(
                    "description",
                    "",
                )
            )

            for keyword in keywords:

                keyword = str(
                    keyword
                ).strip()

                if not keyword:
                    continue

                # ------------------------------------------------
                # Use escaped regex for phrase/keyword matching.
                # ------------------------------------------------

                pattern = (
                    r"(?<!\w)"
                    + re.escape(
                        keyword.lower()
                    )
                    + r"(?!\w)"
                )

                try:

                    found = re.finditer(
                        pattern,
                        text_lower,
                    )

                except re.error:
                    continue

                for match in found:

                    original_value = text[
                        match.start() : match.end()
                    ]

                    matches.append(
                        {
                            "category": category,
                            "keyword": original_value,
                            "normalized_keyword": keyword,
                            "severity": severity,
                            "description": description,
                            "start": match.start(),
                            "end": match.end(),
                        }
                    )

        # ----------------------------------------------------
        # DEDUPLICATE
        # ----------------------------------------------------

        matches = self._deduplicate_matches(
            matches
        )

        categories = list(
            dict.fromkeys(
                match["category"]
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
            "categories": categories,
            "matches": matches,
            "count": len(matches),
            "severity": severity,
            "reason": (
                self._build_reason(
                    categories,
                    severity,
                )
                if detected
                else "No high-risk contract terms detected."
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
        Return risk detection results without exposing
        unnecessary source text.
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
                    "category": match[
                        "category"
                    ],
                    "keyword": match[
                        "keyword"
                    ],
                    "severity": match[
                        "severity"
                    ],
                    "description": match[
                        "description"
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

    def contains_risk(
        self,
        text: str,
    ) -> bool:
        """
        Return True if potentially risky language is detected.
        """

        result = self.detect(
            text
        )

        return bool(
            result["detected"]
        )

    # ========================================================
    # CATEGORY DETECTION
    # ========================================================

    def detect_category(
        self,
        text: str,
        category: str,
    ) -> list[dict[str, Any]]:
        """
        Detect one specific risk category.
        """

        rule = self.risk_rules.get(
            category
        )

        if not rule:
            return []

        keywords = rule.get(
            "keywords",
            [],
        )

        severity = str(
            rule.get(
                "severity",
                "MEDIUM",
            )
        )

        description = str(
            rule.get(
                "description",
                "",
            )
        )

        matches: list[dict[str, Any]] = []

        for keyword in keywords:

            keyword = str(
                keyword
            ).strip()

            if not keyword:
                continue

            pattern = (
                r"(?<!\w)"
                + re.escape(
                    keyword.lower()
                )
                + r"(?!\w)"
            )

            try:

                found = re.finditer(
                    pattern,
                    text.lower(),
                )

            except re.error:
                continue

            for match in found:

                matches.append(
                    {
                        "category": category,
                        "keyword": text[
                            match.start() : match.end()
                        ],
                        "severity": severity,
                        "description": description,
                        "start": match.start(),
                        "end": match.end(),
                    }
                )

        return matches

    # ========================================================
    # HELPERS
    # ========================================================

    @staticmethod
    def _empty_result() -> dict[str, Any]:
        """
        Empty detection result.
        """

        return {
            "detected": False,
            "categories": [],
            "matches": [],
            "count": 0,
            "severity": "NONE",
            "reason": (
                "No high-risk contract terms detected."
            ),
        }

    @staticmethod
    def _highest_severity(
        matches: list[dict[str, Any]],
    ) -> str:
        """
        Determine highest risk severity.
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
        Remove duplicate risk matches.
        """

        seen: set[
            tuple[str, str, int, int]
        ] = set()

        unique = []

        for match in matches:

            key = (
                str(
                    match["category"]
                ),
                str(
                    match["normalized_keyword"]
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
        categories: list[str],
        severity: str,
    ) -> str:
        """
        Build readable risk explanation.
        """

        category_text = ", ".join(
            categories
        )

        return (
            f"Potential high-risk contract "
            f"language detected in categories: "
            f"{category_text}. "
            f"Highest severity: {severity}."
        )


# ============================================================
# SHARED DETECTOR
# ============================================================

_risk_detector: RiskDetector | None = None


def get_risk_detector() -> RiskDetector:
    """
    Return a shared RiskDetector instance.
    """

    global _risk_detector

    if _risk_detector is None:
        _risk_detector = RiskDetector()

    return _risk_detector


# ============================================================
# CONVENIENCE FUNCTIONS
# ============================================================

def detect_risk(
    text: str,
) -> dict[str, Any]:
    """
    Convenience function used by verifier_agent.
    """

    return get_risk_detector().detect(
        text
    )


def detect_risk_safe(
    text: str,
) -> dict[str, Any]:
    """
    Safe risk detection for audit logging.
    """

    return get_risk_detector().detect_safe(
        text
    )


def contains_risk(
    text: str,
) -> bool:
    """
    Return True when high-risk language is detected.
    """

    return get_risk_detector().contains_risk(
        text
    )