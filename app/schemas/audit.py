"""
Pydantic schemas for AI governance and audit logging.

Every enterprise query should produce an audit record containing:

- Request ID
- User
- Query
- Agents executed
- Retrieved sources
- Compliance flags
- Confidence
- Model
- Token usage
- Cost
- Latency
- Action taken

This is the governance layer of the project.
"""

from datetime import datetime
from typing import Any

from pydantic import (
    Field,
    field_validator,
)

from app.schemas.common import (
    APIBaseModel,
    PaginatedResponse,
)


# ============================================================
# AUDIT STATUS
# ============================================================

AUDIT_STATUSES = {
    "SUCCESS",
    "FLAGGED",
    "FAILED",
    "HUMAN_REVIEW",
}


# ============================================================
# ACTION TYPES
# ============================================================

AUDIT_ACTIONS = {
    "NONE",
    "TICKET_RAISED",
    "ESCALATION_DRAFTED",
    "HUMAN_REVIEW",
}


# ============================================================
# AUDIT LOG RESPONSE
# ============================================================

class AuditLogResponse(APIBaseModel):
    """
    Complete audit-log record.
    """

    request_id: str

    user_id: str | None = None

    query: str

    agents_run: list[str] = Field(
        default_factory=list
    )

    retrieved_sources: list[str] = Field(
        default_factory=list
    )

    compliance_flags: list[str] = Field(
        default_factory=list
    )

    confidence_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )

    model_used: str | None = None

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

    action_taken: str = "NONE"

    status: str = "SUCCESS"

    created_at: datetime | None = None

    metadata: dict[str, Any] = Field(
        default_factory=dict
    )

    @field_validator(
        "status"
    )
    @classmethod
    def validate_status(
        cls,
        value: str,
    ) -> str:
        """
        Validate audit status.
        """

        value = value.strip().upper()

        if value not in AUDIT_STATUSES:
            raise ValueError(
                "Invalid audit status."
            )

        return value

    @field_validator(
        "action_taken"
    )
    @classmethod
    def validate_action(
        cls,
        value: str,
    ) -> str:
        """
        Validate audit action.
        """

        value = value.strip().upper()

        if value not in AUDIT_ACTIONS:
            raise ValueError(
                "Invalid audit action."
            )

        return value


# ============================================================
# AUDIT LIST RESPONSE
# ============================================================

class AuditLogListResponse(
    PaginatedResponse
):
    """
    Paginated audit-log response.
    """

    items: list[AuditLogResponse] = Field(
        default_factory=list
    )


# ============================================================
# AUDIT FILTER
# ============================================================

class AuditLogFilter(APIBaseModel):
    """
    Filters for audit-log queries.
    """

    user_id: str | None = None

    status: str | None = None

    compliance_flag: str | None = None

    action_taken: str | None = None

    model_used: str | None = None

    start_date: datetime | None = None

    end_date: datetime | None = None

    page: int = Field(
        default=1,
        ge=1,
    )

    page_size: int = Field(
        default=20,
        ge=1,
        le=100,
    )

    @field_validator(
        "status"
    )
    @classmethod
    def validate_filter_status(
        cls,
        value: str | None,
    ) -> str | None:

        if value is None:
            return None

        value = value.strip().upper()

        if value not in AUDIT_STATUSES:
            raise ValueError(
                "Invalid audit status."
            )

        return value

    @field_validator(
        "action_taken"
    )
    @classmethod
    def validate_filter_action(
        cls,
        value: str | None,
    ) -> str | None:

        if value is None:
            return None

        value = value.strip().upper()

        if value not in AUDIT_ACTIONS:
            raise ValueError(
                "Invalid audit action."
            )

        return value


# ============================================================
# AUDIT SUMMARY
# ============================================================

class AuditSummaryResponse(
    APIBaseModel
):
    """
    Governance dashboard summary.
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

    failed_requests: int = Field(
        default=0,
        ge=0,
    )

    human_review_requests: int = Field(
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

    models: dict[str, int] = Field(
        default_factory=dict
    )


# ============================================================
# COST SUMMARY
# ============================================================

class CostSummaryResponse(
    APIBaseModel
):
    """
    LLM cost and token monitoring.
    """

    days: int = Field(
        default=7,
        ge=1,
    )

    request_count: int = Field(
        default=0,
        ge=0,
    )

    total_cost: float = Field(
        default=0.0,
        ge=0.0,
    )

    average_cost: float = Field(
        default=0.0,
        ge=0.0,
    )

    total_tokens: int = Field(
        default=0,
        ge=0,
    )

    average_tokens: float = Field(
        default=0.0,
        ge=0.0,
    )

    average_latency_ms: float = Field(
        default=0.0,
        ge=0.0,
    )

    models: dict[str, int] = Field(
        default_factory=dict
    )


# ============================================================
# FLAG SUMMARY
# ============================================================

class FlagSummaryResponse(
    APIBaseModel
):
    """
    Compliance flag statistics.
    """

    days: int = Field(
        default=7,
        ge=1,
    )

    flags: dict[str, int] = Field(
        default_factory=dict
    )

    total_flag_events: int = Field(
        default=0,
        ge=0,
    )


# ============================================================
# AGENT PERFORMANCE
# ============================================================

class AgentPerformanceResponse(
    APIBaseModel
):
    """
    Agent execution statistics.
    """

    days: int = Field(
        default=7,
        ge=1,
    )

    agents: dict[str, int] = Field(
        default_factory=dict
    )

    total_agent_executions: int = Field(
        default=0,
        ge=0,
    )


# ============================================================
# AUDIT CREATE REQUEST
# ============================================================

class AuditLogCreate(APIBaseModel):
    """
    Internal schema used when creating an audit record.

    This is normally created by the application rather than
    directly by the frontend.
    """

    request_id: str

    user_id: str | None = None

    query: str

    agents_run: list[str] = Field(
        default_factory=list
    )

    retrieved_sources: list[str] = Field(
        default_factory=list
    )

    compliance_flags: list[str] = Field(
        default_factory=list
    )

    confidence_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )

    model_used: str | None = None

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

    action_taken: str = "NONE"

    status: str = "SUCCESS"

    metadata: dict[str, Any] = Field(
        default_factory=dict
    )

    @field_validator(
        "status"
    )
    @classmethod
    def validate_create_status(
        cls,
        value: str,
    ) -> str:

        value = value.strip().upper()

        if value not in AUDIT_STATUSES:
            raise ValueError(
                "Invalid audit status."
            )

        return value

    @field_validator(
        "action_taken"
    )
    @classmethod
    def validate_create_action(
        cls,
        value: str,
    ) -> str:

        value = value.strip().upper()

        if value not in AUDIT_ACTIONS:
            raise ValueError(
                "Invalid audit action."
            )

        return value