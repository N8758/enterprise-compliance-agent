"""
Pydantic schemas for compliance and human-review tickets.

Tickets are created when the Compliance Verifier detects
something that should not be automatically returned to the user.

Examples:
    PII_DETECTED
    HIGH_RISK_CLAUSE
    LOW_CONFIDENCE
    UNSUPPORTED_CLAIM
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
# CONSTANTS
# ============================================================

TICKET_STATUSES = {
    "OPEN",
    "IN_REVIEW",
    "RESOLVED",
    "REJECTED",
    "CANCELLED",
}

TICKET_PRIORITIES = {
    "LOW",
    "MEDIUM",
    "HIGH",
    "CRITICAL",
}

TICKET_ACTIONS = {
    "TICKET_RAISED",
    "ESCALATION_DRAFTED",
    "HUMAN_REVIEW",
}

COMPLIANCE_FLAGS = {
    "PII_DETECTED",
    "HIGH_RISK_CLAUSE",
    "LOW_CONFIDENCE",
    "UNSUPPORTED_CLAIM",
    "SENSITIVE_INFORMATION",
}


# ============================================================
# CREATE TICKET REQUEST
# ============================================================

class TicketCreateRequest(APIBaseModel):
    """
    Request for manually creating a compliance ticket.

    Usually the Action Agent creates tickets automatically,
    but this schema also supports manual ticket creation.
    """

    request_id: str | None = Field(
        default=None,
        max_length=100,
    )

    query: str = Field(
        ...,
        min_length=1,
        max_length=10_000,
        description="Original enterprise query.",
    )

    compliance_flags: list[str] = Field(
        default_factory=list,
        description="Compliance flags that caused escalation.",
    )

    confidence_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )

    priority: str | None = None

    source_documents: list[str] = Field(
        default_factory=list,
    )

    description: str | None = Field(
        default=None,
        max_length=10_000,
    )

    @field_validator(
        "query"
    )
    @classmethod
    def validate_query(
        cls,
        value: str,
    ) -> str:

        value = value.strip()

        if not value:
            raise ValueError(
                "Query cannot be empty."
            )

        return value

    @field_validator(
        "compliance_flags"
    )
    @classmethod
    def validate_flags(
        cls,
        value: list[str],
    ) -> list[str]:
        """
        Normalize compliance flags.

        Unknown flags are allowed so that new governance
        rules can be added without breaking the API.
        """

        cleaned = []

        for flag in value:

            flag = str(
                flag
            ).strip().upper()

            if flag:
                cleaned.append(
                    flag
                )

        return list(
            dict.fromkeys(
                cleaned
            )
        )

    @field_validator(
        "priority"
    )
    @classmethod
    def validate_priority(
        cls,
        value: str | None,
    ) -> str | None:

        if value is None:
            return None

        value = value.strip().upper()

        if value not in TICKET_PRIORITIES:
            raise ValueError(
                "Invalid ticket priority."
            )

        return value


# ============================================================
# TICKET RESPONSE
# ============================================================

class TicketResponse(APIBaseModel):
    """
    Ticket returned by the API.
    """

    ticket_id: str

    request_id: str

    user_id: str | None = None

    title: str

    description: str | None = None

    compliance_flags: list[str] = Field(
        default_factory=list
    )

    confidence_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )

    priority: str = "MEDIUM"

    status: str = "OPEN"

    assigned_to: str | None = None

    resolution_note: str | None = None

    created_at: datetime | None = None

    updated_at: datetime | None = None

    resolved_at: datetime | None = None

    @field_validator(
        "priority"
    )
    @classmethod
    def validate_response_priority(
        cls,
        value: str,
    ) -> str:

        value = value.strip().upper()

        if value not in TICKET_PRIORITIES:
            raise ValueError(
                "Invalid ticket priority."
            )

        return value

    @field_validator(
        "status"
    )
    @classmethod
    def validate_response_status(
        cls,
        value: str,
    ) -> str:

        value = value.strip().upper()

        if value not in TICKET_STATUSES:
            raise ValueError(
                "Invalid ticket status."
            )

        return value


# ============================================================
# TICKET LIST RESPONSE
# ============================================================

class TicketListResponse(
    PaginatedResponse
):
    """
    Paginated compliance-ticket response.
    """

    items: list[TicketResponse] = Field(
        default_factory=list
    )


# ============================================================
# TICKET STATUS UPDATE
# ============================================================

class TicketStatusUpdate(
    APIBaseModel
):
    """
    Update ticket status.
    """

    status: str

    resolution_note: str | None = Field(
        default=None,
        max_length=10_000,
    )

    @field_validator(
        "status"
    )
    @classmethod
    def validate_status(
        cls,
        value: str,
    ) -> str:

        value = value.strip().upper()

        if value not in TICKET_STATUSES:
            raise ValueError(
                "Invalid ticket status."
            )

        return value


# ============================================================
# TICKET ASSIGNMENT
# ============================================================

class TicketAssignmentRequest(
    APIBaseModel
):
    """
    Assign a ticket to a human compliance reviewer.
    """

    assigned_to: str = Field(
        ...,
        min_length=1,
        max_length=200,
    )

    @field_validator(
        "assigned_to"
    )
    @classmethod
    def validate_assignee(
        cls,
        value: str,
    ) -> str:

        value = value.strip()

        if not value:
            raise ValueError(
                "Assigned user is required."
            )

        return value


# ============================================================
# TICKET SUMMARY
# ============================================================

class TicketSummaryResponse(
    APIBaseModel
):
    """
    Ticket statistics for the dashboard.
    """

    total_tickets: int = Field(
        default=0,
        ge=0,
    )

    open_tickets: int = Field(
        default=0,
        ge=0,
    )

    in_review_tickets: int = Field(
        default=0,
        ge=0,
    )

    resolved_tickets: int = Field(
        default=0,
        ge=0,
    )

    rejected_tickets: int = Field(
        default=0,
        ge=0,
    )

    critical_tickets: int = Field(
        default=0,
        ge=0,
    )

    status_counts: dict[str, int] = Field(
        default_factory=dict
    )

    priority_counts: dict[str, int] = Field(
        default_factory=dict
    )

    flags: dict[str, int] = Field(
        default_factory=dict
    )


# ============================================================
# ESCALATION RESPONSE
# ============================================================

class EscalationResponse(
    APIBaseModel
):
    """
    Response representing an escalation generated by
    the Action Agent.
    """

    success: bool = True

    ticket_id: str | None = None

    action_taken: str

    escalation_required: bool = True

    subject: str

    body: str

    recipient: str | None = None

    created_at: datetime | None = None


# ============================================================
# TICKET FILTER
# ============================================================

class TicketFilter(
    APIBaseModel
):
    """
    Filters for ticket dashboard/API.
    """

    status: str | None = None

    priority: str | None = None

    assigned_to: str | None = None

    compliance_flag: str | None = None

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

        if value not in TICKET_STATUSES:
            raise ValueError(
                "Invalid ticket status."
            )

        return value

    @field_validator(
        "priority"
    )
    @classmethod
    def validate_filter_priority(
        cls,
        value: str | None,
    ) -> str | None:

        if value is None:
            return None

        value = value.strip().upper()

        if value not in TICKET_PRIORITIES:
            raise ValueError(
                "Invalid ticket priority."
            )

        return value