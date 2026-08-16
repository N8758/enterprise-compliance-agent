"""
Enterprise audit logger.

The audit logger records what happened during every AI request.

The goal is to make the system auditable:

- request ID
- user ID
- query
- agents executed
- retrieved sources
- compliance flags
- confidence
- model
- token usage
- cost
- latency
- action taken
- ticket ID
- timestamp

IMPORTANT:
Do not store unnecessary raw PII in audit logs.
Sensitive values should be redacted before logging.
"""

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from app.governance.cost_tracker import (
    get_cost_tracker,
)


# ============================================================
# LOGGER
# ============================================================

logger = logging.getLogger(
    "enterprise_compliance.audit"
)


# ============================================================
# AUDIT LOGGER
# ============================================================

class AuditLogger:
    """
    Service responsible for recording enterprise AI audit events.

    The logger supports:

    1. LangGraph in-memory audit trails.
    2. PostgreSQL persistence through AuditRepository.
    3. Safe serialization for JSON/API responses.
    """

    def __init__(
        self,
        repository: Any | None = None,
    ) -> None:

        self.repository = repository

    # ========================================================
    # LOG COMPLETE REQUEST
    # ========================================================

    def log_request(
        self,
        state: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Create and persist an audit record from AgentState.
        """

        audit_record = self.build_record(
            state
        )

        self._persist(
            audit_record
        )

        return audit_record

    # ========================================================
    # BUILD AUDIT RECORD
    # ========================================================

    def build_record(
        self,
        state: dict[str, Any],
    ) -> dict[str, Any]:
        """
        Convert AgentState into a normalized audit record.
        """

        request_id = (
            state.get(
                "request_id"
            )
            or str(
                uuid.uuid4()
            )
        )

        query = str(
            state.get(
                "query",
                "",
            )
            or ""
        )

        agents_run = list(
            state.get(
                "agents_run",
                [],
            )
            or []
        )

        retrieved_sources = list(
            state.get(
                "retrieved_sources",
                [],
            )
            or []
        )

        compliance_flags = list(
            state.get(
                "compliance_flags",
                [],
            )
            or []
        )

        confidence = float(
            state.get(
                "retrieval_confidence",
                0.0,
            )
            or 0.0
        )

        model_used = str(
            state.get(
                "model_used",
                "",
            )
            or ""
        )

        provider_used = str(
            state.get(
                "provider_used",
                "",
            )
            or ""
        )

        prompt_tokens = int(
            state.get(
                "prompt_tokens",
                0,
            )
            or 0
        )

        completion_tokens = int(
            state.get(
                "completion_tokens",
                0,
            )
            or 0
        )

        tokens_used = int(
            state.get(
                "tokens_used",
                prompt_tokens
                + completion_tokens,
            )
            or 0
        )

        estimated_cost = float(
            state.get(
                "estimated_cost",
                0.0,
            )
            or 0.0
        )

        latency_ms = int(
            state.get(
                "latency_ms",
                0,
            )
            or 0
        )

        action_taken = state.get(
            "action_taken"
        )

        ticket_id = state.get(
            "ticket_id"
        )

        is_compliant = bool(
            state.get(
                "is_compliant",
                False,
            )
        )

        status = str(
            state.get(
                "status",
                "",
            )
            or ""
        )

        # ----------------------------------------------------
        # TIMESTAMP
        # ----------------------------------------------------

        timestamp = datetime.now(
            timezone.utc
        )

        # ----------------------------------------------------
        # SOURCE NORMALIZATION
        # ----------------------------------------------------

        safe_sources = (
            self._normalize_sources(
                retrieved_sources
            )
        )

        # ----------------------------------------------------
        # AGENT TRAIL
        # ----------------------------------------------------

        audit_trail = list(
            state.get(
                "audit_trail",
                [],
            )
            or []
        )

        # ----------------------------------------------------
        # FINAL RECORD
        # ----------------------------------------------------

        return {
            "request_id": str(
                request_id
            ),

            "user_id": self._safe_string(
                state.get(
                    "user_id"
                )
            ),

            "query": query,

            "agents_run": agents_run,

            "retrieved_sources": safe_sources,

            "compliance_flags": compliance_flags,

            "confidence_score": round(
                confidence,
                4,
            ),

            "retrieval_status": state.get(
                "retrieval_status"
            ),

            "is_compliant": is_compliant,

            "compliance_reason": state.get(
                "compliance_reason",
                "",
            ),

            "model_used": model_used,

            "provider_used": provider_used,

            "prompt_tokens": prompt_tokens,

            "completion_tokens": completion_tokens,

            "tokens_used": tokens_used,

            "estimated_cost": round(
                estimated_cost,
                8,
            ),

            "latency_ms": latency_ms,

            "fallback_used": bool(
                state.get(
                    "fallback_used",
                    False,
                )
            ),

            "action_taken": action_taken,

            "ticket_id": (
                str(ticket_id)
                if ticket_id
                else None
            ),

            "status": status,

            "audit_trail": audit_trail,

            "timestamp": timestamp,
        }

    # ========================================================
    # LOG AGENT EVENT
    # ========================================================

    def log_agent_event(
        self,
        request_id: str,
        agent_name: str,
        status: str,
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        Create an individual agent-level audit event.

        Useful when you want to record each node separately.
        """

        event = {
            "request_id": request_id,
            "agent": agent_name,
            "status": status,
            "details": details or {},
            "timestamp": datetime.now(
                timezone.utc
            ),
        }

        logger.info(
            "Agent audit event: %s",
            self._json_safe(
                event
            ),
        )

        return event

    # ========================================================
    # PERSIST
    # ========================================================

    def _persist(
        self,
        record: dict[str, Any],
    ) -> None:
        """
        Persist an audit record.

        If a repository was supplied, attempt to use it.
        Otherwise, write a structured application log.

        This makes local development easier while still allowing
        PostgreSQL persistence in the application.
        """

        if self.repository is None:

            logger.info(
                "Audit record: %s",
                self._json_safe(
                    record
                ),
            )

            return

        try:

            repository = self.repository

            if hasattr(
                repository,
                "create_audit_log",
            ):

                repository.create_audit_log(
                    record
                )

            elif hasattr(
                repository,
                "create",
            ):

                repository.create(
                    record
                )

            elif hasattr(
                repository,
                "save",
            ):

                repository.save(
                    record
                )

            else:

                raise AttributeError(
                    "AuditRepository must implement "
                    "create_audit_log(), create(), or save()."
                )

        except Exception:

            # Audit logging should never crash the user's
            # actual RAG request.
            logger.exception(
                "Failed to persist audit record."
            )

    # ========================================================
    # DATABASE REPOSITORY LOADING
    # ========================================================

    @classmethod
    def from_repository(
        cls,
    ) -> "AuditLogger":
        """
        Create an AuditLogger using the project's
        AuditRepository.

        The import is lazy to prevent circular imports.
        """

        try:

            from app.db.repositories.audit_repository import (
                AuditRepository,
            )

            repository = AuditRepository()

            return cls(
                repository=repository
            )

        except Exception as exc:

            logger.warning(
                "Could not initialize AuditRepository: %s",
                exc,
            )

            return cls()

    # ========================================================
    # SERIALIZATION
    # ========================================================

    @staticmethod
    def _json_safe(
        value: Any,
    ) -> Any:
        """
        Convert objects into JSON-safe values.
        """

        if value is None:
            return None

        if isinstance(
            value,
            datetime,
        ):
            return value.isoformat()

        if isinstance(
            value,
            dict,
        ):
            return {
                str(key): AuditLogger._json_safe(
                    item
                )
                for key, item in value.items()
            }

        if isinstance(
            value,
            list,
        ):
            return [
                AuditLogger._json_safe(
                    item
                )
                for item in value
            ]

        if isinstance(
            value,
            tuple,
        ):
            return [
                AuditLogger._json_safe(
                    item
                )
                for item in value
            ]

        if isinstance(
            value,
            set,
        ):
            return [
                AuditLogger._json_safe(
                    item
                )
                for item in value
            ]

        if isinstance(
            value,
            (str, int, float, bool),
        ):
            return value

        return str(
            value
        )

    # ========================================================
    # SOURCE NORMALIZATION
    # ========================================================

    @staticmethod
    def _normalize_sources(
        sources: list[Any],
    ) -> list[str]:
        """
        Convert retrieved source objects into simple strings.

        Example:

            {
                "source": "contract.pdf",
                "page": 12,
                "chunk_id": "chunk_4"
            }

        becomes:

            "contract.pdf#page_12#chunk_4"
        """

        normalized: list[str] = []

        for source in sources:

            if isinstance(
                source,
                str,
            ):

                normalized.append(
                    source
                )

                continue

            if not isinstance(
                source,
                dict,
            ):

                normalized.append(
                    str(source)
                )

                continue

            source_name = str(
                source.get(
                    "source",
                    source.get(
                        "document_name",
                        "unknown",
                    ),
                )
            )

            page = source.get(
                "page"
            )

            chunk_id = source.get(
                "chunk_id"
            )

            parts = [
                source_name
            ]

            if page is not None:
                parts.append(
                    f"page_{page}"
                )

            if chunk_id:
                parts.append(
                    str(
                        chunk_id
                    )
                )

            normalized.append(
                "#".join(parts)
            )

        return list(
            dict.fromkeys(
                normalized
            )
        )

    # ========================================================
    # SAFE STRING
    # ========================================================

    @staticmethod
    def _safe_string(
        value: Any,
    ) -> str | None:
        """
        Convert a value to a safe string.
        """

        if value is None:
            return None

        return str(
            value
        )


# ============================================================
# SHARED LOGGER
# ============================================================

_audit_logger: AuditLogger | None = None


def get_audit_logger() -> AuditLogger:
    """
    Return the shared AuditLogger.

    The repository is initialized lazily.
    """

    global _audit_logger

    if _audit_logger is None:

        _audit_logger = (
            AuditLogger.from_repository()
        )

    return _audit_logger


# ============================================================
# CONVENIENCE FUNCTION
# ============================================================

def log_audit(
    state: dict[str, Any],
) -> dict[str, Any]:
    """
    Persist an AgentState audit record.

    Example:

        log_audit(final_state)
    """

    return (
        get_audit_logger()
        .log_request(
            state
        )
    )


# ============================================================
# AGENT EVENT FUNCTION
# ============================================================

def log_agent_event(
    request_id: str,
    agent_name: str,
    status: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Convenience function for individual agent events.
    """

    return (
        get_audit_logger()
        .log_agent_event(
            request_id=request_id,
            agent_name=agent_name,
            status=status,
            details=details,
        )
    )