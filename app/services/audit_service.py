"""
Audit service for the Enterprise Compliance Agent.

Responsibilities:
- Read audit logs from PostgreSQL.
- Provide pagination.
- Provide audit summaries.
- Calculate compliance/agent statistics.
- Support dashboard/API endpoints.
"""

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any

from app.db.repositories.audit_repository import AuditRepository


class AuditService:
    """
    Application service for audit-log operations.
    """

    def __init__(self, audit_repository: AuditRepository):
        self.audit_repository = audit_repository

    # ============================================================
    # GET AUDIT LOGS
    # ============================================================

    def get_audit_logs(
        self,
        page: int = 1,
        page_size: int = 20,
        user_id: str | None = None,
        status: str | None = None,
        compliance_flag: str | None = None,
        action_taken: str | None = None,
        model_used: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict[str, Any]:
        """
        Return paginated audit records.
        """

        page = max(1, int(page))

        page_size = max(
            1,
            min(int(page_size), 100),
        )

        offset = (page - 1) * page_size

        result = self.audit_repository.get_audit_logs(
            limit=page_size,
            offset=offset,
            user_id=user_id,
            status=status,
            compliance_flag=compliance_flag,
            action_taken=action_taken,
            model_used=model_used,
            start_date=start_date,
            end_date=end_date,
        )

        items = result.get("items", [])
        total = int(result.get("total", 0))

        total_pages = (
            (total + page_size - 1) // page_size
            if total > 0
            else 0
        )

        return {
            "items": items,
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        }

    # ============================================================
    # GET SINGLE AUDIT RECORD
    # ============================================================

    def get_audit_log(
        self,
        request_id: str,
    ) -> Any:
        """
        Return one audit record by request ID.
        """

        if not request_id:
            raise ValueError(
                "Request ID is required."
            )

        return self.audit_repository.get_by_request_id(
            request_id
        )

    # ============================================================
    # SUMMARY
    # ============================================================

    def get_summary(
        self,
        days: int = 7,
    ) -> dict[str, Any]:
        """
        Return governance summary for the requested period.
        """

        days = max(
            1,
            min(int(days), 365),
        )

        logs = self._get_recent_logs(
            days=days
        )

        return self._calculate_summary(
            logs
        )

    # ============================================================
    # FLAGS
    # ============================================================

    def get_flag_summary(
        self,
        days: int = 7,
    ) -> dict[str, Any]:
        """
        Return compliance flag statistics.
        """

        days = max(
            1,
            min(int(days), 365),
        )

        logs = self._get_recent_logs(
            days=days
        )

        counter = Counter()

        for log in logs:

            flags = self._normalize_list(
                log.get(
                    "compliance_flags",
                    [],
                )
            )

            for flag in flags:
                counter[str(flag)] += 1

        return {
            "days": days,
            "flags": dict(counter),
            "total_flag_events": sum(
                counter.values()
            ),
        }

    # ============================================================
    # COMPATIBILITY ALIAS
    # ============================================================

    def get_flags_summary(
        self,
        days: int = 7,
    ) -> dict[str, Any]:
        """
        Backward-compatible alias.
        """

        return self.get_flag_summary(
            days=days
        )

    # ============================================================
    # AGENT PERFORMANCE
    # ============================================================

    def get_agent_performance(
        self,
        days: int = 7,
    ) -> dict[str, Any]:
        """
        Calculate agent execution statistics.
        """

        days = max(
            1,
            min(int(days), 365),
        )

        logs = self._get_recent_logs(
            days=days
        )

        agent_counts = Counter()

        for log in logs:

            agents = self._normalize_list(
                log.get(
                    "agents_run",
                    [],
                )
            )

            for agent in agents:
                agent_counts[str(agent)] += 1

        return {
            "days": days,
            "agents": dict(agent_counts),
            "total_agent_executions": sum(
                agent_counts.values()
            ),
        }

    # ============================================================
    # COST SUMMARY
    # ============================================================

    def get_cost_summary(
        self,
        days: int = 7,
    ) -> dict[str, Any]:
        """
        Calculate model cost statistics.
        """

        days = max(
            1,
            min(int(days), 365),
        )

        logs = self._get_recent_logs(
            days=days
        )

        total_cost = 0.0
        total_tokens = 0
        total_latency = 0

        model_counts = Counter()

        for log in logs:

            total_cost += self._to_float(
                log.get(
                    "estimated_cost",
                    0.0,
                )
            )

            total_tokens += self._to_int(
                log.get(
                    "tokens_used",
                    0,
                )
            )

            total_latency += self._to_int(
                log.get(
                    "latency_ms",
                    0,
                )
            )

            model = log.get("model_used")

            if model:
                model_counts[str(model)] += 1

        request_count = len(logs)

        return {
            "days": days,
            "request_count": request_count,
            "total_cost": round(
                total_cost,
                8,
            ),
            "average_cost": round(
                total_cost / request_count,
                8,
            ) if request_count else 0.0,
            "total_tokens": total_tokens,
            "average_tokens": round(
                total_tokens / request_count,
                2,
            ) if request_count else 0.0,
            "average_latency_ms": round(
                total_latency / request_count,
                2,
            ) if request_count else 0.0,
            "models": dict(model_counts),
        }

    # ============================================================
    # RECENT LOGS
    # ============================================================

    def get_recent_logs(
        self,
        limit: int = 10,
    ) -> list[Any]:
        """
        Return recent audit events.
        """

        limit = max(
            1,
            min(int(limit), 100),
        )

        return self.audit_repository.get_recent_logs(
            limit=limit
        )

    # ============================================================
    # RECENT LOGS
    # ============================================================

    def _get_recent_logs(
        self,
        days: int = 7,
    ) -> list[dict[str, Any]]:
        """
        Retrieve audit logs from the requested period.
        """

        start_time = (
            datetime.now(timezone.utc)
            - timedelta(days=days)
        )

        result = self.audit_repository.get_logs_since(
            start_time=start_time
        )

        return [
            self._to_dict(item)
            for item in result
        ]

    # ============================================================
    # SUMMARY CALCULATION
    # ============================================================

    @staticmethod
    def _calculate_summary(
        logs: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """
        Calculate dashboard summary.
        """

        total_requests = len(logs)

        flagged_requests = 0
        clean_requests = 0
        failed_requests = 0
        human_review_requests = 0

        total_latency = 0
        total_confidence = 0.0
        total_cost = 0.0
        total_tokens = 0

        flags = Counter()
        actions = Counter()
        agents = Counter()
        models = Counter()

        for log in logs:

            compliance_flags = (
                AuditService._normalize_list(
                    log.get(
                        "compliance_flags",
                        [],
                    )
                )
            )

            if compliance_flags:
                flagged_requests += 1

                for flag in compliance_flags:
                    flags[str(flag)] += 1
            else:
                clean_requests += 1

            action = log.get(
                "action_taken"
            )

            if action:
                action_string = str(action)

                actions[action_string] += 1

                if action_string.lower() == "human_review":
                    human_review_requests += 1

            log_status = str(
                log.get(
                    "status",
                    "",
                )
            ).lower()

            if log_status in {
                "failed",
                "error",
            }:
                failed_requests += 1

            for agent in AuditService._normalize_list(
                log.get(
                    "agents_run",
                    [],
                )
            ):
                agents[str(agent)] += 1

            model = log.get(
                "model_used"
            )

            if model:
                models[str(model)] += 1

            total_latency += AuditService._to_int(
                log.get(
                    "latency_ms",
                    0,
                )
            )

            total_confidence += AuditService._to_float(
                log.get(
                    "confidence_score",
                    0.0,
                )
            )

            total_cost += AuditService._to_float(
                log.get(
                    "estimated_cost",
                    0.0,
                )
            )

            total_tokens += AuditService._to_int(
                log.get(
                    "tokens_used",
                    0,
                )
            )

        flag_rate = (
            (flagged_requests / total_requests) * 100
            if total_requests
            else 0.0
        )

        return {
            "total_requests": total_requests,
            "flagged_requests": flagged_requests,
            "clean_requests": clean_requests,
            "failed_requests": failed_requests,
            "human_review_requests": human_review_requests,
            "flag_rate": round(
                flag_rate,
                2,
            ),
            "average_latency_ms": round(
                total_latency / total_requests,
                2,
            ) if total_requests else 0.0,
            "average_confidence": round(
                total_confidence / total_requests,
                4,
            ) if total_requests else 0.0,
            "total_cost": round(
                total_cost,
                8,
            ),
            "total_tokens": total_tokens,
            "flags_by_type": dict(flags),
            "actions_by_type": dict(actions),
            "agents_by_execution": dict(agents),
            "models": dict(models),
        }

    # ============================================================
    # OBJECT TO DICT
    # ============================================================

    @staticmethod
    def _to_dict(
        item: Any,
    ) -> dict[str, Any]:

        if isinstance(item, dict):
            return item

        if hasattr(item, "to_dict"):

            result = item.to_dict()

            if isinstance(result, dict):
                return result

        if hasattr(item, "__dict__"):

            return {
                key: value
                for key, value in item.__dict__.items()
                if not key.startswith("_")
            }

        return {}

    # ============================================================
    # NORMALIZE LIST
    # ============================================================

    @staticmethod
    def _normalize_list(
        value: Any,
    ) -> list[Any]:

        if value is None:
            return []

        if isinstance(value, list):
            return value

        if isinstance(value, tuple):
            return list(value)

        if isinstance(value, str):

            if not value.strip():
                return []

            return [value]

        return [value]

    # ============================================================
    # NUMBER HELPERS
    # ============================================================

    @staticmethod
    def _to_int(
        value: Any,
    ) -> int:

        try:
            return int(value or 0)

        except (
            TypeError,
            ValueError,
        ):
            return 0

    @staticmethod
    def _to_float(
        value: Any,
    ) -> float:

        try:
            return float(value or 0.0)

        except (
            TypeError,
            ValueError,
        ):
            return 0.0


# ================================================================
# SHARED SERVICE
# ================================================================

_audit_service: AuditService | None = None


def get_audit_service(
    db=None,
) -> AuditService:
    """
    Return an AuditService using the current database session.

    IMPORTANT:
    The repository requires a SQLAlchemy Session.
    """

    global _audit_service

    if db is None:
        from app.db.session import SessionLocal

        db = SessionLocal()

    return AuditService(
        audit_repository=AuditRepository(
            db
        )
    )