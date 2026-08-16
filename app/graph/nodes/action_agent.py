"""
LangGraph Action Agent.

Responsibilities:
- Decide what action should happen after compliance verification.
- Create a compliance ticket for risky requests.
- Draft an internal escalation email.
- Handle low-confidence requests.
- Never expose the raw answer when human review is required.
"""

import time
import uuid
from typing import Any

from app.graph.state import AgentState
from app.llm.prompts import build_escalation_prompt
from app.llm.provider import get_llm_provider
from app.llm.response_parser import parse_escalation_email


AGENT_NAME = "action_agent"


# ============================================================
# MAIN ACTION AGENT
# ============================================================

def action_agent(
    state: AgentState,
) -> AgentState:
    """
    Execute the appropriate action after verification.

    Possible outcomes:

        PII_DETECTED
            ↓
        Ticket + escalation

        HIGH_RISK_CLAUSE
            ↓
        Ticket + escalation

        LOW_CONFIDENCE
            ↓
        Human review

        Other compliance flag
            ↓
        Ticket + escalation
    """

    start_time = time.perf_counter()

    flags = list(
        state.get(
            "compliance_flags",
            [],
        )
    )

    query = state.get(
        "query",
        "",
    ).strip()

    draft_answer = state.get(
        "draft_answer",
        "",
    ).strip()

    reason = state.get(
        "compliance_reason",
        "",
    ).strip()

    # ============================================================
    # NO FLAGS
    # ============================================================

    if not flags:

        latency_ms = _calculate_latency(
            start_time
        )

        return {
            **state,
            "action_taken": "none",
            "ticket_id": None,
            "escalation_subject": None,
            "escalation_body": None,
            "status": "action_completed",
            "error": None,
            "agents_run": _add_agent(
                state.get(
                    "agents_run",
                    [],
                )
            ),
            "audit_trail": _add_audit_event(
                state,
                {
                    "agent": AGENT_NAME,
                    "status": "completed",
                    "action_taken": "none",
                    "latency_ms": latency_ms,
                },
            ),
        }

    # ============================================================
    # LOW CONFIDENCE
    # ============================================================

    if (
        "LOW_CONFIDENCE" in flags
        and not _requires_ticket(flags)
    ):

        final_answer = (
            "This request requires human review because "
            "the available enterprise documents do not "
            "provide enough confidence for an automated answer."
        )

        latency_ms = _calculate_latency(
            start_time
        )

        return {
            **state,
            "final_answer": final_answer,
            "action_taken": "human_review_required",
            "ticket_id": None,
            "escalation_subject": None,
            "escalation_body": None,
            "status": "human_review",
            "error": None,
            "agents_run": _add_agent(
                state.get(
                    "agents_run",
                    [],
                )
            ),
            "audit_trail": _add_audit_event(
                state,
                {
                    "agent": AGENT_NAME,
                    "status": "completed",
                    "action_taken": (
                        "human_review_required"
                    ),
                    "flags": flags,
                    "latency_ms": latency_ms,
                },
            ),
        }

    # ============================================================
    # CREATE TICKET
    # ============================================================

    ticket_id = _generate_ticket_id()

    try:

        ticket_result = _create_ticket(
            state=state,
            ticket_id=ticket_id,
            flags=flags,
            query=query,
            reason=reason,
        )

        ticket_id = (
            ticket_result
            or ticket_id
        )

    except Exception as exc:

        # We still create an escalation draft even if the
        # database ticket creation fails.
        state_error = (
            f"Ticket creation failed: {exc}"
        )

        if reason:
            reason = (
                f"{reason} {state_error}"
            )
        else:
            reason = state_error

    # ============================================================
    # DRAFT ESCALATION EMAIL
    # ============================================================

    escalation_subject = (
        "Compliance Review Required"
    )

    escalation_body = (
        "This request requires human compliance review."
    )

    try:

        prompt = build_escalation_prompt(
            query=query,
            flags=flags,
            draft_answer=draft_answer,
            reason=reason,
        )

        llm = get_llm_provider()

        response = llm.generate(
            prompt=prompt,
            temperature=0.1,
            max_tokens=800,
        )

        email = parse_escalation_email(
            response.get(
                "content",
                "",
            )
        )

        if email.get("subject"):
            escalation_subject = email[
                "subject"
            ]

        if email.get("body"):
            escalation_body = email[
                "body"
            ]

    except Exception as exc:

        escalation_body = (
            "This request requires human review.\n\n"
            f"Compliance flags: {', '.join(flags)}\n"
            f"Reason: {reason}\n"
            f"Question: {query}"
        )

        reason = (
            f"{reason} "
            f"Escalation generation fallback used: {exc}"
        ).strip()

    # ============================================================
    # FINAL USER RESPONSE
    # ============================================================

    final_answer = (
        "This request requires human review because "
        "it triggered enterprise compliance controls."
    )

    if ticket_id:
        final_answer += (
            f" A compliance review ticket has been "
            f"created with reference {ticket_id}."
        )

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
        "status": "completed",
        "action_taken": "ticket_raised",
        "ticket_id": ticket_id,
        "compliance_flags": flags,
        "latency_ms": latency_ms,
    }

    # ============================================================
    # RETURN STATE
    # ============================================================

    return {
        **state,
        "final_answer": final_answer,
        "action_taken": "ticket_raised",
        "ticket_id": ticket_id,
        "escalation_subject": escalation_subject,
        "escalation_body": escalation_body,
        "compliance_reason": reason,
        "status": "action_completed",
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
# TICKET CREATION
# ============================================================

def _create_ticket(
    state: AgentState,
    ticket_id: str,
    flags: list[str],
    query: str,
    reason: str,
) -> str:
    """
    Create a ticket in PostgreSQL.

    The repository is imported lazily so the graph node
    itself remains easy to test.
    """

    try:
        from app.db.repositories.ticket_repository import (
            TicketRepository,
        )
    except ImportError as exc:
        raise RuntimeError(
            "TicketRepository could not be imported."
        ) from exc

    repository = TicketRepository()

    ticket_data = {
        "ticket_id": ticket_id,
        "request_id": state.get(
            "request_id"
        ),
        "user_id": state.get(
            "user_id"
        ),
        "query": query,
        "reason": reason,
        "compliance_flags": flags,
        "status": "OPEN",
        "priority": _calculate_priority(
            flags
        ),
        "category": _calculate_category(
            flags
        ),
    }

    # Try the project's expected repository API first.
    if hasattr(
        repository,
        "create_ticket",
    ):
        result = repository.create_ticket(
            ticket_data
        )

    elif hasattr(
        repository,
        "create",
    ):
        result = repository.create(
            ticket_data
        )

    else:
        raise AttributeError(
            "TicketRepository must implement "
            "create_ticket() or create()."
        )

    # Repository may return:
    # - string ID
    # - object with ticket_id
    # - dictionary
    # - None

    if isinstance(
        result,
        str,
    ):
        return result

    if isinstance(
        result,
        dict,
    ):
        return str(
            result.get(
                "ticket_id",
                ticket_id,
            )
        )

    returned_id = getattr(
        result,
        "ticket_id",
        None,
    )

    if returned_id:
        return str(
            returned_id
        )

    return ticket_id


# ============================================================
# PRIORITY
# ============================================================

def _calculate_priority(
    flags: list[str],
) -> str:
    """
    Determine ticket priority from compliance flags.
    """

    if (
        "PII_DETECTED" in flags
        or "SENSITIVE_INFORMATION" in flags
    ):
        return "HIGH"

    if "HIGH_RISK_CLAUSE" in flags:
        return "HIGH"

    if "UNSUPPORTED_CLAIM" in flags:
        return "MEDIUM"

    if "LOW_CONFIDENCE" in flags:
        return "MEDIUM"

    return "MEDIUM"


# ============================================================
# CATEGORY
# ============================================================

def _calculate_category(
    flags: list[str],
) -> str:
    """
    Determine ticket category.
    """

    if (
        "PII_DETECTED" in flags
        or "SENSITIVE_INFORMATION" in flags
    ):
        return "PRIVACY"

    if "HIGH_RISK_CLAUSE" in flags:
        return "CONTRACT_RISK"

    if "LOW_CONFIDENCE" in flags:
        return "HUMAN_REVIEW"

    if "UNSUPPORTED_CLAIM" in flags:
        return "AI_QUALITY"

    return "COMPLIANCE"


# ============================================================
# SHOULD TICKET
# ============================================================

def _requires_ticket(
    flags: list[str],
) -> bool:
    """
    Determine whether a compliance flag requires
    ticket creation.
    """

    ticket_flags = {
        "PII_DETECTED",
        "HIGH_RISK_CLAUSE",
        "SENSITIVE_INFORMATION",
        "UNSUPPORTED_CLAIM",
    }

    return any(
        flag in ticket_flags
        for flag in flags
    )


# ============================================================
# ID
# ============================================================

def _generate_ticket_id() -> str:
    """
    Generate a human-readable ticket reference.
    """

    short_id = uuid.uuid4().hex[:8].upper()

    return f"COMP-{short_id}"


# ============================================================
# HELPERS
# ============================================================

def _calculate_latency(
    start_time: float,
) -> int:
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