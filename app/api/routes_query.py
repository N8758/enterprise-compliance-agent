"""
Enterprise RAG query API.

Endpoint:

POST /query

Flow:

User
 ↓
JWT authentication
 ↓
RBAC permission check
 ↓
QueryRequest validation
 ↓
QueryService
 ↓
LangGraph
 ↓
FAISS retrieval
 ↓
Gemini/Groq generation
 ↓
Compliance verifier
 ↓
Action agent
 ↓
Audit log
 ↓
QueryResponse
"""

import uuid
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)

from app.auth.dependencies import (
    get_current_user,
    require_permission,
)

from app.schemas.query import (
    QueryRequest,
    QueryResponse,
)

from app.schemas.common import (
    SourceReference,
)

from app.services.query_service import (
    get_query_service,
)


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/query",
    tags=["Enterprise RAG"],
)


# ============================================================
# MAIN QUERY ENDPOINT
# ============================================================

@router.post(
    "",
    response_model=QueryResponse,
)
def execute_query(
    request: QueryRequest,
    current_user=Depends(
        require_permission(
            "query:execute"
        )
    ),
):
    """
    Execute an enterprise document question.

    The query is processed by the LangGraph pipeline:

        retrieval
            ↓
        generation
            ↓
        verification
            ↓
        conditional action/finalization

    The request is also recorded in the governance/audit layer.
    """

    # --------------------------------------------------------
    # Request ID
    # --------------------------------------------------------

    request_id = str(
        uuid.uuid4()
    )

    # --------------------------------------------------------
    # User ID
    # --------------------------------------------------------

    user_id = _get_user_id(
        current_user
    )

    # --------------------------------------------------------
    # Query service
    # --------------------------------------------------------

    query_service = (
        get_query_service()
    )

    try:

        # ----------------------------------------------------
        # Execute complete RAG + LangGraph workflow.
        # ----------------------------------------------------

        result = (
            query_service.execute_query(
                query=request.query,
                top_k=request.top_k,
                user_id=(
                    str(user_id)
                    if user_id
                    else None
                ),
                request_id=request_id,
            )
        )

        # ----------------------------------------------------
        # Normalize result.
        # ----------------------------------------------------

        return _build_query_response(
            result=result,
            request=request,
            request_id=request_id,
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except PermissionError as exc:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc

    except Exception as exc:

        # Do not expose internal exception details
        # to the frontend in production.

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "The enterprise query could not be processed."
            ),
        ) from exc


# ============================================================
# ALTERNATIVE / ASK ENDPOINT
# ============================================================

@router.post(
    "/ask",
    response_model=QueryResponse,
    include_in_schema=False,
)
def ask_query(
    request: QueryRequest,
    current_user=Depends(
        require_permission(
            "query:execute"
        )
    ),
):
    """
    Internal alias for POST /query.

    Keeps the API flexible without exposing a second public
    OpenAPI endpoint.
    """

    request_id = str(
        uuid.uuid4()
    )

    user_id = _get_user_id(
        current_user
    )

    query_service = (
        get_query_service()
    )

    try:

        result = (
            query_service.execute_query(
                query=request.query,
                top_k=request.top_k,
                user_id=(
                    str(user_id)
                    if user_id
                    else None
                ),
                request_id=request_id,
            )
        )

        return _build_query_response(
            result=result,
            request=request,
            request_id=request_id,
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
                "The enterprise query could not be processed."
            ),
        ) from exc


# ============================================================
# RESPONSE BUILDER
# ============================================================

def _build_query_response(
    result: Any,
    request: QueryRequest,
    request_id: str,
) -> QueryResponse:
    """
    Convert QueryService/LangGraph output into QueryResponse.

    Supports both dictionaries and object-based results.
    """

    data = _to_dict(
        result
    )

    # --------------------------------------------------------
    # Final answer
    # --------------------------------------------------------

    final_answer = (
        data.get(
            "final_answer"
        )
        or data.get(
            "answer"
        )
        or data.get(
            "draft_answer"
        )
        or ""
    )

    # --------------------------------------------------------
    # Compliance flags
    # --------------------------------------------------------

    compliance_flags = (
        data.get(
            "compliance_flags"
        )
        or data.get(
            "flags"
        )
        or []
    )

    if not isinstance(
        compliance_flags,
        list,
    ):

        compliance_flags = [
            str(
                compliance_flags
            )
        ]

    # --------------------------------------------------------
    # Sources
    # --------------------------------------------------------

    sources = []

    if request.include_sources:

        raw_sources = (
            data.get(
                "sources"
            )
            or data.get(
                "retrieved_docs"
            )
            or data.get(
                "retrieved_sources"
            )
            or []
        )

        sources = _build_sources(
            raw_sources
        )

    # --------------------------------------------------------
    # Confidence
    # --------------------------------------------------------

    confidence = _safe_float(
        data.get(
            "confidence",
            data.get(
                "confidence_score",
                0.0,
            ),
        )
    )

    confidence = max(
        0.0,
        min(
            1.0,
            confidence,
        ),
    )

    # --------------------------------------------------------
    # Action
    # --------------------------------------------------------

    action_taken = (
        data.get(
            "action_taken"
        )
        or "none"
    )

    # --------------------------------------------------------
    # Status
    # --------------------------------------------------------

    status_value = (
        data.get(
            "status"
        )
        or "completed"
    )

    # --------------------------------------------------------
    # Model information
    # --------------------------------------------------------

    model = (
        data.get(
            "model"
        )
        or data.get(
            "model_used"
        )
    )

    provider = data.get(
        "provider"
    )

    # --------------------------------------------------------
    # Token usage
    # --------------------------------------------------------

    tokens_used = _safe_int(
        data.get(
            "tokens_used",
            0,
        )
    )

    # --------------------------------------------------------
    # Cost
    # --------------------------------------------------------

    estimated_cost = _safe_float(
        data.get(
            "estimated_cost",
            data.get(
                "cost",
                0.0,
            ),
        )
    )

    # --------------------------------------------------------
    # Latency
    # --------------------------------------------------------

    latency_ms = _safe_int(
        data.get(
            "latency_ms",
            0,
        )
    )

    # --------------------------------------------------------
    # Ticket
    # --------------------------------------------------------

    ticket_id = (
        data.get(
            "ticket_id"
        )
        or data.get(
            "action_result",
            {}
        ).get(
            "ticket_id"
        )
        if isinstance(
            data.get(
                "action_result"
            ),
            dict,
        )
        else data.get(
            "ticket_id"
        )
    )

    # --------------------------------------------------------
    # Compliance status
    # --------------------------------------------------------

    is_compliant = (
        len(
            compliance_flags
        )
        == 0
    )

    if "is_compliant" in data:

        is_compliant = bool(
            data[
                "is_compliant"
            ]
        )

    # --------------------------------------------------------
    # Retrieval status
    # --------------------------------------------------------

    retrieval_status = (
        data.get(
            "retrieval_status"
        )
        or "completed"
    )

    return QueryResponse(
        success=True,
        request_id=request_id,
        final_answer=str(
            final_answer
        ),
        compliance_flags=[
            str(
                flag
            )
            for flag in compliance_flags
        ],
        action_taken=str(
            action_taken
        ),
        ticket_id=(
            str(ticket_id)
            if ticket_id
            else None
        ),
        confidence=confidence,
        retrieval_status=(
            str(
                retrieval_status
            )
        ),
        sources=sources,
        is_compliant=is_compliant,
        status=str(
            status_value
        ),
        model=(
            str(model)
            if model
            else None
        ),
        provider=(
            str(provider)
            if provider
            else None
        ),
        tokens_used=tokens_used,
        estimated_cost=estimated_cost,
        latency_ms=latency_ms,
    )


# ============================================================
# SOURCE BUILDER
# ============================================================

def _build_sources(
    raw_sources: list[Any],
) -> list[SourceReference]:
    """
    Convert retrieved FAISS metadata into SourceReference
    objects.
    """

    if not raw_sources:
        return []

    sources = []

    for item in raw_sources:

        data = _to_dict(
            item
        )

        # ----------------------------------------------------
        # Document name
        # ----------------------------------------------------

        document_name = (
            data.get(
                "document_name"
            )
            or data.get(
                "filename"
            )
            or data.get(
                "source"
            )
        )

        # ----------------------------------------------------
        # Score
        # ----------------------------------------------------

        score = data.get(
            "score"
        )

        # Some retrievers use distance instead of score.
        if score is None:

            score = data.get(
                "similarity"
            )

        # ----------------------------------------------------
        # Page
        # ----------------------------------------------------

        page = data.get(
            "page"
        )

        if page is not None:

            try:

                page = int(
                    page
                )

            except (
                TypeError,
                ValueError,
            ):

                page = None

        # ----------------------------------------------------
        # Source object
        # ----------------------------------------------------

        sources.append(
            SourceReference(
                document_id=(
                    _safe_string(
                        data.get(
                            "document_id"
                        )
                    )
                ),
                document_name=(
                    _safe_string(
                        document_name
                    )
                ),
                chunk_id=(
                    _safe_string(
                        data.get(
                            "chunk_id"
                        )
                    )
                ),
                source=(
                    _safe_string(
                        data.get(
                            "source"
                        )
                    )
                ),
                page=page,
                score=(
                    _normalize_score(
                        score
                    )
                ),
            )
        )

    return sources


# ============================================================
# OBJECT → DICT
# ============================================================

def _to_dict(
    value: Any,
) -> dict[str, Any]:
    """
    Convert dictionary/model/object to dictionary.
    """

    if value is None:
        return {}

    if isinstance(
        value,
        dict,
    ):
        return value

    if hasattr(
        value,
        "to_dict",
    ):

        result = value.to_dict()

        if isinstance(
            result,
            dict,
        ):
            return result

    if hasattr(
        value,
        "__dict__",
    ):

        return {
            key: val
            for key, val in value.__dict__.items()
            if not key.startswith(
                "_"
            )
        }

    return {}


# ============================================================
# USER ID
# ============================================================

def _get_user_id(
    user: Any,
):
    """
    Get user ID from dictionary or model.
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
    value: Any,
) -> int:
    """
    Safely convert value to integer.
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
# SAFE FLOAT
# ============================================================

def _safe_float(
    value: Any,
) -> float:
    """
    Safely convert value to float.
    """

    try:

        return float(
            value or 0.0
        )

    except (
        TypeError,
        ValueError,
    ):

        return 0.0


# ============================================================
# SAFE STRING
# ============================================================

def _safe_string(
    value: Any,
) -> str | None:
    """
    Convert value to string safely.
    """

    if value is None:
        return None

    value = str(
        value
    ).strip()

    return value or None


# ============================================================
# NORMALIZE SCORE
# ============================================================

def _normalize_score(
    value: Any,
) -> float | None:
    """
    Normalize retrieval score into 0-1 range.

    FAISS indexes may return either:
        similarity score
    or
        distance

    The retriever should ideally return a normalized score.
    """

    if value is None:
        return None

    try:

        score = float(
            value
        )

    except (
        TypeError,
        ValueError,
    ):

        return None

    # --------------------------------------------------------
    # Keep API contract within 0-1.
    # --------------------------------------------------------

    return max(
        0.0,
        min(
            1.0,
            score,
        ),
    )