"""
LangGraph retrieval agent.

This node is responsible for:

1. Receiving the user's query.
2. Searching the FAISS vector index.
3. Retrieving the most relevant document chunks.
4. Building the context for the generation agent.
5. Calculating retrieval confidence.
6. Recording retrieval information in the audit trail.
"""

import time
from typing import Any

from app.graph.state import AgentState
from app.retrieval.retriever import get_retriever


AGENT_NAME = "retrieval_agent"


def retrieval_agent(
    state: AgentState,
) -> AgentState:
    """
    Retrieve relevant enterprise document chunks.

    LangGraph passes the shared AgentState into this function
    and receives the updated state back.
    """

    start_time = time.perf_counter()

    # ============================================================
    # READ QUERY
    # ============================================================

    query = state.get(
        "query",
        "",
    )

    if not query or not query.strip():

        return {
            **state,
            "retrieved_docs": [],
            "retrieved_sources": [],
            "retrieval_context": "",
            "retrieval_confidence": 0.0,
            "max_similarity": 0.0,
            "average_similarity": 0.0,
            "retrieval_status": "INVALID_QUERY",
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
                event={
                    "agent": AGENT_NAME,
                    "status": "failed",
                    "reason": "Query cannot be empty.",
                },
            ),
        }

    query = query.strip()

    # ============================================================
    # RETRIEVER
    # ============================================================

    try:
        retriever = get_retriever()

        retrieval_result = (
            retriever.retrieve_with_confidence(
                query=query,
            )
        )

    except Exception as exc:

        latency_ms = _calculate_latency(
            start_time
        )

        return {
            **state,
            "retrieved_docs": [],
            "retrieved_sources": [],
            "retrieval_context": "",
            "retrieval_confidence": 0.0,
            "max_similarity": 0.0,
            "average_similarity": 0.0,
            "retrieval_status": "ERROR",
            "status": "failed",
            "error": str(exc),
            "agents_run": _add_agent(
                state.get(
                    "agents_run",
                    [],
                )
            ),
            "audit_trail": _add_audit_event(
                state,
                event={
                    "agent": AGENT_NAME,
                    "status": "error",
                    "latency_ms": latency_ms,
                    "error": str(exc),
                },
            ),
        }

    # ============================================================
    # RESULTS
    # ============================================================

    documents = retrieval_result.get(
        "documents",
        [],
    )

    confidence = float(
        retrieval_result.get(
            "confidence",
            0.0,
        )
        or 0.0
    )

    max_similarity = float(
        retrieval_result.get(
            "max_similarity",
            0.0,
        )
        or 0.0
    )

    average_similarity = float(
        retrieval_result.get(
            "average_similarity",
            0.0,
        )
        or 0.0
    )

    low_confidence = bool(
        retrieval_result.get(
            "low_confidence",
            False,
        )
    )

    has_results = bool(
        retrieval_result.get(
            "has_results",
            False,
        )
    )

    # ============================================================
    # RETRIEVAL STATUS
    # ============================================================

    if not has_results:
        retrieval_status = "NO_RESULTS"

    elif low_confidence:
        retrieval_status = "LOW_CONFIDENCE"

    else:
        retrieval_status = "GOOD"

    # ============================================================
    # BUILD CONTEXT
    # ============================================================

    context = _build_context(
        documents
    )

    # ============================================================
    # SOURCES
    # ============================================================

    sources = retriever.get_sources(
        documents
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
        "latency_ms": latency_ms,
        "documents_retrieved": len(
            documents
        ),
        "retrieval_confidence": confidence,
        "max_similarity": max_similarity,
        "average_similarity": average_similarity,
        "retrieval_status": retrieval_status,
        "sources": sources,
    }

    # ============================================================
    # UPDATED STATE
    # ============================================================

    return {
        **state,

        # Retrieval
        "retrieved_docs": documents,
        "retrieved_sources": sources,
        "retrieval_context": context,

        # Confidence
        "retrieval_confidence": confidence,
        "max_similarity": max_similarity,
        "average_similarity": average_similarity,
        "retrieval_status": retrieval_status,

        # Status
        "status": "retrieved",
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
            event=audit_event,
        ),
    }


# ================================================================
# CONTEXT BUILDER
# ================================================================

def _build_context(
    documents: list[dict[str, Any]],
) -> str:
    """
    Convert retrieved document chunks into an LLM-ready context.
    """

    if not documents:
        return ""

    context_parts: list[str] = []

    for index, document in enumerate(
        documents,
        start=1,
    ):

        content = str(
            document.get(
                "content",
                "",
            )
            or ""
        ).strip()

        if not content:
            continue

        source = (
            document.get(
                "source"
            )
            or "Unknown document"
        )

        page = document.get(
            "page"
        )

        score = float(
            document.get(
                "score",
                0.0,
            )
            or 0.0
        )

        document_id = document.get(
            "document_id"
        )

        chunk_id = document.get(
            "chunk_id"
        )

        # --------------------------------------------------------
        # SOURCE LABEL
        # --------------------------------------------------------

        if page is not None:
            source_label = (
                f"{source}, page {page}"
            )
        else:
            source_label = str(
                source
            )

        # --------------------------------------------------------
        # DOCUMENT IDENTIFIERS
        # --------------------------------------------------------

        identifiers: list[str] = []

        if document_id:
            identifiers.append(
                f"Document ID: {document_id}"
            )

        if chunk_id:
            identifiers.append(
                f"Chunk ID: {chunk_id}"
            )

        identifier_text = ""

        if identifiers:
            identifier_text = (
                "\n"
                + "\n".join(
                    identifiers
                )
            )

        # --------------------------------------------------------
        # CONTEXT BLOCK
        # --------------------------------------------------------

        context_parts.append(
            f"""
[DOCUMENT {index}]
Source: {source_label}
Similarity Score: {score:.4f}{identifier_text}

Content:
{content}
""".strip()
        )

    return "\n\n".join(
        context_parts
    )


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
    Add this agent to the list of executed agents
    without creating duplicates.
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

    existing = list(
        state.get(
            "audit_trail",
            [],
        )
    )

    event_with_timestamp = {
        **event,
        "agent": event.get(
            "agent",
            AGENT_NAME,
        ),
    }

    existing.append(
        event_with_timestamp
    )

    return existing