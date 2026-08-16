"""
Compliance ticket API routes.

Endpoints:

POST   /tickets
GET    /tickets
GET    /tickets/summary
GET    /tickets/{ticket_id}
PATCH  /tickets/{ticket_id}/status
PATCH  /tickets/{ticket_id}/assign
"""

from typing import Any

from fastapi import (
    APIRouter,
    Body,
    Depends,
    HTTPException,
    Path,
    Query,
    status,
)

from app.auth.dependencies import require_permission

from app.schemas.ticket import (
    TicketCreateRequest,
    TicketResponse,
    TicketListResponse,
    TicketStatusUpdate,
    TicketAssignmentRequest,
    TicketSummaryResponse,
)

from app.services.ticket_service import get_ticket_service


router = APIRouter(
    prefix="/tickets",
    tags=["Compliance Tickets"],
)


# ============================================================
# CREATE TICKET
# ============================================================

@router.post(
    "",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket(
    payload: dict[str, Any] = Body(...),
    current_user=Depends(
        require_permission("ticket:create")
    ),
):
    """
    Create a compliance ticket.

    The frontend may send slightly different field names.
    This endpoint normalizes them before passing the data
    to TicketCreateRequest/service.

    Supported aliases include:

        query
        title
        description
        reason
        issue
        ticket_type

    This prevents unnecessary 422 errors caused by frontend
    field-name differences.
    """

    service = get_ticket_service()

    # --------------------------------------------------------
    # Validate body
    # --------------------------------------------------------

    if not isinstance(payload, dict):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Request body must be a JSON object.",
        )

    # --------------------------------------------------------
    # Normalize query
    # --------------------------------------------------------

    query = (
        payload.get("query")
        or payload.get("description")
        or payload.get("reason")
        or payload.get("issue")
        or payload.get("title")
        or payload.get("ticket_type")
        or ""
    )

    if not isinstance(query, str):
        query = str(query)

    query = query.strip()

    if not query:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=[
                {
                    "type": "missing",
                    "loc": ["body", "query"],
                    "msg": (
                        "A query, description, reason, "
                        "issue, or title is required."
                    ),
                }
            ],
        )

    # --------------------------------------------------------
    # Request ID
    # --------------------------------------------------------

    request_id = payload.get("request_id")

    if request_id is not None:
        request_id = str(request_id).strip()

    # --------------------------------------------------------
    # Compliance flags
    # --------------------------------------------------------

    compliance_flags = (
        payload.get("compliance_flags")
        or payload.get("flags")
        or payload.get("complianceFlags")
        or []
    )

    if isinstance(compliance_flags, str):
        compliance_flags = [
            item.strip()
            for item in compliance_flags.split(",")
            if item.strip()
        ]

    if not isinstance(compliance_flags, list):
        compliance_flags = [str(compliance_flags)]

    compliance_flags = [
        str(flag).strip().upper()
        for flag in compliance_flags
        if str(flag).strip()
    ]

    # Remove duplicates while preserving order.
    compliance_flags = list(
        dict.fromkeys(compliance_flags)
    )

    # --------------------------------------------------------
    # Confidence
    # --------------------------------------------------------

    confidence_score = (
        payload.get("confidence_score")
        if payload.get("confidence_score") is not None
        else payload.get("confidence")
    )

    if confidence_score is None:
        confidence_score = 0.0

    try:
        confidence_score = float(
            confidence_score
        )
    except (
        TypeError,
        ValueError,
    ):
        confidence_score = 0.0

    confidence_score = max(
        0.0,
        min(
            1.0,
            confidence_score,
        ),
    )

    # --------------------------------------------------------
    # Priority
    # --------------------------------------------------------

    priority = (
        payload.get("priority")
        or payload.get("severity")
        or "MEDIUM"
    )

    priority = str(
        priority
    ).strip().upper()

    allowed_priorities = {
        "LOW",
        "MEDIUM",
        "HIGH",
        "CRITICAL",
    }

    if priority not in allowed_priorities:
        priority = "MEDIUM"

    # --------------------------------------------------------
    # Source documents
    # --------------------------------------------------------

    source_documents = (
        payload.get("source_documents")
        or payload.get("sourceDocuments")
        or payload.get("documents")
        or []
    )

    if isinstance(source_documents, str):
        source_documents = [
            source_documents
        ]

    if not isinstance(
        source_documents,
        list,
    ):
        source_documents = [
            str(source_documents)
        ]

    source_documents = [
        str(document)
        for document in source_documents
        if document is not None
    ]

    # --------------------------------------------------------
    # Description
    # --------------------------------------------------------

    description = (
        payload.get("description")
        or payload.get("reason")
        or payload.get("issue")
        or payload.get("title")
    )

    if description is not None:
        description = str(
            description
        ).strip()

    # --------------------------------------------------------
    # Build validated schema
    #
    # We construct TicketCreateRequest ourselves so that
    # frontend aliases do not cause FastAPI to return 422.
    # --------------------------------------------------------

    try:

        request = TicketCreateRequest(
            request_id=request_id,
            query=query,
            compliance_flags=compliance_flags,
            confidence_score=confidence_score,
            priority=priority,
            source_documents=source_documents,
            description=description,
        )

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    # --------------------------------------------------------
    # Current user
    # --------------------------------------------------------

    user_id = _get_user_id(
        current_user
    )

    # --------------------------------------------------------
    # Create ticket
    # --------------------------------------------------------

    try:

        result = service.create_ticket(
            request_id=request.request_id,
            query=request.query,
            compliance_flags=request.compliance_flags,
            confidence_score=request.confidence_score,
            user_id=(
                str(user_id)
                if user_id is not None
                else None
            ),
            source_documents=request.source_documents,
            description=request.description,
            priority=request.priority,
        )

        if result is None:

            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Ticket could not be created.",
            )

        return TicketResponse(
            **_ticket_to_dict(result)
        )

    except HTTPException:
        raise

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to create compliance ticket: "
                f"{exc}"
            ),
        ) from exc


# ============================================================
# LIST TICKETS
# ============================================================

@router.get(
    "",
    response_model=TicketListResponse,
)
def list_tickets(
    page: int = Query(
        1,
        ge=1,
    ),
    page_size: int = Query(
        20,
        ge=1,
        le=100,
    ),
    ticket_status: str | None = Query(
        None,
        alias="status",
    ),
    priority: str | None = Query(
        None
    ),
    assigned_to: str | None = Query(
        None
    ),
    compliance_flag: str | None = Query(
        None
    ),
    current_user=Depends(
        require_permission("ticket:read")
    ),
):
    """
    Return paginated compliance tickets.
    """

    service = get_ticket_service()

    try:

        result = service.list_tickets(
            page=page,
            page_size=page_size,
            status=ticket_status,
            priority=priority,
            assigned_to=assigned_to,
            compliance_flag=compliance_flag,
        )

        return _build_ticket_list_response(
            result
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to retrieve compliance tickets: "
                f"{exc}"
            ),
        ) from exc


# ============================================================
# SUMMARY
#
# IMPORTANT:
# This route MUST remain BEFORE /{ticket_id}.
# ============================================================

@router.get(
    "/summary",
    response_model=TicketSummaryResponse,
)
def ticket_summary(
    current_user=Depends(
        require_permission("ticket:read")
    ),
):
    """
    Return ticket dashboard statistics.
    """

    service = get_ticket_service()

    try:

        result = service.get_summary()

        data = _to_dict(
            result
        )

        return TicketSummaryResponse(
            total_tickets=_safe_int(
                data.get(
                    "total_tickets",
                    0,
                )
            ),
            open_tickets=_safe_int(
                data.get(
                    "open_tickets",
                    0,
                )
            ),
            in_review_tickets=_safe_int(
                data.get(
                    "in_review_tickets",
                    0,
                )
            ),
            resolved_tickets=_safe_int(
                data.get(
                    "resolved_tickets",
                    0,
                )
            ),
            rejected_tickets=_safe_int(
                data.get(
                    "rejected_tickets",
                    0,
                )
            ),
            critical_tickets=_safe_int(
                data.get(
                    "critical_tickets",
                    0,
                )
            ),
            status_counts=(
                data.get(
                    "status_counts",
                    {},
                )
                or {}
            ),
            priority_counts=(
                data.get(
                    "priority_counts",
                    {},
                )
                or {}
            ),
            flags=(
                data.get(
                    "flags",
                    {},
                )
                or {}
            ),
        )

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to generate ticket summary: "
                f"{exc}"
            ),
        ) from exc


# ============================================================
# GET SINGLE TICKET
# ============================================================

@router.get(
    "/{ticket_id}",
    response_model=TicketResponse,
)
def get_ticket(
    ticket_id: str = Path(
        ...,
        min_length=1,
        max_length=100,
    ),
    current_user=Depends(
        require_permission("ticket:read")
    ),
):
    """
    Retrieve a single ticket.
    """

    service = get_ticket_service()

    try:

        result = service.get_ticket(
            ticket_id
        )

        if result is None:

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ticket not found.",
            )

        return TicketResponse(
            **_ticket_to_dict(result)
        )

    except HTTPException:
        raise

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to retrieve ticket: "
                f"{exc}"
            ),
        ) from exc


# ============================================================
# UPDATE STATUS
# ============================================================

@router.patch(
    "/{ticket_id}/status",
    response_model=TicketResponse,
)
def update_ticket_status(
    request: TicketStatusUpdate,
    ticket_id: str = Path(
        ...,
        min_length=1,
        max_length=100,
    ),
    current_user=Depends(
        require_permission("ticket:update")
    ),
):
    """
    Update ticket status.
    """

    service = get_ticket_service()

    user_id = _get_user_id(
        current_user
    )

    try:

        result = service.update_status(
            ticket_id=ticket_id,
            status=request.status,
            resolution_note=request.resolution_note,
            updated_by=(
                str(user_id)
                if user_id is not None
                else None
            ),
        )

        if result is None:

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ticket not found.",
            )

        return TicketResponse(
            **_ticket_to_dict(result)
        )

    except HTTPException:
        raise

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to update ticket status: "
                f"{exc}"
            ),
        ) from exc


# ============================================================
# ASSIGN TICKET
# ============================================================

@router.patch(
    "/{ticket_id}/assign",
    response_model=TicketResponse,
)
def assign_ticket(
    request: TicketAssignmentRequest,
    ticket_id: str = Path(
        ...,
        min_length=1,
        max_length=100,
    ),
    current_user=Depends(
        require_permission("ticket:assign")
    ),
):
    """
    Assign a ticket to a reviewer.
    """

    service = get_ticket_service()

    user_id = _get_user_id(
        current_user
    )

    try:

        result = service.assign_ticket(
            ticket_id=ticket_id,
            assigned_to=request.assigned_to,
            assigned_by=(
                str(user_id)
                if user_id is not None
                else None
            ),
        )

        if result is None:

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ticket not found.",
            )

        return TicketResponse(
            **_ticket_to_dict(result)
        )

    except HTTPException:
        raise

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to assign ticket: "
                f"{exc}"
            ),
        ) from exc


# ============================================================
# TICKET NORMALIZATION
# ============================================================

def _ticket_to_dict(
    ticket,
) -> dict[str, Any]:
    """
    Convert SQLAlchemy/service ticket objects into the
    response structure expected by the frontend.
    """

    data = _to_dict(
        ticket
    )

    ticket_id = data.get(
        "ticket_id",
        data.get(
            "id",
            "",
        ),
    )

    request_id = data.get(
        "request_id",
        "",
    )

    # Support both resolution_note and resolution_notes.
    resolution_note = data.get(
        "resolution_note"
    )

    if resolution_note is None:
        resolution_note = data.get(
            "resolution_notes"
        )

    # Support user_id and uploaded_by/created_by style fields.
    user_id = data.get(
        "user_id"
    )

    if user_id is None:
        user_id = data.get(
            "created_by"
        )

    return {
        "ticket_id": str(
            ticket_id
        ),

        "request_id": str(
            request_id
        ),

        "user_id": (
            str(user_id)
            if user_id is not None
            else None
        ),

        "title": str(
            data.get(
                "title",
                data.get(
                    "ticket_type",
                    "Compliance Review Required",
                ),
            )
        ),

        "description": (
            data.get(
                "description"
            )
            or data.get(
                "reason"
            )
        ),

        "compliance_flags": [
            str(flag).upper()
            for flag in (
                data.get(
                    "compliance_flags",
                    [],
                )
                or []
            )
        ],

        "confidence_score": _normalize_confidence(
            data.get(
                "confidence_score",
                data.get(
                    "confidence",
                    0.0,
                ),
            )
        ),

        "priority": str(
            data.get(
                "priority",
                "MEDIUM",
            )
        ).upper(),

        "status": str(
            data.get(
                "status",
                "OPEN",
            )
        ).upper(),

        "assigned_to": (
            str(
                data["assigned_to"]
            )
            if data.get(
                "assigned_to"
            ) is not None
            else None
        ),

        "resolution_note": resolution_note,

        "created_at": data.get(
            "created_at"
        ),

        "updated_at": data.get(
            "updated_at"
        ),

        "resolved_at": data.get(
            "resolved_at"
        ),
    }


# ============================================================
# LIST RESPONSE
# ============================================================

def _build_ticket_list_response(
    result,
) -> TicketListResponse:
    """
    Normalize service pagination output.
    """

    data = _to_dict(
        result
    )

    items = (
        data.get("items")
        or data.get("tickets")
        or data.get("data")
        or []
    )

    ticket_items = [
        TicketResponse(
            **_ticket_to_dict(item)
        )
        for item in items
    ]

    page = _safe_int(
        data.get(
            "page",
            1,
        )
    )

    page_size = _safe_int(
        data.get(
            "page_size",
            20,
        )
    )

    total = _safe_int(
        data.get(
            "total",
            len(ticket_items),
        )
    )

    if page_size > 0:

        calculated_pages = (
            total + page_size - 1
        ) // page_size

    else:

        calculated_pages = 0

    total_pages = _safe_int(
        data.get(
            "total_pages",
            calculated_pages,
        )
    )

    return TicketListResponse(
        items=ticket_items,
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
    )


# ============================================================
# OBJECT → DICT
# ============================================================

def _to_dict(
    value,
) -> dict[str, Any]:
    """
    Safely convert dictionaries, Pydantic models and
    SQLAlchemy objects to dictionaries.
    """

    if value is None:
        return {}

    if isinstance(
        value,
        dict,
    ):
        return value

    # Pydantic v2
    if hasattr(
        value,
        "model_dump",
    ):
        try:

            result = value.model_dump()

            if isinstance(
                result,
                dict,
            ):
                return result

        except Exception:
            pass

    # Pydantic v1
    if hasattr(
        value,
        "dict",
    ):
        try:

            result = value.dict()

            if isinstance(
                result,
                dict,
            ):
                return result

        except Exception:
            pass

    # Custom service object
    if hasattr(
        value,
        "to_dict",
    ):
        try:

            result = value.to_dict()

            if isinstance(
                result,
                dict,
            ):
                return result

        except Exception:
            pass

    # SQLAlchemy object
    if hasattr(
        value,
        "__dict__",
    ):

        return {
            key: val
            for key, val in value.__dict__.items()
            if not key.startswith("_")
        }

    return {}


# ============================================================
# CURRENT USER ID
# ============================================================

def _get_user_id(
    user,
):
    """
    Safely extract authenticated user ID.
    """

    if user is None:
        return None

    if isinstance(
        user,
        dict,
    ):

        return user.get(
            "id",
            user.get(
                "user_id"
            ),
        )

    return getattr(
        user,
        "id",
        getattr(
            user,
            "user_id",
            None,
        ),
    )


# ============================================================
# SAFE INTEGER
# ============================================================

def _safe_int(
    value,
) -> int:
    """
    Safely convert a value to int.
    """

    try:

        return int(
            value or 0
        )

    except (
        TypeError,
        ValueError,
    ):

        return 0


# ============================================================
# NORMALIZE CONFIDENCE
# ============================================================

def _normalize_confidence(
    value,
) -> float:
    """
    Normalize confidence to 0.0 - 1.0.
    """

    try:

        value = float(
            value or 0.0
        )

    except (
        TypeError,
        ValueError,
    ):

        value = 0.0

    return max(
        0.0,
        min(
            1.0,
            value,
        ),
    )