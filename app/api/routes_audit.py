"""
AI governance and audit-log API routes.

Endpoints:

GET /audit-log
GET /audit-log/summary
GET /audit-log/cost
GET /audit-log/flags
GET /audit-log/agents
GET /audit-log/{request_id}
"""

from datetime import datetime
from typing import Any

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status,
)

from app.auth.dependencies import require_permission

from app.schemas.audit import (
    AuditLogResponse,
    AuditLogListResponse,
    AuditSummaryResponse,
    CostSummaryResponse,
    FlagSummaryResponse,
    AgentPerformanceResponse,
)

from app.services.audit_service import get_audit_service


# ============================================================
# ROUTER
# ============================================================

router = APIRouter(
    prefix="/audit-log",
    tags=["AI Governance & Audit"],
)


# ============================================================
# LIST AUDIT LOGS
# ============================================================

@router.get(
    "",
    response_model=AuditLogListResponse,
)
def get_audit_logs(
    page: int = Query(
        default=1,
        ge=1,
    ),
    page_size: int = Query(
        default=20,
        ge=1,
        le=100,
    ),
    user_id: str | None = Query(
        default=None,
    ),
    audit_status: str | None = Query(
        default=None,
        alias="status",
    ),
    compliance_flag: str | None = Query(
        default=None,
    ),
    action_taken: str | None = Query(
        default=None,
    ),
    model_used: str | None = Query(
        default=None,
    ),
    start_date: datetime | None = Query(
        default=None,
    ),
    end_date: datetime | None = Query(
        default=None,
    ),
    current_user=Depends(
        require_permission("audit:read")
    ),
):
    """
    Return paginated audit logs.
    """

    audit_service = get_audit_service()

    try:
        result = _call_service_method(
            audit_service,
            [
                "get_audit_logs",
                "list_audit_logs",
                "list_logs",
            ],
            page=page,
            page_size=page_size,
            user_id=user_id,
            status=audit_status,
            compliance_flag=compliance_flag,
            action_taken=action_taken,
            model_used=model_used,
            start_date=start_date,
            end_date=end_date,
        )

        return _build_audit_list_response(result)

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve audit logs.",
        ) from exc


# ============================================================
# AUDIT SUMMARY
# IMPORTANT: STATIC ROUTES COME BEFORE /{request_id}
# ============================================================

@router.get(
    "/summary",
    response_model=AuditSummaryResponse,
)
def get_audit_summary(
    days: int = Query(
        default=7,
        ge=1,
        le=365,
    ),
    current_user=Depends(
        require_permission("audit:read")
    ),
):
    """
    Return governance summary.
    """

    audit_service = get_audit_service()

    try:
        result = _call_service_method(
            audit_service,
            [
                "get_summary",
                "get_audit_summary",
                "summary",
            ],
            days=days,
        )

        return AuditSummaryResponse(
            **_summary_to_dict(result)
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to generate audit summary.",
        ) from exc


# ============================================================
# COST SUMMARY
# ============================================================

@router.get(
    "/cost",
    response_model=CostSummaryResponse,
)
def get_cost_summary(
    days: int = Query(
        default=7,
        ge=1,
        le=365,
    ),
    current_user=Depends(
        require_permission("audit:read")
    ),
):
    """
    Return LLM cost and token statistics.
    """

    audit_service = get_audit_service()

    try:
        result = _call_service_method(
            audit_service,
            [
                "get_cost_summary",
                "get_costs",
                "cost_summary",
            ],
            days=days,
        )

        data = _to_dict(result)

        return CostSummaryResponse(
            days=days,
            request_count=_safe_int(
                data.get(
                    "request_count",
                    data.get("total_requests", 0),
                )
            ),
            total_cost=_safe_float(
                data.get("total_cost", 0.0)
            ),
            average_cost=_safe_float(
                data.get("average_cost", 0.0)
            ),
            total_tokens=_safe_int(
                data.get("total_tokens", 0)
            ),
            average_tokens=_safe_float(
                data.get("average_tokens", 0.0)
            ),
            average_latency_ms=_safe_float(
                data.get("average_latency_ms", 0.0)
            ),
            models=data.get("models", {}) or {},
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve cost summary.",
        ) from exc


# ============================================================
# COMPLIANCE FLAGS
# ============================================================

@router.get(
    "/flags",
    response_model=FlagSummaryResponse,
)
def get_flag_summary(
    days: int = Query(
        default=7,
        ge=1,
        le=365,
    ),
    current_user=Depends(
        require_permission("audit:read")
    ),
):
    """
    Return compliance flag statistics.
    """

    audit_service = get_audit_service()

    try:
        result = _call_service_method(
            audit_service,
            [
                "get_flag_summary",
                "get_flags",
                "flag_summary",
            ],
            days=days,
        )

        data = _to_dict(result)

        flags = data.get(
            "flags",
            data.get("flags_by_type", {}),
        ) or {}

        total_flag_events = data.get(
            "total_flag_events"
        )

        if total_flag_events is None:
            total_flag_events = sum(
                _safe_int(value)
                for value in flags.values()
            )

        return FlagSummaryResponse(
            days=days,
            flags=flags,
            total_flag_events=_safe_int(
                total_flag_events
            ),
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "Unable to retrieve compliance "
                "flag summary."
            ),
        ) from exc


# ============================================================
# AGENT PERFORMANCE
# ============================================================

@router.get(
    "/agents",
    response_model=AgentPerformanceResponse,
)
def get_agent_performance(
    days: int = Query(
        default=7,
        ge=1,
        le=365,
    ),
    current_user=Depends(
        require_permission("audit:read")
    ),
):
    """
    Return agent execution statistics.
    """

    audit_service = get_audit_service()

    try:
        result = _call_service_method(
            audit_service,
            [
                "get_agent_performance",
                "get_agent_summary",
                "agent_performance",
            ],
            days=days,
        )

        data = _to_dict(result)

        agents = data.get(
            "agents",
            data.get(
                "agents_by_execution",
                {},
            ),
        ) or {}

        total_executions = data.get(
            "total_agent_executions"
        )

        if total_executions is None:
            total_executions = sum(
                _safe_int(value)
                for value in agents.values()
            )

        return AgentPerformanceResponse(
            days=days,
            agents=agents,
            total_agent_executions=_safe_int(
                total_executions
            ),
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve agent performance.",
        ) from exc


# ============================================================
# SERVICE METHOD HELPER
# ============================================================

def _call_service_method(
    service,
    method_names: list[str],
    **kwargs,
):
    """
    Call the first matching method implemented by AuditService.
    """

    for name in method_names:
        method = getattr(
            service,
            name,
            None,
        )

        if callable(method):
            return method(**kwargs)

    raise RuntimeError(
        "AuditService does not implement a supported method."
    )


# ============================================================
# AUDIT LIST RESPONSE
# ============================================================

def _build_audit_list_response(
    result,
) -> AuditLogListResponse:

    data = _to_dict(result)

    items = (
        data.get("items")
        or data.get("logs")
        or data.get("audit_logs")
        or []
    )

    audit_items = []

    for item in items:
        audit_items.append(
            AuditLogResponse(
                **_audit_to_dict(item)
            )
        )

    page = _safe_int(
        data.get("page", 1)
    )

    page_size = _safe_int(
        data.get("page_size", 20)
    )

    total = _safe_int(
        data.get(
            "total",
            len(audit_items),
        )
    )

    if page_size > 0:
        calculated_total_pages = (
            total + page_size - 1
        ) // page_size
    else:
        calculated_total_pages = 0

    total_pages = _safe_int(
        data.get(
            "total_pages",
            calculated_total_pages,
        )
    )

    return AuditLogListResponse(
        items=audit_items,
        page=page,
        page_size=page_size,
        total=total,
        total_pages=total_pages,
    )


# ============================================================
# AUDIT NORMALIZATION
# ============================================================

def _audit_to_dict(
    audit,
) -> dict[str, Any]:

    data = _to_dict(audit)

    agents_run = data.get(
        "agents_run",
        [],
    ) or []

    retrieved_sources = data.get(
        "retrieved_sources",
        [],
    ) or []

    compliance_flags = data.get(
        "compliance_flags",
        [],
    ) or []

    request_id = data.get(
        "request_id",
        data.get("id", ""),
    )

    user_id = data.get("user_id")

    return {
        "request_id": str(
            request_id
        ),
        "user_id": (
            str(user_id)
            if user_id
            else None
        ),
        "query": str(
            data.get(
                "query",
                "",
            )
        ),
        "agents_run": [
            str(agent)
            for agent in agents_run
        ],
        "retrieved_sources": [
            str(source)
            for source in retrieved_sources
        ],
        "compliance_flags": [
            str(flag)
            for flag in compliance_flags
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
        "model_used": (
            str(
                data.get("model_used")
            )
            if data.get("model_used")
            else None
        ),
        "provider": (
            str(
                data.get("provider")
            )
            if data.get("provider")
            else None
        ),
        "tokens_used": _safe_int(
            data.get(
                "tokens_used",
                0,
            )
        ),
        "estimated_cost": _safe_float(
            data.get(
                "estimated_cost",
                data.get(
                    "cost",
                    0.0,
                ),
            )
        ),
        "latency_ms": _safe_int(
            data.get(
                "latency_ms",
                0,
            )
        ),
        "action_taken": str(
            data.get(
                "action_taken",
                "NONE",
            )
        ).upper(),
        "status": str(
            data.get(
                "status",
                "SUCCESS",
            )
        ).upper(),
        "created_at": data.get(
            "created_at"
        ),
        "metadata": data.get(
            "metadata",
            {},
        ) or {},
    }


# ============================================================
# SUMMARY NORMALIZATION
# ============================================================

def _summary_to_dict(
    result,
) -> dict[str, Any]:

    data = _to_dict(result)

    total_requests = _safe_int(
        data.get(
            "total_requests",
            0,
        )
    )

    flagged_requests = _safe_int(
        data.get(
            "flagged_requests",
            0,
        )
    )

    clean_requests = _safe_int(
        data.get(
            "clean_requests",
            max(
                0,
                total_requests - flagged_requests,
            ),
        )
    )

    failed_requests = _safe_int(
        data.get(
            "failed_requests",
            0,
        )
    )

    human_review_requests = _safe_int(
        data.get(
            "human_review_requests",
            0,
        )
    )

    flag_rate = data.get(
        "flag_rate"
    )

    if flag_rate is None:
        flag_rate = (
            (
                flagged_requests
                / total_requests
            )
            * 100
            if total_requests
            else 0.0
        )

    return {
        "total_requests": total_requests,
        "flagged_requests": flagged_requests,
        "clean_requests": clean_requests,
        "failed_requests": failed_requests,
        "human_review_requests": human_review_requests,
        "flag_rate": _safe_float(
            flag_rate
        ),
        "average_confidence": _normalize_confidence(
            data.get(
                "average_confidence",
                0.0,
            )
        ),
        "average_latency_ms": _safe_float(
            data.get(
                "average_latency_ms",
                0.0,
            )
        ),
        "total_tokens": _safe_int(
            data.get(
                "total_tokens",
                0,
            )
        ),
        "total_cost": _safe_float(
            data.get(
                "total_cost",
                0.0,
            )
        ),
        "flags_by_type": data.get(
            "flags_by_type",
            {},
        ) or {},
        "actions_by_type": data.get(
            "actions_by_type",
            {},
        ) or {},
        "agents_by_execution": data.get(
            "agents_by_execution",
            {},
        ) or {},
        "models": data.get(
            "models",
            {},
        ) or {},
    }


# ============================================================
# GET SINGLE AUDIT LOG
#
# IMPORTANT:
# THIS ROUTE MUST BE LAST.
#
# If this route appears before /summary, /cost, /flags,
# or /agents, FastAPI can treat those words as request_id.
# ============================================================

@router.get(
    "/{request_id}",
    response_model=AuditLogResponse,
)
def get_audit_log(
    request_id: str,
    current_user=Depends(
        require_permission("audit:read")
    ),
):
    """
    Return one complete audit record.
    """

    audit_service = get_audit_service()

    try:
        result = _call_service_method(
            audit_service,
            [
                "get_audit_log",
                "get_by_request_id",
                "get_log",
            ],
            request_id=request_id,
        )

        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Audit record not found.",
            )

        return AuditLogResponse(
            **_audit_to_dict(result)
        )

    except HTTPException:
        raise

    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve audit record.",
        ) from exc


# ============================================================
# GENERIC HELPERS
# ============================================================

def _to_dict(
    value,
) -> dict[str, Any]:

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
            if not key.startswith("_")
        }

    return {}


def _safe_int(
    value,
) -> int:

    try:
        return int(value or 0)

    except (
        TypeError,
        ValueError,
    ):
        return 0


def _safe_float(
    value,
) -> float:

    try:
        return float(value or 0.0)

    except (
        TypeError,
        ValueError,
    ):
        return 0.0


def _normalize_confidence(
    value,
) -> float:

    value = _safe_float(value)

    return max(
        0.0,
        min(
            1.0,
            value,
        ),
    )