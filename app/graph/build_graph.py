"""
Build the Enterprise Compliance Agent LangGraph.

Workflow:

START
  ↓
retrieval_agent
  ↓
generation_agent
  ↓
verifier_agent
  ↓
compliance_router
  ├── action_agent
  │       ↓
  │      END
  │
  └── finalize_agent
          ↓
         END
"""

from typing import Any

from langgraph.graph import (
    END,
    START,
    StateGraph,
)

from app.graph.state import AgentState

from app.graph.nodes.retrieval_agent import (
    retrieval_agent,
)

from app.graph.nodes.generation_agent import (
    generation_agent,
)

from app.graph.nodes.verifier_agent import (
    verifier_agent,
)

from app.graph.nodes.action_agent import (
    action_agent,
)

from app.graph.nodes.finalize_agent import (
    finalize_agent,
)

from app.graph.routers.compliance_router import (
    ACTION_ROUTE,
    FINALIZE_ROUTE,
    compliance_router,
)


# ============================================================
# GRAPH BUILDER
# ============================================================

def build_graph():
    """
    Build and compile the Enterprise Compliance Agent graph.

    Returns:
        Compiled LangGraph application.
    """

    # ----------------------------------------------------------
    # CREATE STATE GRAPH
    # ----------------------------------------------------------

    graph = StateGraph(
        AgentState
    )

    # ----------------------------------------------------------
    # ADD NODES
    # ----------------------------------------------------------

    graph.add_node(
        "retrieval_agent",
        retrieval_agent,
    )

    graph.add_node(
        "generation_agent",
        generation_agent,
    )

    graph.add_node(
        "verifier_agent",
        verifier_agent,
    )

    graph.add_node(
        "action_agent",
        action_agent,
    )

    graph.add_node(
        "finalize_agent",
        finalize_agent,
    )

    # ----------------------------------------------------------
    # START → RETRIEVAL
    # ----------------------------------------------------------

    graph.add_edge(
        START,
        "retrieval_agent",
    )

    # ----------------------------------------------------------
    # RETRIEVAL → GENERATION
    # ----------------------------------------------------------

    graph.add_edge(
        "retrieval_agent",
        "generation_agent",
    )

    # ----------------------------------------------------------
    # GENERATION → VERIFIER
    # ----------------------------------------------------------

    graph.add_edge(
        "generation_agent",
        "verifier_agent",
    )

    # ----------------------------------------------------------
    # VERIFIER → CONDITIONAL ROUTER
    # ----------------------------------------------------------

    graph.add_conditional_edges(
        "verifier_agent",
        compliance_router,
        {
            ACTION_ROUTE: "action_agent",
            FINALIZE_ROUTE: "finalize_agent",
        },
    )

    # ----------------------------------------------------------
    # ACTION → END
    # ----------------------------------------------------------

    graph.add_edge(
        "action_agent",
        END,
    )

    # ----------------------------------------------------------
    # FINALIZE → END
    # ----------------------------------------------------------

    graph.add_edge(
        "finalize_agent",
        END,
    )

    # ----------------------------------------------------------
    # COMPILE
    # ----------------------------------------------------------

    return graph.compile()


# ============================================================
# SHARED COMPILED GRAPH
# ============================================================

_compiled_graph = None


def get_graph():
    """
    Return a shared compiled LangGraph instance.

    This avoids rebuilding the graph for every API request.
    """

    global _compiled_graph

    if _compiled_graph is None:
        _compiled_graph = build_graph()

    return _compiled_graph


# ============================================================
# RUN GRAPH
# ============================================================

def run_graph(
    query: str,
    request_id: str | None = None,
    user_id: str | None = None,
) -> AgentState:
    """
    Execute the complete enterprise compliance workflow.

    Args:
        query:
            User's enterprise document question.

        request_id:
            Optional request UUID used for audit tracking.

        user_id:
            Optional authenticated user ID.

    Returns:
        Final AgentState.
    """

    if not query or not query.strip():
        raise ValueError(
            "Query cannot be empty."
        )

    initial_state: AgentState = {
        "request_id": request_id or "",
        "user_id": user_id,
        "query": query.strip(),

        "retrieved_docs": [],
        "retrieved_sources": [],
        "retrieval_context": "",

        "retrieval_confidence": 0.0,
        "max_similarity": 0.0,
        "average_similarity": 0.0,
        "retrieval_status": "",

        "draft_answer": "",
        "final_answer": "",

        "model_used": "",
        "provider_used": "",
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "tokens_used": 0,
        "estimated_cost": 0.0,
        "latency_ms": 0,
        "fallback_used": False,

        "compliance_flags": [],
        "compliance_reason": "",
        "compliance_confidence": 0.0,
        "is_compliant": False,

        "action_taken": None,
        "ticket_id": None,
        "escalation_subject": None,
        "escalation_body": None,

        "agents_run": [],
        "audit_trail": [],

        "status": "started",
        "error": None,
    }

    graph = get_graph()

    result = graph.invoke(
        initial_state
    )

    return result


# ============================================================
# ASYNC GRAPH EXECUTION
# ============================================================

async def run_graph_async(
    query: str,
    request_id: str | None = None,
    user_id: str | None = None,
) -> AgentState:
    """
    Async version of graph execution.

    Useful for FastAPI endpoints.
    """

    if not query or not query.strip():
        raise ValueError(
            "Query cannot be empty."
        )

    initial_state: AgentState = {
        "request_id": request_id or "",
        "user_id": user_id,
        "query": query.strip(),

        "retrieved_docs": [],
        "retrieved_sources": [],
        "retrieval_context": "",

        "retrieval_confidence": 0.0,
        "max_similarity": 0.0,
        "average_similarity": 0.0,
        "retrieval_status": "",

        "draft_answer": "",
        "final_answer": "",

        "model_used": "",
        "provider_used": "",
        "prompt_tokens": 0,
        "completion_tokens": 0,
        "tokens_used": 0,
        "estimated_cost": 0.0,
        "latency_ms": 0,
        "fallback_used": False,

        "compliance_flags": [],
        "compliance_reason": "",
        "compliance_confidence": 0.0,
        "is_compliant": False,

        "action_taken": None,
        "ticket_id": None,
        "escalation_subject": None,
        "escalation_body": None,

        "agents_run": [],
        "audit_trail": [],

        "status": "started",
        "error": None,
    }

    graph = get_graph()

    result = await graph.ainvoke(
        initial_state
    )

    return result


# ============================================================
# GRAPH VISUALIZATION / DEBUGGING
# ============================================================

def get_graph_structure() -> dict[str, Any]:
    """
    Return a simple representation of the graph.

    Useful for health/debug endpoints.
    """

    return {
        "nodes": [
            "retrieval_agent",
            "generation_agent",
            "verifier_agent",
            "action_agent",
            "finalize_agent",
        ],
        "edges": [
            {
                "from": "START",
                "to": "retrieval_agent",
            },
            {
                "from": "retrieval_agent",
                "to": "generation_agent",
            },
            {
                "from": "generation_agent",
                "to": "verifier_agent",
            },
            {
                "from": "verifier_agent",
                "to": "conditional_router",
            },
            {
                "from": "conditional_router",
                "to": "action_agent",
                "condition": "compliance_flags",
            },
            {
                "from": "conditional_router",
                "to": "finalize_agent",
                "condition": "clean",
            },
            {
                "from": "action_agent",
                "to": "END",
            },
            {
                "from": "finalize_agent",
                "to": "END",
            },
        ],
    }