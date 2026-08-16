"""
LangGraph compliance verifier agent.

This is the governance layer of the system.

It checks:

1. PII exposure
2. High-risk contract language
3. Unsupported claims
4. Retrieval confidence
5. LLM-based compliance verification

The verifier does NOT directly create tickets.
The action_agent will handle that after the graph router
detects compliance flags.
"""

import time
from typing import Any

from app.graph.state import AgentState
from app.governance.confidence_checker import (
    check_confidence,
)
from app.governance.pii_detector import (
    detect_pii,
)
from app.governance.risk_detector import (
    detect_risk,
)
from app.llm.prompts import (
    build_compliance_prompt,
)
from app.llm.provider import get_llm_provider
from app.llm.response_parser import (
    parse_compliance_response,
)


AGENT_NAME = "verifier_agent"


def verifier_agent(
    state: AgentState,
) -> AgentState:
    """
    Verify the generated answer against enterprise compliance
    rules.

    Verification happens in multiple layers:

        Draft Answer
             ↓
        PII Detection
             ↓
        Risk Detection
             ↓
        Confidence Check
             ↓
        LLM Verification
             ↓
        Compliance Decision
    """

    start_time = time.perf_counter()

    query = state.get(
        "query",
        "",
    ).strip()

    draft_answer = state.get(
        "draft_answer",
        "",
    ).strip()

    context = state.get(
        "retrieval_context",
        "",
    )

    retrieval_confidence = float(
        state.get(
            "retrieval_confidence",
            0.0,
        )
        or 0.0
    )

    # ============================================================
    # INITIAL FLAGS
    # ============================================================

    flags: list[str] = []

    reasons: list[str] = []

    # ============================================================
    # PII DETECTION
    # ============================================================

    try:

        pii_result = detect_pii(
            draft_answer
        )

        pii_detected = _extract_detected(
            pii_result
        )

        if pii_detected:
            flags.append(
                "PII_DETECTED"
            )

            reasons.append(
                _extract_reason(
                    pii_result,
                    "Potential personally identifiable "
                    "information detected.",
                )
            )

    except Exception as exc:

        reasons.append(
            f"PII detector error: {exc}"
        )

    # ============================================================
    # HIGH-RISK CONTRACT DETECTION
    # ============================================================

    try:

        risk_result = detect_risk(
            draft_answer
        )

        risk_detected = _extract_detected(
            risk_result
        )

        if risk_detected:
            flags.append(
                "HIGH_RISK_CLAUSE"
            )

            reasons.append(
                _extract_reason(
                    risk_result,
                    "Potential high-risk contract "
                    "language detected.",
                )
            )

    except Exception as exc:

        reasons.append(
            f"Risk detector error: {exc}"
        )

    # ============================================================
    # RETRIEVAL CONFIDENCE
    # ============================================================

    try:

        confidence_result = check_confidence(
            retrieval_confidence
        )

        confidence_low = _extract_low_confidence(
            confidence_result
        )

        if confidence_low:
            flags.append(
                "LOW_CONFIDENCE"
            )

            reasons.append(
                _extract_reason(
                    confidence_result,
                    "Retrieval confidence is below "
                    "the configured threshold.",
                )
            )

    except Exception:

        # Fallback if confidence_checker has a different
        # interface than expected.
        if retrieval_confidence < 0.60:

            flags.append(
                "LOW_CONFIDENCE"
            )

            reasons.append(
                "Retrieval confidence is below "
                "the minimum threshold."
            )

    # ============================================================
    # LLM COMPLIANCE VERIFICATION
    # ============================================================

    llm_result: dict[str, Any] = {}

    try:

        verifier_prompt = (
            build_compliance_prompt(
                query=query,
                draft_answer=draft_answer,
                context=context,
                confidence=retrieval_confidence,
            )
        )

        llm = get_llm_provider()

        response = llm.generate(
            prompt=verifier_prompt,
            temperature=0,
            max_tokens=512,
        )

        llm_result = parse_compliance_response(
            response.get(
                "content",
                "",
            )
        )

        # --------------------------------------------------------
        # LLM FLAGS
        # --------------------------------------------------------

        for flag in llm_result.get(
            "flags",
            [],
        ):

            flag = str(
                flag
            ).strip()

            if flag and flag not in flags:
                flags.append(
                    flag
                )

        # --------------------------------------------------------
        # LLM REASON
        # --------------------------------------------------------

        llm_reason = str(
            llm_result.get(
                "reason",
                "",
            )
            or ""
        ).strip()

        if llm_reason:
            reasons.append(
                llm_reason
            )

    except Exception as exc:

        reasons.append(
            f"LLM compliance verification "
            f"was unavailable: {exc}"
        )

    # ============================================================
    # REMOVE DUPLICATE FLAGS
    # ============================================================

    flags = list(
        dict.fromkeys(
            flags
        )
    )

    # ============================================================
    # FINAL COMPLIANCE DECISION
    # ============================================================

    is_compliant = len(
        flags
    ) == 0

    # ============================================================
    # COMPLIANCE CONFIDENCE
    # ============================================================

    llm_confidence = float(
        llm_result.get(
            "confidence",
            0.0,
        )
        or 0.0
    )

    # If there were no LLM confidence values, use retrieval
    # confidence as the baseline.
    if llm_confidence <= 0:
        compliance_confidence = (
            retrieval_confidence
        )
    else:
        compliance_confidence = (
            llm_confidence
        )

    compliance_confidence = max(
        0.0,
        min(
            1.0,
            compliance_confidence,
        ),
    )

    # ============================================================
    # REASON
    # ============================================================

    if reasons:
        compliance_reason = " ".join(
            dict.fromkeys(
                reasons
            )
        )
    else:
        compliance_reason = (
            "No compliance violations detected."
        )

    # ============================================================
    # STATUS
    # ============================================================

    if is_compliant:
        status = "verified"
    else:
        status = "flagged"

    # ============================================================
    # LATENCY
    # ============================================================

    latency_ms = _calculate_latency(
        start_time
    )

    # ============================================================
    # AUDIT EVENT
    # ============================================================

    audit_event = {
        "agent": AGENT_NAME,
        "status": status,
        "latency_ms": latency_ms,
        "compliance_flags": flags,
        "is_compliant": is_compliant,
        "compliance_confidence": round(
            compliance_confidence,
            4,
        ),
        "retrieval_confidence": round(
            retrieval_confidence,
            4,
        ),
        "reason": compliance_reason,
    }

    # ============================================================
    # RETURN STATE
    # ============================================================

    return {
        **state,

        # Compliance
        "compliance_flags": flags,
        "compliance_reason": compliance_reason,
        "compliance_confidence": round(
            compliance_confidence,
            4,
        ),
        "is_compliant": is_compliant,

        # Status
        "status": status,
        "error": None,

        # Agent tracking
        "agents_run": _add_agent(
            state.get(
                "agents_run",
                [],
            )
        ),

        # Audit
        "audit_trail": _add_audit_event(
            state,
            audit_event,
        ),
    }


# ================================================================
# HELPERS
# ================================================================

def _extract_detected(
    result: Any,
) -> bool:
    """
    Normalize different detector response formats.

    Supports:

        True

    or:

        {
            "detected": True
        }

    or:

        {
            "is_detected": True
        }

    or:

        {
            "matches": [...]
        }
    """

    if isinstance(
        result,
        bool,
    ):
        return result

    if isinstance(
        result,
        dict,
    ):

        if "detected" in result:
            return bool(
                result["detected"]
            )

        if "is_detected" in result:
            return bool(
                result["is_detected"]
            )

        if "matches" in result:
            return bool(
                result["matches"]
            )

        if "found" in result:
            return bool(
                result["found"]
            )

    return False


def _extract_reason(
    result: Any,
    default: str,
) -> str:
    """
    Extract a human-readable reason from detector output.
    """

    if isinstance(
        result,
        dict,
    ):

        for key in (
            "reason",
            "message",
            "details",
            "description",
        ):

            value = result.get(
                key
            )

            if value:
                return str(
                    value
                )

    return default


def _extract_low_confidence(
    result: Any,
) -> bool:
    """
    Normalize confidence checker responses.
    """

    if isinstance(
        result,
        bool,
    ):
        return result

    if isinstance(
        result,
        dict,
    ):

        if "low_confidence" in result:
            return bool(
                result[
                    "low_confidence"
                ]
            )

        if "is_low_confidence" in result:
            return bool(
                result[
                    "is_low_confidence"
                ]
            )

        if "passed" in result:
            return not bool(
                result["passed"]
            )

        if "valid" in result:
            return not bool(
                result["valid"]
            )

    return False


def _calculate_latency(
    start_time: float,
) -> int:
    """
    Calculate elapsed time in milliseconds.
    """

    return int(
        (
            time.perf_counter()
            - start_time
        )
        * 1000
    )


def _add_agent(
    agents_run: list[str],
) -> list[str]:
    """
    Add verifier agent to the agent execution list.
    """

    updated = list(
        agents_run
    )

    if AGENT_NAME not in updated:
        updated.append(
            AGENT_NAME
        )

    return updated


def _add_audit_event(
    state: AgentState,
    event: dict[str, Any],
) -> list[dict[str, Any]]:
    """
    Add an event to the LangGraph audit trail.
    """

    audit_trail = list(
        state.get(
            "audit_trail",
            [],
        )
    )

    audit_trail.append(
        event
    )

    return audit_trail