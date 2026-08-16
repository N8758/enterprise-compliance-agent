"""
Retrieval confidence checker.

This module determines whether retrieved document results
are sufficiently reliable for automated answering.

It is deliberately separate from the LLM so that the basic
confidence decision remains deterministic and auditable.

The checker considers:

- maximum similarity
- average similarity
- number of retrieved documents
- minimum configured threshold
"""

from typing import Any

from app.governance.rules import (
    CONFIDENCE_RULES,
)


# ============================================================
# DEFAULT SETTINGS
# ============================================================

DEFAULT_MIN_CONFIDENCE = CONFIDENCE_RULES[
    "MIN_RETRIEVAL_CONFIDENCE"
]

DEFAULT_HUMAN_REVIEW_CONFIDENCE = (
    CONFIDENCE_RULES[
        "HUMAN_REVIEW_CONFIDENCE"
    ]
)

DEFAULT_HIGH_CONFIDENCE = (
    CONFIDENCE_RULES[
        "HIGH_CONFIDENCE"
    ]
)


# ============================================================
# CONFIDENCE CHECKER
# ============================================================

class ConfidenceChecker:
    """
    Check whether retrieval confidence is sufficient
    for automated enterprise document answering.
    """

    def __init__(
        self,
        min_confidence: float = DEFAULT_MIN_CONFIDENCE,
        human_review_confidence: float = (
            DEFAULT_HUMAN_REVIEW_CONFIDENCE
        ),
        high_confidence: float = DEFAULT_HIGH_CONFIDENCE,
    ) -> None:

        self.min_confidence = self._clamp(
            min_confidence
        )

        self.human_review_confidence = (
            self._clamp(
                human_review_confidence
            )
        )

        self.high_confidence = self._clamp(
            high_confidence
        )

    # ========================================================
    # BASIC CHECK
    # ========================================================

    def check(
        self,
        confidence: float,
    ) -> dict[str, Any]:
        """
        Check a single confidence score.

        Returns:

        {
            "passed": True,
            "low_confidence": False,
            "confidence": 0.84,
            "level": "HIGH",
            "threshold": 0.60,
            "reason": "..."
        }
        """

        confidence = self._clamp(
            confidence
        )

        # ----------------------------------------------------
        # VERY LOW
        # ----------------------------------------------------

        if (
            confidence
            < self.human_review_confidence
        ):

            return {
                "passed": False,
                "low_confidence": True,
                "confidence": confidence,
                "level": "VERY_LOW",
                "threshold": self.min_confidence,
                "reason": (
                    "Retrieval confidence is very low "
                    "and requires human review."
                ),
            }

        # ----------------------------------------------------
        # BELOW SAFE THRESHOLD
        # ----------------------------------------------------

        if (
            confidence
            < self.min_confidence
        ):

            return {
                "passed": False,
                "low_confidence": True,
                "confidence": confidence,
                "level": "LOW",
                "threshold": self.min_confidence,
                "reason": (
                    "Retrieval confidence is below "
                    "the minimum safe threshold."
                ),
            }

        # ----------------------------------------------------
        # HIGH
        # ----------------------------------------------------

        if (
            confidence
            >= self.high_confidence
        ):

            return {
                "passed": True,
                "low_confidence": False,
                "confidence": confidence,
                "level": "HIGH",
                "threshold": self.min_confidence,
                "reason": (
                    "Retrieval confidence is high enough "
                    "for automated processing."
                ),
            }

        # ----------------------------------------------------
        # MEDIUM / ACCEPTABLE
        # ----------------------------------------------------

        return {
            "passed": True,
            "low_confidence": False,
            "confidence": confidence,
            "level": "MEDIUM",
            "threshold": self.min_confidence,
            "reason": (
                "Retrieval confidence meets the minimum "
                "safe threshold."
            ),
        }

    # ========================================================
    # RETRIEVAL RESULT CHECK
    # ========================================================

    def check_retrieval(
        self,
        documents: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Calculate confidence from retrieved documents.

        Expected document structure:

        {
            "content": "...",
            "score": 0.82,
            "source": "policy.pdf"
        }
        """

        if not documents:
            return {
                "passed": False,
                "low_confidence": True,
                "confidence": 0.0,
                "max_similarity": 0.0,
                "average_similarity": 0.0,
                "document_count": 0,
                "level": "VERY_LOW",
                "threshold": self.min_confidence,
                "reason": (
                    "No relevant documents were retrieved."
                ),
            }

        scores = []

        for document in documents:

            score = document.get(
                "score",
                0.0,
            )

            try:
                score = float(
                    score
                )
            except (
                TypeError,
                ValueError,
            ):
                score = 0.0

            score = self._clamp(
                score
            )

            scores.append(
                score
            )

        if not scores:
            return {
                "passed": False,
                "low_confidence": True,
                "confidence": 0.0,
                "max_similarity": 0.0,
                "average_similarity": 0.0,
                "document_count": len(
                    documents
                ),
                "level": "VERY_LOW",
                "threshold": self.min_confidence,
                "reason": (
                    "Retrieved documents do not contain "
                    "valid similarity scores."
                ),
            }

        max_similarity = max(
            scores
        )

        average_similarity = (
            sum(scores)
            / len(scores)
        )

        # ----------------------------------------------------
        # CONFIDENCE FORMULA
        # ----------------------------------------------------
        #
        # The strongest result matters most, but the average
        # quality of the retrieved context also matters.
        #
        # 70% best result
        # 30% average result
        #
        # This gives us a simple explainable confidence score.
        # ----------------------------------------------------

        confidence = (
            (0.70 * max_similarity)
            + (0.30 * average_similarity)
        )

        result = self.check(
            confidence
        )

        return {
            **result,
            "max_similarity": round(
                max_similarity,
                4,
            ),
            "average_similarity": round(
                average_similarity,
                4,
            ),
            "document_count": len(
                documents
            ),
        }

    # ========================================================
    # MINIMUM DOCUMENT CHECK
    # ========================================================

    def check_with_min_documents(
        self,
        documents: list[dict[str, Any]],
        min_documents: int = 1,
    ) -> dict[str, Any]:
        """
        Check confidence and require at least a certain number
        of retrieved documents.
        """

        if len(
            documents
        ) < min_documents:

            return {
                "passed": False,
                "low_confidence": True,
                "confidence": 0.0,
                "max_similarity": 0.0,
                "average_similarity": 0.0,
                "document_count": len(
                    documents
                ),
                "level": "VERY_LOW",
                "threshold": self.min_confidence,
                "reason": (
                    "Not enough relevant documents "
                    "were retrieved."
                ),
            }

        return self.check_retrieval(
            documents
        )

    # ========================================================
    # BOOLEAN CHECK
    # ========================================================

    def is_confident(
        self,
        confidence: float,
    ) -> bool:
        """
        Return True when confidence passes the threshold.
        """

        result = self.check(
            confidence
        )

        return bool(
            result["passed"]
        )

    # ========================================================
    # HELPERS
    # ========================================================

    @staticmethod
    def _clamp(
        value: float,
    ) -> float:
        """
        Clamp a score between 0 and 1.
        """

        try:
            value = float(
                value
            )
        except (
            TypeError,
            ValueError,
        ):
            return 0.0

        return max(
            0.0,
            min(
                1.0,
                value,
            ),
        )


# ============================================================
# SHARED CHECKER
# ============================================================

_confidence_checker: ConfidenceChecker | None = None


def get_confidence_checker() -> ConfidenceChecker:
    """
    Return a shared ConfidenceChecker instance.
    """

    global _confidence_checker

    if _confidence_checker is None:
        _confidence_checker = ConfidenceChecker()

    return _confidence_checker


# ============================================================
# CONVENIENCE FUNCTIONS
# ============================================================

def check_confidence(
    confidence: float,
) -> dict[str, Any]:
    """
    Convenience function used by verifier_agent.

    Example:

        result = check_confidence(0.82)
    """

    return get_confidence_checker().check(
        confidence
    )


def check_retrieval_confidence(
    documents: list[dict[str, Any]],
) -> dict[str, Any]:
    """
    Calculate confidence from retrieved documents.
    """

    return get_confidence_checker().check_retrieval(
        documents
    )


def is_confident(
    confidence: float,
) -> bool:
    """
    Return True if confidence is sufficient.
    """

    return get_confidence_checker().is_confident(
        confidence
    )