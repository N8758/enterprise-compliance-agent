"""
Common Pydantic schemas shared across the application.
"""

from datetime import datetime
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)


# ============================================================
# BASE SCHEMA
# ============================================================

class APIBaseModel(BaseModel):
    """
    Base Pydantic model for API schemas.
    """

    model_config = ConfigDict(
        from_attributes=True,
        extra="ignore",
    )


# ============================================================
# API RESPONSE
# ============================================================

class APIResponse(APIBaseModel):
    """
    Generic API response.
    """

    success: bool = True

    message: str = ""


# ============================================================
# PAGINATION
# ============================================================

class PaginationParams(APIBaseModel):
    """
    Common pagination parameters.
    """

    page: int = Field(
        default=1,
        ge=1,
        description="Page number.",
    )

    page_size: int = Field(
        default=20,
        ge=1,
        le=100,
        description="Number of records per page.",
    )


class PaginationResponse(APIBaseModel):
    """
    Common pagination response.
    """

    page: int = 1

    page_size: int = 20

    total: int = 0

    total_pages: int = 0


# ============================================================
# PAGINATED RESPONSE
# ============================================================

class PaginatedResponse(
    PaginationResponse
):
    """
    Generic paginated response.

    Items are intentionally flexible because this base schema
    is reused by documents, tickets, audit logs, etc.
    """

    items: list[Any] = Field(
        default_factory=list
    )


# ============================================================
# ERROR RESPONSE
# ============================================================

class ErrorResponse(APIBaseModel):
    """
    Standard API error response.
    """

    success: bool = False

    message: str

    detail: str | None = None

    error_code: str | None = None


# ============================================================
# HEALTH RESPONSE
# ============================================================

class HealthResponse(APIBaseModel):
    """
    Health-check response.
    """

    status: str

    service: str

    version: str | None = None

    database: str | None = None

    vector_store: str | None = None

    timestamp: datetime | None = None


# ============================================================
# SOURCE REFERENCE
# ============================================================

class SourceReference(APIBaseModel):
    """
    Reference to a retrieved document chunk.

    Example:

        {
            "document_name": "leave_policy.pdf",
            "chunk_id": "abc_chunk_4",
            "page": 4,
            "score": 0.86
        }
    """

    document_id: str | None = None

    document_name: str | None = None

    chunk_id: str | None = None

    source: str | None = None

    page: int | None = Field(
        default=None,
        ge=1,
    )

    score: float | None = Field(
        default=None,
        ge=0.0,
        le=1.0,
    )


# ============================================================
# AUDIT EVENT
# ============================================================

class AgentAuditEvent(APIBaseModel):
    """
    Individual agent execution event.
    """

    agent: str

    status: str

    details: dict[str, Any] = Field(
        default_factory=dict
    )

    timestamp: datetime | None = None