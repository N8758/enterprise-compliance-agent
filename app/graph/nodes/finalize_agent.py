"""
LangGraph Finalize Agent.

This node is responsible for producing the final safe response
after the compliance verifier has completed.

Important:

The draft answer is NOT automatically returned.

The finalizer only returns the answer when the request is
considered compliant and sufficiently confident.
"""

import time
from typing import Any

from app.graph.state import AgentState


AGENT_NAME = "finalize_agent"


# ============================================================
# MAIN FINALIZE AGENT
# ============================================================

def finalize_agent(
    state: AgentState,
) -> AgentState:
    """
    Finalize a verified answer.

    Conditions:

        No compliance flags
        +
        Sufficient retrieval confidence
        +
        Draft answer exists

        → return answer

    Otherwise:

        → human review response
    """

    start_time = time.perf_counter()

    # ============================================================
    # READ STATE
    # ============================================================

    draft_answer = state.get(
        "draft_answer",
        "",
    ).strip()

    flags = list(
        state.get(
            "compliance_flags",
            [],
        )
    )

    retrieval_confidence = float(
        state.get(
            "retrieval_confidence",
            0.0,
        )
        or 0.0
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

    # ============================================================
    # SAFETY CHECK
    # ============================================================

    if flags:

        final_answer = (
            "This request could not be automatically "
            "completed because it triggered enterprise "
            "compliance controls."
        )

        return _build_state(
            state=state,
            final_answer=final_answer,
            action_taken="human_review_required",
            status="human_review",
            reason="Compliance flags are present.",
            start_time=start_time,
        )

    # ============================================================
    # COMPLIANCE CHECK
    # ============================================================

    if not is_compliant:

        final_answer = (
            "This request requires human review because "
            "the answer did not pass the compliance check."
        )

        return _build_state(
            state=state,
            final_answer=final_answer,
            action_taken="human_review_required",
            status="human_review",
            reason=(
                "Compliance verification did not pass."
            ),
            start_time=start_time,
        )

    # ============================================================
    # RETRIEVAL CONFIDENCE CHECK
    # ============================================================

    if (
        retrieval_status
        in {
            "LOW_CONFIDENCE",
            "NO_RESULTS",
            "INVALID_QUERY",
        }
    ):

        final_answer = (
            "I don't have enough information in the "
            "retrieved enterprise documents to answer "
            "this confidently. Please request human review."
        )

        return _build_state(
            state=state,
            final_answer=final_answer,
            action_taken="human_review_required",
            status="human_review",
            reason=(
                f"Retrieval status: "
                f"{retrieval_status}"
            ),
            start_time=start_time,
        )

    # ============================================================
    # NUMERIC CONFIDENCE CHECK
    # ============================================================

    if retrieval_confidence < 0.60:

        final_answer = (
            "I don't have enough confidence in the "
            "retrieved documents to provide an automated "
            "answer. Please request human review."
        )

        return _build_state(
            state=state,
            final_answer=final_answer,
            action_taken="human_review_required",
            status="human_review",
            reason=(
                "Retrieval confidence is below "
                "the minimum safe threshold."
            ),
            start_time=start_time,
        )

    # ============================================================
    # EMPTY ANSWER CHECK
    # ============================================================

    if not draft_answer:

        final_answer = (
            "I could not generate a reliable answer from "
            "the retrieved enterprise documents."
        )

        return _build_state(
            state=state,
            final_answer=final_answer,
            action_taken="human_review_required",
            status="human_review",
            reason="Draft answer is empty.",
            start_time=start_time,
        )

    # ============================================================
    # SUCCESS
    # ============================================================

    final_answer = _clean_final_answer(
        draft_answer
    )

    return _build_state(
        state=state,
        final_answer=final_answer,
        action_taken="none",
        status="completed",
        reason="Answer passed compliance verification.",
        start_time=start_time,
    )


# ============================================================
# STATE BUILDER
# ============================================================

def _build_state(
    state: AgentState,
    final_answer: str,
    action_taken: str,
    status: str,
    reason: str,
    start_time: float,
) -> AgentState:
    """
    Build the final updated state.
    """

    latency_ms = _calculate_latency(
        start_time
    )

    audit_event = {
        "agent": AGENT_NAME,
        "status": status,
        "action_taken": action_taken,
        "latency_ms": latency_ms,
        "reason": reason,
    }

    return {
        **state,

        "final_answer": final_answer,

        "action_taken": action_taken,

        "status": status,

        "error": None,

        "agents_run": _add_agent(
            state.get(
                "agents_run",
                [],
            )
        ),

        "audit_trail": _add_audit_event(
            state,
            audit_event,
        ),
    }


# ============================================================
# ANSWER CLEANING
# ============================================================

def _clean_final_answer(
    answer: str,
) -> str:
    """
    Perform final lightweight answer cleanup.
    """

    answer = answer.strip()

    if not answer:
        return (
            "No answer was generated."
        )

    # Remove accidental repeated Answer: prefix.
    if answer.lower().startswith(
        "answer:"
    ):
        answer = answer[
            len("answer:")
        :].strip()

    # Prevent excessive blank lines.
    while "\n\n\n" in answer:
        answer = answer.replace(
            "\n\n\n",
            "\n\n",
        )

    return answer


# ============================================================
# HELPERS
# ============================================================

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
    Add finalize agent to the execution list.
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
    Add an event to the in-memory audit trail.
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