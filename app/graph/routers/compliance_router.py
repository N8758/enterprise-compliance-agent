"""
Compliance router for the LangGraph workflow.

The router decides what happens after verifier_agent:

    verifier_agent
          |
          ├── compliance flags
          │       ↓
          │   action_agent
          │
          └── clean
                  ↓
            finalize_agent
"""

from app.graph.state import AgentState


# ============================================================
# ROUTE NAMES
# ============================================================

ACTION_ROUTE = "action"

FINALIZE_ROUTE = "finalize"


# ============================================================
# COMPLIANCE ROUTER
# ============================================================

def compliance_router(
    state: AgentState,
) -> str:
    """
    Decide the next LangGraph node after verification.

    Returns:

        "action"
            when compliance flags require intervention.

        "finalize"
            when the answer passed compliance checks.
    """

    flags = list(
        state.get(
            "compliance_flags",
            [],
        )
    )

    is_compliant = bool(
        state.get(
            "is_compliant",
            False,
        )
    )

    retrieval_status = state.get(
        "retrieval_status",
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
    # COMPLIANCE FLAGS
    # ============================================================

    if flags:
        return ACTION_ROUTE

    # ============================================================
    # VERIFICATION FAILED
    # ============================================================

    if not is_compliant:
        return ACTION_ROUTE

    # ============================================================
    # LOW RETRIEVAL CONFIDENCE
    # ============================================================

    if retrieval_status in {
        "LOW_CONFIDENCE",
        "NO_RESULTS",
        "INVALID_QUERY",
    }:
        return ACTION_ROUTE

    if retrieval_confidence < 0.60:
        return ACTION_ROUTE

    # ============================================================
    # SAFE TO FINALIZE
    # ============================================================

    return FINALIZE_ROUTE


# ============================================================
# ROUTE WITH REASON
# ============================================================

def get_compliance_route(
    state: AgentState,
) -> dict[str, object]:
    """
    Return routing decision plus explanation.

    Useful for debugging and audit logging.
    """

    flags = list(
        state.get(
            "compliance_flags",
            [],
        )
    )

    is_compliant = bool(
        state.get(
            "is_compliant",
            False,
        )
    )

    retrieval_status = state.get(
        "retrieval_status",
        "",
    )

    confidence = float(
        state.get(
            "retrieval_confidence",
            0.0,
        )
        or 0.0
    )

    route = compliance_router(
        state
    )

    if route == ACTION_ROUTE:

        if flags:
            reason = (
                "Compliance flags detected: "
                + ", ".join(flags)
            )

        elif not is_compliant:
            reason = (
                "Compliance verification failed."
            )

        elif retrieval_status:
            reason = (
                f"Retrieval status requires review: "
                f"{retrieval_status}"
            )

        else:
            reason = (
                "Retrieval confidence is below "
                "the configured threshold."
            )

    else:

        reason = (
            "Answer passed compliance verification "
            "and retrieval confidence checks."
        )

    return {
        "route": route,
        "reason": reason,
        "flags": flags,
        "confidence": confidence,
        "is_compliant": is_compliant,
    }