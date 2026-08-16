"""
Repository for audit logs and agent execution records.
"""

from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import AuditLog, AgentRun


class AuditRepository:
    """
    Database operations for audit logs and agent executions.
    """

    def __init__(self, db: Session):
        self.db = db

    # ============================================================
    # CREATE AUDIT LOG
    # ============================================================

    def create_audit_log(
        self,
        request_id: UUID,
        query: str,
        user_id: Optional[UUID] = None,
        agents_run: Optional[list[Any]] = None,
        retrieved_sources: Optional[list[Any]] = None,
        compliance_flags: Optional[list[Any]] = None,
        confidence_score: Optional[float] = None,
        model_used: Optional[str] = None,
        tokens_used: int = 0,
        latency_ms: int = 0,
        estimated_cost: float = 0.0,
        action_taken: str = "none",
        final_answer: Optional[str] = None,
    ) -> AuditLog:

        audit_log = AuditLog(
            request_id=request_id,
            user_id=user_id,
            query=query,
            agents_run=agents_run or [],
            retrieved_sources=retrieved_sources or [],
            compliance_flags=compliance_flags or [],
            confidence_score=confidence_score,
            model_used=model_used,
            tokens_used=tokens_used,
            latency_ms=latency_ms,
            estimated_cost=estimated_cost,
            action_taken=action_taken,
            final_answer=final_answer,
        )

        self.db.add(audit_log)
        self.db.commit()
        self.db.refresh(audit_log)

        return audit_log

    # ============================================================
    # GET BY ID
    # ============================================================

    def get_by_id(
        self,
        audit_id: UUID,
    ) -> Optional[AuditLog]:

        statement = select(AuditLog).where(
            AuditLog.id == audit_id
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()

    # ============================================================
    # GET BY REQUEST ID
    # ============================================================

    def get_by_request_id(
        self,
        request_id: str | UUID,
    ) -> Optional[AuditLog]:

        try:
            request_uuid = UUID(
                str(request_id)
            )
        except (
            ValueError,
            TypeError,
        ):
            return None

        statement = select(AuditLog).where(
            AuditLog.request_id == request_uuid
        )

        return self.db.execute(
            statement
        ).scalar_one_or_none()

    # ============================================================
    # GET AUDIT LOGS
    # ============================================================

    def get_audit_logs(
        self,
        limit: int = 20,
        offset: int = 0,
        user_id: str | None = None,
        status: str | None = None,
        compliance_flag: str | None = None,
        action_taken: str | None = None,
        model_used: str | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict[str, Any]:
        """
        Return filtered and paginated audit logs.
        """

        limit = max(
            1,
            min(int(limit), 100),
        )

        offset = max(
            0,
            int(offset),
        )

        statement = select(AuditLog)

        # --------------------------------------------------------
        # USER FILTER
        # --------------------------------------------------------

        if user_id:

            try:
                user_uuid = UUID(
                    str(user_id)
                )

                statement = statement.where(
                    AuditLog.user_id == user_uuid
                )

            except (
                ValueError,
                TypeError,
            ):
                return {
                    "items": [],
                    "total": 0,
                }

        # --------------------------------------------------------
        # ACTION FILTER
        # --------------------------------------------------------

        if action_taken:

            statement = statement.where(
                AuditLog.action_taken == action_taken
            )

        # --------------------------------------------------------
        # MODEL FILTER
        # --------------------------------------------------------

        if model_used:

            statement = statement.where(
                AuditLog.model_used == model_used
            )

        # --------------------------------------------------------
        # DATE FILTER
        # --------------------------------------------------------

        if start_date:

            statement = statement.where(
                AuditLog.created_at >= start_date
            )

        if end_date:

            statement = statement.where(
                AuditLog.created_at <= end_date
            )

        statement = statement.order_by(
            AuditLog.created_at.desc()
        )

        # --------------------------------------------------------
        # Fetch matching records.
        #
        # compliance_flags/status are handled in Python because
        # their database representation can vary between JSON,
        # ARRAY, or nullable values.
        # --------------------------------------------------------

        all_items = list(
            self.db.execute(
                statement
            ).scalars().all()
        )

        filtered_items = []

        for item in all_items:

            # ----------------------------------------------------
            # Compliance flag filter
            # ----------------------------------------------------

            if compliance_flag:

                flags = getattr(
                    item,
                    "compliance_flags",
                    None,
                ) or []

                if isinstance(
                    flags,
                    str,
                ):
                    flags = [flags]

                if compliance_flag not in [
                    str(flag)
                    for flag in flags
                ]:
                    continue

            # ----------------------------------------------------
            # Status filter
            #
            # AuditLog may not have a status column in the current
            # schema, so safely check only if it exists.
            # ----------------------------------------------------

            if status:

                item_status = getattr(
                    item,
                    "status",
                    None,
                )

                if item_status is not None:

                    if str(
                        item_status
                    ).lower() != str(
                        status
                    ).lower():

                        continue

            filtered_items.append(item)

        total = len(
            filtered_items
        )

        items = filtered_items[
            offset: offset + limit
        ]

        return {
            "items": items,
            "total": total,
        }

    # ============================================================
    # GET ALL
    # ============================================================

    def get_all(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AuditLog]:

        statement = (
            select(AuditLog)
            .order_by(
                AuditLog.created_at.desc()
            )
            .offset(offset)
            .limit(limit)
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # ============================================================
    # GET BY USER
    # ============================================================

    def get_by_user(
        self,
        user_id: UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> list[AuditLog]:

        statement = (
            select(AuditLog)
            .where(
                AuditLog.user_id == user_id
            )
            .order_by(
                AuditLog.created_at.desc()
            )
            .offset(offset)
            .limit(limit)
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # ============================================================
    # GET BY ACTION
    # ============================================================

    def get_by_action(
        self,
        action_taken: str,
        limit: int = 50,
    ) -> list[AuditLog]:

        statement = (
            select(AuditLog)
            .where(
                AuditLog.action_taken
                == action_taken
            )
            .order_by(
                AuditLog.created_at.desc()
            )
            .limit(limit)
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # ============================================================
    # FLAGGED REQUESTS
    # ============================================================

    def get_flagged_requests(
        self,
        limit: int = 50,
    ) -> list[AuditLog]:

        statement = (
            select(AuditLog)
            .where(
                AuditLog.action_taken.in_(
                    [
                        "ticket_raised",
                        "escalation_drafted",
                        "human_review",
                    ]
                )
            )
            .order_by(
                AuditLog.created_at.desc()
            )
            .limit(limit)
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # ============================================================
    # RECENT LOGS
    # ============================================================

    def get_recent_logs(
        self,
        limit: int = 10,
    ) -> list[AuditLog]:

        statement = (
            select(AuditLog)
            .order_by(
                AuditLog.created_at.desc()
            )
            .limit(limit)
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # ============================================================
    # LOGS SINCE DATE
    # ============================================================

    def get_logs_since(
        self,
        start_time: datetime,
    ) -> list[AuditLog]:

        statement = (
            select(AuditLog)
            .where(
                AuditLog.created_at >= start_time
            )
            .order_by(
                AuditLog.created_at.desc()
            )
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # ============================================================
    # TOTAL REQUESTS
    # ============================================================

    def get_total_requests(self) -> int:

        statement = select(
            func.count(AuditLog.id)
        )

        return int(
            self.db.execute(
                statement
            ).scalar_one()
        )

    # ============================================================
    # TOTAL FLAGGED REQUESTS
    # ============================================================

    def get_total_flagged_requests(self) -> int:

        statement = select(
            func.count(AuditLog.id)
        ).where(
            AuditLog.action_taken.in_(
                [
                    "ticket_raised",
                    "escalation_drafted",
                    "human_review",
                ]
            )
        )

        return int(
            self.db.execute(
                statement
            ).scalar_one()
        )

    # ============================================================
    # AVERAGE LATENCY
    # ============================================================

    def get_average_latency(self) -> float:

        statement = select(
            func.avg(
                AuditLog.latency_ms
            )
        )

        result = self.db.execute(
            statement
        ).scalar_one()

        return float(
            result or 0
        )

    # ============================================================
    # TOTAL TOKENS
    # ============================================================

    def get_total_tokens(self) -> int:

        statement = select(
            func.coalesce(
                func.sum(
                    AuditLog.tokens_used
                ),
                0,
            )
        )

        return int(
            self.db.execute(
                statement
            ).scalar_one()
        )

    # ============================================================
    # TOTAL COST
    # ============================================================

    def get_total_cost(self) -> float:

        statement = select(
            func.coalesce(
                func.sum(
                    AuditLog.estimated_cost
                ),
                0,
            )
        )

        result = self.db.execute(
            statement
        ).scalar_one()

        return float(
            result or 0
        )

    # ============================================================
    # SUMMARY
    # ============================================================

    def get_summary(
        self,
        days: int = 7,
    ) -> dict[str, Any]:

        from datetime import timedelta, timezone

        start_time = (
            datetime.now(timezone.utc)
            - timedelta(days=days)
        )

        logs = self.get_logs_since(
            start_time
        )

        total_requests = len(logs)

        flagged_requests = 0

        for log in logs:

            flags = getattr(
                log,
                "compliance_flags",
                None,
            ) or []

            if flags:
                flagged_requests += 1

        return {
            "total_requests": total_requests,
            "flagged_requests": flagged_requests,
            "clean_requests": max(
                0,
                total_requests - flagged_requests,
            ),
            "flag_rate": (
                (
                    flagged_requests
                    / total_requests
                )
                * 100
                if total_requests
                else 0.0
            ),
            "average_latency_ms": (
                sum(
                    int(
                        getattr(
                            log,
                            "latency_ms",
                            0,
                        )
                        or 0
                    )
                    for log in logs
                )
                / total_requests
                if total_requests
                else 0.0
            ),
            "total_tokens": sum(
                int(
                    getattr(
                        log,
                        "tokens_used",
                        0,
                    )
                    or 0
                )
                for log in logs
            ),
            "total_cost": sum(
                float(
                    getattr(
                        log,
                        "estimated_cost",
                        0,
                    )
                    or 0
                )
                for log in logs
            ),
        }

    # ============================================================
    # AGENT RUNS
    # ============================================================

    def create_agent_run(
        self,
        request_id: UUID,
        agent_name: str,
        status: str = "started",
        input_data: Optional[dict] = None,
    ) -> AgentRun:

        agent_run = AgentRun(
            request_id=request_id,
            agent_name=agent_name,
            status=status,
            input_data=input_data or {},
            output_data={},
        )

        self.db.add(agent_run)
        self.db.commit()
        self.db.refresh(agent_run)

        return agent_run

    def complete_agent_run(
        self,
        agent_run: AgentRun,
        output_data: Optional[dict] = None,
        confidence_score: Optional[float] = None,
        latency_ms: Optional[int] = None,
        tokens_used: int = 0,
        estimated_cost: float = 0,
    ) -> AgentRun:

        agent_run.status = "completed"
        agent_run.output_data = (
            output_data or {}
        )
        agent_run.confidence_score = (
            confidence_score
        )
        agent_run.latency_ms = latency_ms
        agent_run.tokens_used = tokens_used
        agent_run.estimated_cost = (
            estimated_cost
        )

        from datetime import timezone

        agent_run.completed_at = datetime.now(
            timezone.utc
        )

        self.db.commit()
        self.db.refresh(agent_run)

        return agent_run

    def fail_agent_run(
        self,
        agent_run: AgentRun,
        error_message: str,
        latency_ms: Optional[int] = None,
    ) -> AgentRun:

        agent_run.status = "failed"
        agent_run.error_message = (
            error_message
        )
        agent_run.latency_ms = latency_ms

        from datetime import timezone

        agent_run.completed_at = datetime.now(
            timezone.utc
        )

        self.db.commit()
        self.db.refresh(agent_run)

        return agent_run

    # ============================================================
    # GET AGENT RUNS
    # ============================================================

    def get_agent_runs(
        self,
        request_id: UUID,
    ) -> list[AgentRun]:

        statement = (
            select(AgentRun)
            .where(
                AgentRun.request_id
                == request_id
            )
            .order_by(
                AgentRun.started_at.asc()
            )
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )