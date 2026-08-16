from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import Ticket
from app.db.session import SessionLocal


class TicketRepository:
    """
    Repository for compliance / human-review tickets.

    This repository is compatible with:
        - SQLAlchemy Session
        - TicketService
        - Ticket model in app.db.models

    It can be created either as:

        TicketRepository(db)

    or:

        TicketRepository()

    When no session is supplied, a SessionLocal session is created
    automatically.
    """

    def __init__(self, db: Optional[Session] = None) -> None:
        self._owns_session = db is None
        self.db = db or SessionLocal()

    # ============================================================
    # SESSION CLEANUP
    # ============================================================

    def close(self) -> None:
        """
        Close the database session if this repository owns it.
        """

        if self._owns_session and self.db is not None:
            self.db.close()

    # ============================================================
    # CREATE
    # ============================================================

    def create_ticket(
        self,
        ticket_data: Optional[dict[str, Any]] = None,
        *,
        request_id: Optional[UUID] = None,
        ticket_type: str = "COMPLIANCE_REVIEW",
        reason: str = "",
        priority: str = "medium",
        compliance_flags: Optional[list[Any]] = None,
        escalation_email: Optional[str] = None,
        assigned_to: Optional[UUID] = None,
        status: str = "open",
        resolution_notes: Optional[str] = None,
    ) -> Ticket:
        """
        Create a ticket.

        Supports BOTH styles:

        1. create_ticket(ticket_dict)

        2. create_ticket(
               request_id=...,
               ticket_type=...,
               reason=...
           )
        """

        # --------------------------------------------------------
        # Dictionary style from TicketService
        # --------------------------------------------------------

        if ticket_data is not None:

            if not isinstance(ticket_data, dict):
                raise TypeError(
                    "ticket_data must be a dictionary."
                )

            request_id = self._to_uuid(
                ticket_data.get("request_id"),
                request_id,
            )

            ticket_type = str(
                ticket_data.get(
                    "ticket_type",
                    ticket_data.get(
                        "title",
                        ticket_type,
                    ),
                )
                or ticket_type
            )

            reason = str(
                ticket_data.get(
                    "reason",
                    ticket_data.get(
                        "description",
                        reason,
                    ),
                )
                or reason
            )

            priority = str(
                ticket_data.get(
                    "priority",
                    priority,
                )
                or priority
            ).strip().lower()

            compliance_flags = (
                ticket_data.get(
                    "compliance_flags",
                    compliance_flags,
                )
                or []
            )

            assigned_to = self._to_uuid(
                ticket_data.get(
                    "assigned_to"
                ),
                assigned_to,
            )

            escalation_email = ticket_data.get(
                "escalation_email",
                escalation_email,
            )

            status = str(
                ticket_data.get(
                    "status",
                    status,
                )
                or status
            ).strip().lower()

            resolution_notes = ticket_data.get(
                "resolution_notes",
                ticket_data.get(
                    "resolution_note",
                    resolution_notes,
                ),
            )

        # --------------------------------------------------------
        # Validation
        # --------------------------------------------------------

        if request_id is None:
            request_id = UUID(
                "00000000-0000-0000-0000-000000000000"
            )

        priority = self._normalize_priority(
            priority
        )

        status = self._normalize_status(
            status
        )

        if not reason.strip():
            reason = "Compliance review required."

        ticket = Ticket(
            request_id=request_id,
            ticket_type=ticket_type[:50],
            priority=priority,
            reason=reason,
            compliance_flags=list(
                compliance_flags or []
            ),
            status=status,
            assigned_to=assigned_to,
            escalation_email=escalation_email,
            resolution_notes=resolution_notes,
        )

        try:

            self.db.add(ticket)
            self.db.commit()
            self.db.refresh(ticket)

            return ticket

        except Exception:
            self.db.rollback()
            raise

    # ============================================================
    # READ BY ID
    # ============================================================

    def get_by_id(
        self,
        ticket_id: UUID | str,
    ) -> Optional[Ticket]:

        ticket_uuid = self._require_uuid(
            ticket_id,
            "ticket_id",
        )

        statement = select(Ticket).where(
            Ticket.id == ticket_uuid
        )

        return (
            self.db.execute(statement)
            .scalars()
            .first()
        )

    # Alias
    get_ticket = get_by_id

    # ============================================================
    # REQUEST ID
    # ============================================================

    def get_by_request_id(
        self,
        request_id: UUID | str,
    ) -> Optional[Ticket]:

        request_uuid = self._require_uuid(
            request_id,
            "request_id",
        )

        statement = (
            select(Ticket)
            .where(
                Ticket.request_id == request_uuid
            )
            .order_by(
                Ticket.created_at.desc()
            )
        )

        return (
            self.db.execute(statement)
            .scalars()
            .first()
        )

    # ============================================================
    # LIST
    # ============================================================

    def get_all(
        self,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Ticket]:

        limit = max(
            1,
            min(int(limit), 5000),
        )

        offset = max(
            0,
            int(offset),
        )

        statement = (
            select(Ticket)
            .order_by(
                Ticket.created_at.desc()
            )
            .offset(offset)
            .limit(limit)
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # Aliases used by different service versions
    list = get_all

    def list_tickets(
        self,
        limit: int = 20,
        offset: int = 0,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        assigned_to: Optional[str] = None,
        compliance_flag: Optional[str] = None,
    ) -> dict[str, Any]:

        conditions = []

        # --------------------------------------------------------
        # Status
        # --------------------------------------------------------

        if status:

            normalized_status = (
                self._normalize_status(
                    status
                )
            )

            conditions.append(
                Ticket.status
                == normalized_status
            )

        # --------------------------------------------------------
        # Priority
        # --------------------------------------------------------

        if priority:

            normalized_priority = (
                self._normalize_priority(
                    priority
                )
            )

            conditions.append(
                Ticket.priority
                == normalized_priority
            )

        # --------------------------------------------------------
        # Assigned user
        # --------------------------------------------------------

        if assigned_to:

            assigned_uuid = self._to_uuid(
                assigned_to
            )

            if assigned_uuid is not None:
                conditions.append(
                    Ticket.assigned_to
                    == assigned_uuid
                )

        # --------------------------------------------------------
        # Compliance flag
        #
        # JSONB containment is PostgreSQL specific.
        # We use a simple JSONB containment expression.
        # --------------------------------------------------------

        if compliance_flag:

            flag = str(
                compliance_flag
            ).strip().upper()

            conditions.append(
                Ticket.compliance_flags.contains(
                    [flag]
                )
            )

        # --------------------------------------------------------
        # Count
        # --------------------------------------------------------

        count_statement = select(
            func.count(Ticket.id)
        )

        if conditions:
            count_statement = (
                count_statement.where(
                    *conditions
                )
            )

        total = int(
            self.db.execute(
                count_statement
            ).scalar_one()
            or 0
        )

        # --------------------------------------------------------
        # Data
        # --------------------------------------------------------

        limit = max(
            1,
            min(int(limit), 100),
        )

        offset = max(
            0,
            int(offset),
        )

        statement = (
            select(Ticket)
            .where(*conditions)
            .order_by(
                Ticket.created_at.desc()
            )
            .offset(offset)
            .limit(limit)
        )

        items = list(
            self.db.execute(
                statement
            ).scalars().all()
        )

        return {
            "items": items,
            "total": total,
        }

    # ============================================================
    # STATUS
    # ============================================================

    def get_by_status(
        self,
        status: str,
        limit: int = 50,
    ) -> list[Ticket]:

        normalized_status = (
            self._normalize_status(
                status
            )
        )

        statement = (
            select(Ticket)
            .where(
                Ticket.status
                == normalized_status
            )
            .order_by(
                Ticket.created_at.desc()
            )
            .limit(
                max(
                    1,
                    min(
                        int(limit),
                        5000,
                    ),
                )
            )
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # ============================================================
    # PRIORITY
    # ============================================================

    def get_by_priority(
        self,
        priority: str,
        limit: int = 50,
    ) -> list[Ticket]:

        normalized_priority = (
            self._normalize_priority(
                priority
            )
        )

        statement = (
            select(Ticket)
            .where(
                Ticket.priority
                == normalized_priority
            )
            .order_by(
                Ticket.created_at.desc()
            )
            .limit(
                max(
                    1,
                    min(
                        int(limit),
                        5000,
                    ),
                )
            )
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # ============================================================
    # OPEN
    # ============================================================

    def get_open_tickets(
        self,
        limit: int = 50,
    ) -> list[Ticket]:

        statement = (
            select(Ticket)
            .where(
                Ticket.status.in_(
                    [
                        "open",
                        "in_review",
                    ]
                )
            )
            .order_by(
                Ticket.created_at.desc()
            )
            .limit(
                max(
                    1,
                    min(
                        int(limit),
                        5000,
                    ),
                )
            )
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # ============================================================
    # ASSIGNED
    # ============================================================

    def get_assigned_tickets(
        self,
        user_id: UUID | str,
        limit: int = 50,
    ) -> list[Ticket]:

        user_uuid = self._require_uuid(
            user_id,
            "user_id",
        )

        statement = (
            select(Ticket)
            .where(
                Ticket.assigned_to
                == user_uuid
            )
            .order_by(
                Ticket.created_at.desc()
            )
            .limit(
                max(
                    1,
                    min(
                        int(limit),
                        5000,
                    ),
                )
            )
        )

        return list(
            self.db.execute(
                statement
            ).scalars().all()
        )

    # ============================================================
    # UPDATE STATUS
    # ============================================================

    def update_status(
        self,
        ticket: Ticket | None = None,
        status: str = "open",
        *,
        ticket_id: UUID | str | None = None,
        updated_at: Any = None,
        resolution_note: Optional[str] = None,
        updated_by: Optional[str] = None,
    ) -> Ticket:

        if ticket is None:

            if ticket_id is None:
                raise ValueError(
                    "ticket or ticket_id is required."
                )

            ticket = self.get_by_id(
                ticket_id
            )

        if ticket is None:
            raise ValueError(
                "Ticket not found."
            )

        normalized_status = (
            self._normalize_status(
                status
            )
        )

        ticket.status = normalized_status

        if updated_at is not None:
            ticket.updated_at = updated_at

        if resolution_note is not None:
            ticket.resolution_notes = (
                resolution_note.strip()
            )

        if normalized_status == "resolved":
            ticket.resolution_notes = (
                ticket.resolution_notes
            )

        try:

            self.db.commit()
            self.db.refresh(ticket)

            return ticket

        except Exception:
            self.db.rollback()
            raise

    # ============================================================
    # PRIORITY UPDATE
    # ============================================================

    def update_priority(
        self,
        ticket: Ticket,
        priority: str,
    ) -> Ticket:

        ticket.priority = (
            self._normalize_priority(
                priority
            )
        )

        try:

            self.db.commit()
            self.db.refresh(ticket)

            return ticket

        except Exception:
            self.db.rollback()
            raise

    # ============================================================
    # ASSIGN
    # ============================================================

    def assign_ticket(
        self,
        ticket: Ticket | None = None,
        user_id: UUID | str | None = None,
        *,
        ticket_id: UUID | str | None = None,
        assigned_to: UUID | str | None = None,
        updated_at: Any = None,
        assigned_by: Optional[str] = None,
    ) -> Ticket:

        if ticket is None:

            if ticket_id is None:
                raise ValueError(
                    "ticket or ticket_id is required."
                )

            ticket = self.get_by_id(
                ticket_id
            )

        if ticket is None:
            raise ValueError(
                "Ticket not found."
            )

        final_user = (
            assigned_to
            if assigned_to is not None
            else user_id
        )

        if final_user is None:
            raise ValueError(
                "assigned_to is required."
            )

        final_user_uuid = (
            self._require_uuid(
                final_user,
                "assigned_to",
            )
        )

        ticket.assigned_to = (
            final_user_uuid
        )

        if ticket.status == "open":
            ticket.status = "in_review"

        if updated_at is not None:
            ticket.updated_at = updated_at

        try:

            self.db.commit()
            self.db.refresh(ticket)

            return ticket

        except Exception:
            self.db.rollback()
            raise

    # ============================================================
    # ESCALATION EMAIL
    # ============================================================

    def update_escalation_email(
        self,
        ticket: Ticket,
        escalation_email: str,
    ) -> Ticket:

        ticket.escalation_email = (
            escalation_email
        )

        try:

            self.db.commit()
            self.db.refresh(ticket)

            return ticket

        except Exception:
            self.db.rollback()
            raise

    # ============================================================
    # RESOLVE
    # ============================================================

    def resolve_ticket(
        self,
        ticket: Ticket,
        resolution_notes: str,
    ) -> Ticket:

        ticket.status = "resolved"
        ticket.resolution_notes = (
            resolution_notes
        )

        try:

            self.db.commit()
            self.db.refresh(ticket)

            return ticket

        except Exception:
            self.db.rollback()
            raise

    # ============================================================
    # CLOSE
    # ============================================================

    def close_ticket(
        self,
        ticket: Ticket,
        resolution_notes: Optional[str] = None,
    ) -> Ticket:

        ticket.status = "closed"

        if resolution_notes is not None:
            ticket.resolution_notes = (
                resolution_notes
            )

        try:

            self.db.commit()
            self.db.refresh(ticket)

            return ticket

        except Exception:
            self.db.rollback()
            raise

    # ============================================================
    # DELETE
    # ============================================================

    def delete_ticket(
        self,
        ticket: Ticket,
    ) -> None:

        try:

            self.db.delete(ticket)
            self.db.commit()

        except Exception:
            self.db.rollback()
            raise

    # ============================================================
    # COUNTS
    # ============================================================

    def get_total_tickets(self) -> int:

        statement = select(
            func.count(Ticket.id)
        )

        return int(
            self.db.execute(
                statement
            ).scalar_one()
            or 0
        )

    def get_open_ticket_count(self) -> int:

        statement = select(
            func.count(Ticket.id)
        ).where(
            Ticket.status.in_(
                [
                    "open",
                    "in_review",
                ]
            )
        )

        return int(
            self.db.execute(
                statement
            ).scalar_one()
            or 0
        )

    def get_high_priority_count(self) -> int:

        statement = select(
            func.count(Ticket.id)
        ).where(
            Ticket.priority.in_(
                [
                    "high",
                    "critical",
                ]
            )
        )

        return int(
            self.db.execute(
                statement
            ).scalar_one()
            or 0
        )

    # ============================================================
    # SUMMARY
    # ============================================================

    def get_summary(self) -> dict[str, Any]:

        total = self.get_total_tickets()

        open_count = self.get_open_ticket_count()

        high_priority = (
            self.get_high_priority_count()
        )

        status_counts = {}

        priority_counts = {}

        flags = {}

        # --------------------------------------------------------
        # Status
        # --------------------------------------------------------

        status_statement = (
            select(
                Ticket.status,
                func.count(Ticket.id),
            )
            .group_by(
                Ticket.status
            )
        )

        for row in self.db.execute(
            status_statement
        ).all():

            status_name = str(
                row[0]
            ).upper()

            status_counts[
                status_name
            ] = int(
                row[1]
            )

        # --------------------------------------------------------
        # Priority
        # --------------------------------------------------------

        priority_statement = (
            select(
                Ticket.priority,
                func.count(Ticket.id),
            )
            .group_by(
                Ticket.priority
            )
        )

        for row in self.db.execute(
            priority_statement
        ).all():

            priority_name = str(
                row[0]
            ).upper()

            priority_counts[
                priority_name
            ] = int(
                row[1]
            )

        # --------------------------------------------------------
        # Compliance flags
        #
        # Read tickets and aggregate JSON safely.
        # --------------------------------------------------------

        tickets = self.get_all(
            limit=5000,
            offset=0,
        )

        for ticket in tickets:

            for flag in (
                ticket.compliance_flags
                or []
            ):

                flag_name = str(
                    flag
                ).upper()

                flags[
                    flag_name
                ] = (
                    flags.get(
                        flag_name,
                        0,
                    )
                    + 1
                )

        return {
            "total_tickets": total,
            "open_tickets": open_count,
            "in_review_tickets": status_counts.get(
                "IN_REVIEW",
                0,
            ),
            "resolved_tickets": status_counts.get(
                "RESOLVED",
                0,
            ),
            "rejected_tickets": 0,
            "critical_tickets": priority_counts.get(
                "CRITICAL",
                0,
            ),
            "high_priority_tickets": high_priority,
            "status_counts": status_counts,
            "priority_counts": priority_counts,
            "flags": flags,
        }

    # ============================================================
    # HELPERS
    # ============================================================

    @staticmethod
    def _to_uuid(
        value: Any,
        fallback: Optional[UUID] = None,
    ) -> Optional[UUID]:

        if value is None:
            return fallback

        if isinstance(
            value,
            UUID,
        ):
            return value

        try:
            return UUID(
                str(value)
            )

        except (
            ValueError,
            TypeError,
            AttributeError,
        ):
            return fallback

    @staticmethod
    def _require_uuid(
        value: Any,
        field_name: str,
    ) -> UUID:

        result = (
            TicketRepository._to_uuid(
                value
            )
        )

        if result is None:
            raise ValueError(
                f"Invalid {field_name}: {value}"
            )

        return result

    @staticmethod
    def _normalize_priority(
        value: Any,
    ) -> str:

        normalized = str(
            value or "medium"
        ).strip().lower()

        allowed = {
            "low",
            "medium",
            "high",
            "critical",
        }

        if normalized not in allowed:
            raise ValueError(
                f"Invalid ticket priority: {value}"
            )

        return normalized

    @staticmethod
    def _normalize_status(
        value: Any,
    ) -> str:

        normalized = str(
            value or "open"
        ).strip().lower()

        # API/service uses these names, but the DB model
        # only supports the four values below.
        aliases = {
            "open": "open",
            "in_review": "in_review",
            "in-review": "in_review",
            "review": "in_review",
            "resolved": "resolved",
            "closed": "closed",

            # These are accepted from the frontend/service
            # but mapped to the DB's supported states.
            "rejected": "closed",
            "cancelled": "closed",
            "canceled": "closed",
        }

        if normalized not in aliases:
            raise ValueError(
                f"Invalid ticket status: {value}"
            )

        return aliases[
            normalized
        ]