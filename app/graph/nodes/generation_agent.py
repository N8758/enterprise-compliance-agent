"""
LangGraph generation agent.

Flow:

retrieval_agent
        ↓
generation_agent
        ↓
draft_answer
        ↓
verifier_agent
"""

import time
from typing import Any

from app.graph.state import AgentState
from app.llm.prompts import (
    SYSTEM_PROMPT,
    build_rag_prompt,
)
from app.llm.provider import get_llm_provider
from app.llm.response_parser import (
    clean_llm_answer,
)


AGENT_NAME = "generation_agent"


def generation_agent(
    state: AgentState,
) -> AgentState:
    """
    Generate a grounded answer from retrieved documents.

    The agent:
    1. Reads the user query.
    2. Reads retrieved context.
    3. Sends the context to Gemini/Groq.
    4. Cleans the response.
    5. Stores token/cost/latency information.
    6. Adds an audit event.
    """

    start_time = time.perf_counter()

    # ============================================================
    # READ STATE
    # ============================================================

    query = state.get(
        "query",
        "",
    ).strip()

    context = state.get(
        "retrieval_context",
        "",
    )

    confidence = float(
        state.get(
            "retrieval_confidence",
            0.0,
        )
        or 0.0
    )

    # ============================================================
    # VALIDATE QUERY
    # ============================================================

    if not query:

        return {
            **state,
            "draft_answer": "",
            "final_answer": "",
            "status": "failed",
            "error": "Query cannot be empty.",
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
                    "status": "failed",
                    "reason": "Query cannot be empty.",
                },
            ),
        }

    # ============================================================
    # HANDLE NO RETRIEVED CONTEXT
    # ============================================================

    if not context.strip():

        answer = (
            "I don't have enough information in the "
            "retrieved enterprise documents to answer "
            "this question confidently."
        )

        latency_ms = _calculate_latency(
            start_time
        )

        return {
            **state,
            "draft_answer": answer,
            "final_answer": answer,
            "model_used": "",
            "provider_used": "",
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "tokens_used": 0,
            "estimated_cost": 0.0,
            "latency_ms": latency_ms,
            "fallback_used": False,
            "status": "generated",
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
                    "reason": "No retrieval context available.",
                    "latency_ms": latency_ms,
                },
            ),
        }

    # ============================================================
    # BUILD PROMPT
    # ============================================================

    prompt = build_rag_prompt(
        query=query,
        context=context,
        confidence=confidence,
    )

    # ============================================================
    # CALL LLM
    # ============================================================

    try:

        llm = get_llm_provider()

        result = llm.generate(
            prompt=prompt,
            system_prompt=SYSTEM_PROMPT,
            temperature=0.2,
            max_tokens=2048,
        )

    except Exception as exc:

        latency_ms = _calculate_latency(
            start_time
        )

        return {
            **state,
            "draft_answer": "",
            "final_answer": "",
            "status": "failed",
            "error": str(exc),
            "latency_ms": latency_ms,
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
                    "status": "error",
                    "latency_ms": latency_ms,
                    "error": str(exc),
                },
            ),
        }

    # ============================================================
    # PARSE RESPONSE
    # ============================================================

    raw_content = result.get(
        "content",
        "",
    )

    answer = clean_llm_answer(
        raw_content
    )

    if not answer:

        latency_ms = _calculate_latency(
            start_time
        )

        return {
            **state,
            "draft_answer": "",
            "final_answer": "",
            "status": "failed",
            "error": (
                "LLM returned an empty response."
            ),
            "latency_ms": latency_ms,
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
                    "status": "error",
                    "latency_ms": latency_ms,
                    "error": (
                        "LLM returned an empty response."
                    ),
                },
            ),
        }

    # ============================================================
    # METRICS
    # ============================================================

    provider_used = str(
        result.get(
            "provider",
            "",
        )
        or ""
    )

    model_used = str(
        result.get(
            "model",
            "",
        )
        or ""
    )

    prompt_tokens = int(
        result.get(
            "prompt_tokens",
            0,
        )
        or 0
    )

    completion_tokens = int(
        result.get(
            "completion_tokens",
            0,
        )
        or 0
    )

    tokens_used = int(
        result.get(
            "tokens_used",
            prompt_tokens
            + completion_tokens,
        )
        or 0
    )

    estimated_cost = float(
        result.get(
            "estimated_cost",
            0.0,
        )
        or 0.0
    )

    provider_latency = int(
        result.get(
            "latency_ms",
            0,
        )
        or 0
    )

    fallback_used = bool(
        result.get(
            "fallback_used",
            False,
        )
    )

    total_latency = _calculate_latency(
        start_time
    )

    # ============================================================
    # AUDIT EVENT
    # ============================================================

    audit_event = {
        "agent": AGENT_NAME,
        "status": "completed",
        "provider": provider_used,
        "model": model_used,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "tokens_used": tokens_used,
        "estimated_cost": estimated_cost,
        "provider_latency_ms": provider_latency,
        "latency_ms": total_latency,
        "fallback_used": fallback_used,
        "answer_generated": True,
    }

    # ============================================================
    # RETURN UPDATED STATE
    # ============================================================

    return {
        **state,

        "draft_answer": answer,

        # Don't treat the draft as final yet.
        # verifier_agent still has to check it.
        "final_answer": "",

        # LLM metrics
        "model_used": model_used,
        "provider_used": provider_used,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "tokens_used": tokens_used,
        "estimated_cost": estimated_cost,
        "latency_ms": total_latency,
        "fallback_used": fallback_used,

        # Status
        "status": "generated",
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
    Add this agent to the executed-agent list.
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
    Append an event to the LangGraph audit trail.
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