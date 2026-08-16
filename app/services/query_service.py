"""
Query service for the Enterprise Compliance Agent.

Responsibilities:
- Validate user queries.
- Create request IDs.
- Execute the LangGraph workflow.
- Persist the final audit record.
- Return a clean API-friendly response.

Flow:

FastAPI
   ↓
QueryService
   ↓
LangGraph
   ↓
Retrieval → Generation → Verification
   ↓
Action / Finalize
   ↓
Audit Logger
"""

import time
import uuid
from typing import Any

from app.graph.build_graph import run_graph
from app.governance.audit_logger import (
    get_audit_logger,
)


class QueryService:
    """
    Application service for enterprise document questions.
    """

    def __init__(
        self,
        audit_logger: Any | None = None,
    ) -> None:

        self.audit_logger = (
            audit_logger
            or get_audit_logger()
        )

    # ============================================================
    # MAIN QUERY
    # ============================================================

    def process_query(
        self,
        query: str,
        user_id: str | None = None,
        request_id: str | None = None,
    ) -> dict[str, Any]:
        """
        Execute the complete RAG + compliance workflow.

        Args:
            query:
                User's question.

            user_id:
                Authenticated user ID.

            request_id:
                Optional request ID.

        Returns:
            API-friendly result dictionary.
        """

        start_time = time.perf_counter()

        # --------------------------------------------------------
        # VALIDATE QUERY
        # --------------------------------------------------------

        query = self._validate_query(
            query
        )

        # --------------------------------------------------------
        # REQUEST ID
        # --------------------------------------------------------

        request_id = (
            request_id
            or str(
                uuid.uuid4()
            )
        )

        # --------------------------------------------------------
        # EXECUTE LANGGRAPH
        # --------------------------------------------------------

        try:

            state = run_graph(
                query=query,
                request_id=request_id,
                user_id=user_id,
            )

        except Exception as exc:

            latency_ms = self._latency(
                start_time
            )

            # Record failed request.
            error_state = {
                "request_id": request_id,
                "user_id": user_id,
                "query": query,
                "agents_run": [],
                "retrieved_sources": [],
                "compliance_flags": [],
                "retrieval_confidence": 0.0,
                "model_used": "",
                "provider_used": "",
                "prompt_tokens": 0,
                "completion_tokens": 0,
                "tokens_used": 0,
                "estimated_cost": 0.0,
                "latency_ms": latency_ms,
                "action_taken": None,
                "ticket_id": None,
                "is_compliant": False,
                "status": "failed",
                "error": str(exc),
                "audit_trail": [],
            }

            self._safe_log(
                error_state
            )

            return {
                "success": False,
                "request_id": request_id,
                "final_answer": (
                    "The request could not be processed "
                    "at this time."
                ),
                "compliance_flags": [],
                "action_taken": None,
                "ticket_id": None,
                "confidence": 0.0,
                "status": "failed",
                "error": str(exc),
            }

        # --------------------------------------------------------
        # ENSURE TOTAL LATENCY
        # --------------------------------------------------------

        total_latency = self._latency(
            start_time
        )

        # The graph may already have measured latency.
        # Use total service latency for the audit record.
        state["latency_ms"] = max(
            int(
                state.get(
                    "latency_ms",
                    0,
                )
                or 0
            ),
            total_latency,
        )

        # --------------------------------------------------------
        # PERSIST AUDIT
        # --------------------------------------------------------

        self._safe_log(
            state
        )

        # --------------------------------------------------------
        # BUILD API RESPONSE
        # --------------------------------------------------------

        return self._build_response(
            state
        )

    # ============================================================
    # RESPONSE BUILDER
    # ============================================================

    def _build_response(
        self,
        state: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Convert LangGraph state into a clean API response.
        """

        return {
            "success": (
                state.get(
                    "status"
                )
                not in {
                    "failed",
                    "error",
                }
            ),

            "request_id": state.get(
                "request_id"
            ),

            "final_answer": state.get(
                "final_answer",
                "",
            ),

            "compliance_flags": list(
                state.get(
                    "compliance_flags",
                    [],
                )
                or []
            ),

            "action_taken": state.get(
                "action_taken"
            ),

            "ticket_id": state.get(
                "ticket_id"
            ),

            "confidence": float(
                state.get(
                    "retrieval_confidence",
                    0.0,
                )
                or 0.0
            ),

            "retrieval_status": state.get(
                "retrieval_status"
            ),

            "sources": state.get(
                "retrieved_sources",
                [],
            ),

            "is_compliant": bool(
                state.get(
                    "is_compliant",
                    False,
                )
            ),

            "status": state.get(
                "status",
                "",
            ),

            "model": state.get(
                "model_used",
                "",
            ),

            "provider": state.get(
                "provider_used",
                "",
            ),

            "tokens_used": int(
                state.get(
                    "tokens_used",
                    0,
                )
                or 0
            ),

            "estimated_cost": float(
                state.get(
                    "estimated_cost",
                    0.0,
                )
                or 0.0
            ),

            "latency_ms": int(
                state.get(
                    "latency_ms",
                    0,
                )
                or 0
            ),
        }

    # ============================================================
    # VALIDATION
    # ============================================================

    @staticmethod
    def _validate_query(
        query: str,
    ) -> str:
        """
        Validate and normalize the query.
        """

        if query is None:
            raise ValueError(
                "Query is required."
            )

        if not isinstance(
            query,
            str,
        ):
            raise ValueError(
                "Query must be a string."
            )

        query = query.strip()

        if not query:
            raise ValueError(
                "Query cannot be empty."
            )

        # Prevent accidentally enormous requests.
        if len(query) > 10_000:
            raise ValueError(
                "Query is too long."
            )

        return query

    # ============================================================
    # AUDIT
    # ============================================================

    def _safe_log(
        self,
        state: dict[str, Any],
    ) -> None:
        """
        Persist audit information without allowing audit
        failures to break the user's request.
        """

        try:

            self.audit_logger.log_request(
                state
            )

        except Exception:
            # Audit failure should be visible through application
            # logs, but must not crash the main workflow.
            import logging

            logging.getLogger(
                __name__
            ).exception(
                "Failed to persist query audit record."
            )

    # ============================================================
    # LATENCY
    # ============================================================

    @staticmethod
    def _latency(
        start_time: float,
    ) -> int:
        """
        Return elapsed milliseconds.
        """

        return int(
            (
                time.perf_counter()
                - start_time
            )
            * 1000
        )


# ================================================================
# SHARED SERVICE
# ================================================================

_query_service: QueryService | None = None


def get_query_service() -> QueryService:
    """
    Return a shared QueryService instance.
    """

    global _query_service

    if _query_service is None:
        _query_service = QueryService()

    return _query_service


# ================================================================
# CONVENIENCE FUNCTION
# ================================================================

def process_query(
    query: str,
    user_id: str | None = None,
    request_id: str | None = None,
) -> dict[str, Any]:
    """
    Convenience function for API routes.
    """

    return (
        get_query_service()
        .process_query(
            query=query,
            user_id=user_id,
            request_id=request_id,
        )
    )