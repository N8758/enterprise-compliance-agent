"""
Pydantic schemas for the enterprise RAG query API.

These schemas define:

- POST /query request
- POST /query response
- Retrieved source information
- Compliance information
- AI execution metadata
"""

from datetime import datetime
from typing import Any

from pydantic import (
    Field,
    field_validator,
)

from app.schemas.common import (
    APIBaseModel,
    AgentAuditEvent,
    SourceReference,
)


# ============================================================
# QUERY REQUEST
# ============================================================

class QueryRequest(APIBaseModel):
    """
    Request body for POST /query.

    Example:

        {
            "query": "What is the termination period?",
            "top_k": 5
        }
    """

    query: str = Field(
        ...,
        min_length=1,
        max_length=10_000,
        description="Enterprise document question.",
        examples=[
            "What is the termination period in the vendor contract?"
        ],
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of document chunks to retrieve.",
    )

    include_sources: bool = Field(
        default=True,
        description="Whether retrieved sources should be returned.",
    )

    include_metadata: bool = Field(
        default=True,
        description="Whether AI execution metadata should be returned.",
    )

    @field_validator(
        "query"
    )
    @classmethod
    def validate_query(
        cls,
        value: str,
    ) -> str:
        """
        Normalize and validate query text.
        """

        value = value.strip()

        if not value:
            raise ValueError(
                "Query cannot be empty."
            )

        return value


# ============================================================
# COMPLIANCE INFORMATION
# ============================================================

class ComplianceResult(APIBaseModel):
    """
    Compliance verification result.
    """

    is_compliant: bool = False

    flags: list[str] = Field(
        default_factory=list
    )

    reason: str | None = None

    risk_level: str | None = None


# ============================================================
# QUERY METRICS
# ============================================================

class QueryMetrics(APIBaseModel):
    """
    AI execution metrics returned for observability.
    """

    model: str | None = None

    provider: str | None = None

    tokens_used: int = Field(
        default=0,
        ge=0,
    )

    estimated_cost: float = Field(
        default=0.0,
        ge=0.0,
    )

    latency_ms: int = Field(
        default=0,
        ge=0,
    )

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )


# ============================================================
# QUERY RESPONSE
# ============================================================

class QueryResponse(APIBaseModel):
    """
    Response returned by POST /query.
    """

    success: bool = True

    request_id: str

    final_answer: str

    compliance_flags: list[str] = Field(
        default_factory=list
    )

    action_taken: str | None = None

    ticket_id: str | None = None

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )

    retrieval_status: str | None = None

    sources: list[SourceReference] = Field(
        default_factory=list
    )

    is_compliant: bool = False

    status: str = "completed"

    model: str | None = None

    provider: str | None = None

    tokens_used: int = Field(
        default=0,
        ge=0,
    )

    estimated_cost: float = Field(
        default=0.0,
        ge=0.0,
    )

    latency_ms: int = Field(
        default=0,
        ge=0,
    )


# ============================================================
# QUERY HISTORY ITEM
# ============================================================

class QueryHistoryItem(APIBaseModel):
    """
    Lightweight representation of a previous query.
    """

    request_id: str

    query: str

    final_answer: str | None = None

    compliance_flags: list[str] = Field(
        default_factory=list
    )

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )

    action_taken: str | None = None

    status: str | None = None

    created_at: datetime | None = None


# ============================================================
# QUERY SUMMARY
# ============================================================

class QuerySummary(APIBaseModel):
    """
    Summary information for dashboard/monitoring.
    """

    total_requests: int = Field(
        default=0,
        ge=0,
    )

    flagged_requests: int = Field(
        default=0,
        ge=0,
    )

    clean_requests: int = Field(
        default=0,
        ge=0,
    )

    flag_rate: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
    )

    average_confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )

    average_latency_ms: float = Field(
        default=0.0,
        ge=0.0,
    )

    total_tokens: int = Field(
        default=0,
        ge=0,
    )

    total_cost: float = Field(
        default=0.0,
        ge=0.0,
    )

    flags_by_type: dict[str, int] = Field(
        default_factory=dict
    )

    actions_by_type: dict[str, int] = Field(
        default_factory=dict
    )

    agents_by_execution: dict[str, int] = Field(
        default_factory=dict
    )


# ============================================================
# GRAPH QUERY STATE
# ============================================================

class QueryGraphMetadata(APIBaseModel):
    """
    Optional representation of LangGraph execution metadata.

    This is mainly useful when exposing graph execution
    information through an API or dashboard.
    """

    agents_run: list[str] = Field(
        default_factory=list
    )

    audit_trail: list[AgentAuditEvent] = Field(
        default_factory=list
    )

    retrieved_document_count: int = Field(
        default=0,
        ge=0,
    )