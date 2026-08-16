"""
Ticket service for the Enterprise Compliance Agent.

Responsibilities:
    - Create compliance review tickets
    - Retrieve tickets
    - List tickets
    - Update ticket status
    - Assign tickets
    - Resolve tickets
    - Provide ticket statistics

Workflow:

    ANALYST
        |
        | Upload / Analyze document
        |
        v
    CREATE TICKET
        |
        | assigned_to = None
        v
    OPEN
        |
        | Admin assigns reviewer
        v
    REVIEWER
        |
        | IN_REVIEW
        |
        | Resolve / Reject
        v
    RESOLVED / CLOSED
"""

from __future__ import annotations

import uuid
from typing import Any

from app.db.repositories.ticket_repository import (
    TicketRepository,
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
    "CLOSED",
}

TICKET_PRIORITIES = {
    "LOW",
    "MEDIUM",
    "HIGH",
    "CRITICAL",
}

FLAG_PRIORITY = {
    "PII_DETECTED": "CRITICAL",
    "HIGH_RISK_CLAUSE": "HIGH",
    "LOW_CONFIDENCE": "MEDIUM",
    "UNSUPPORTED_CLAIM": "HIGH",
    "SENSITIVE_INFORMATION": "HIGH",
}


# ============================================================
# SERVICE
# ============================================================


class TicketService:
    """
    Business logic for compliance tickets.

    IMPORTANT:

    Creating a ticket does NOT assign the ticket to the
    Analyst who created it.

    Assignment is a separate operation performed by an
    authorized user/admin.

    This gives the required workflow:

        Analyst
            ↓
        Create Ticket
            ↓
        assigned_to = None
            ↓
        Admin assigns Reviewer
            ↓
        Reviewer reviews
    """

    def __init__(
        self,
        ticket_repository: TicketRepository | None = None,
    ) -> None:

        self.ticket_repository = (
            ticket_repository
            if ticket_repository is not None
            else TicketRepository()
        )

    # ========================================================
    # CREATE TICKET
    # ========================================================

    def create_ticket(
        self,
        request_id: str | None = None,
        query: str = "",
        compliance_flags: list[str] | None = None,
        confidence: float | None = None,
        confidence_score: float | None = None,
        user_id: str | None = None,
        source_documents: list[Any] | None = None,
        draft_answer: str | None = None,
        description: str | None = None,
        priority: str | None = None,
    ) -> dict[str, Any]:
        """
        Create a new compliance ticket.

        The user_id represents the person who created the
        ticket, but DOES NOT become assigned_to.

        assigned_to remains NULL until an authorized user
        assigns a reviewer.
        """

        # ----------------------------------------------------
        # Validate query
        # ----------------------------------------------------

        query = (
            query or ""
        ).strip()

        if not query:

            raise ValueError(
                "Query is required to create a ticket."
            )

        # ----------------------------------------------------
        # Request ID
        # ----------------------------------------------------

        final_request_id = self._safe_uuid(
            request_id
        )

        # ----------------------------------------------------
        # Compliance flags
        # ----------------------------------------------------

        flags = self._clean_flags(
            compliance_flags
        )

        # ----------------------------------------------------
        # Confidence
        # ----------------------------------------------------

        if confidence_score is not None:

            final_confidence = (
                confidence_score
            )

        elif confidence is not None:

            final_confidence = confidence

        else:

            final_confidence = 0.0

        try:

            final_confidence = float(
                final_confidence
            )

        except (
            TypeError,
            ValueError,
        ):

            final_confidence = 0.0

        final_confidence = max(
            0.0,
            min(
                1.0,
                final_confidence,
            ),
        )

        # ----------------------------------------------------
        # Priority
        # ----------------------------------------------------

        if priority:

            final_priority = (
                str(priority)
                .strip()
                .upper()
            )

            if (
                final_priority
                not in TICKET_PRIORITIES
            ):

                raise ValueError(
                    f"Invalid ticket priority: "
                    f"{final_priority}"
                )

        else:

            final_priority = (
                self._calculate_priority(
                    flags
                )
            )

        # Repository/database stores lowercase values.

        db_priority = (
            final_priority.lower()
        )

        # ----------------------------------------------------
        # Ticket title/type
        # ----------------------------------------------------

        ticket_type = (
            self._build_title(
                flags
            )
        )

        # ----------------------------------------------------
        # Ticket reason
        # ----------------------------------------------------

        if (
            description
            and description.strip()
        ):

            reason = (
                description.strip()
            )

        else:

            reason = (
                self._build_description(
                    query=query,
                    flags=flags,
                    confidence=final_confidence,
                    source_documents=source_documents,
                    draft_answer=draft_answer,
                )
            )

        # ----------------------------------------------------
        # IMPORTANT
        #
        # DO NOT assign the Analyst here.
        #
        # The previous implementation used:
        #
        # assigned_to=self._safe_uuid(user_id)
        #
        # That made the ticket creator automatically become
        # the assigned reviewer.
        #
        # Correct behavior:
        #
        # assigned_to=None
        #
        # Admin/authorized reviewer assignment happens later
        # through assign_ticket().
        # ----------------------------------------------------

        saved_ticket = (
            self.ticket_repository.create_ticket(
                request_id=final_request_id,
                ticket_type=ticket_type,
                reason=reason,
                priority=db_priority,
                compliance_flags=flags,
                assigned_to=None,
                status="open",
            )
        )

        return self._normalize_ticket(
            saved_ticket
        )

    # ========================================================
    # GET TICKET
    # ========================================================

    def get_ticket(
        self,
        ticket_id: str,
    ) -> dict[str, Any]:

        if not ticket_id:

            raise ValueError(
                "Ticket ID is required."
            )

        ticket_uuid = (
            self._safe_uuid_required(
                ticket_id,
                "ticket_id",
            )
        )

        ticket = (
            self.ticket_repository.get_by_id(
                ticket_uuid
            )
        )

        if ticket is None:

            raise ValueError(
                "Ticket not found."
            )

        return self._normalize_ticket(
            ticket
        )

    # ========================================================
    # LIST TICKETS
    # ========================================================

    def list_tickets(
        self,
        page: int = 1,
        page_size: int = 20,
        status: str | None = None,
        priority: str | None = None,
        assigned_to: str | None = None,
        compliance_flag: str | None = None,
    ) -> dict[str, Any]:

        page = max(
            1,
            int(page),
        )

        page_size = max(
            1,
            min(
                int(page_size),
                100,
            ),
        )

        offset = (
            page - 1
        ) * page_size

        # ----------------------------------------------------
        # Normalize status
        # ----------------------------------------------------

        normalized_status = None

        if status:

            normalized_status = (
                str(status)
                .strip()
                .upper()
            )

            if (
                normalized_status
                not in TICKET_STATUSES
            ):

                raise ValueError(
                    f"Invalid ticket status: "
                    f"{normalized_status}"
                )

            # Repository/database represents rejected and
            # cancelled as closed.

            if normalized_status in {
                "REJECTED",
                "CANCELLED",
            }:

                normalized_status = "CLOSED"

            normalized_status = (
                normalized_status.lower()
            )

        # ----------------------------------------------------
        # Normalize priority
        # ----------------------------------------------------

        normalized_priority = None

        if priority:

            normalized_priority = (
                str(priority)
                .strip()
                .upper()
            )

            if (
                normalized_priority
                not in TICKET_PRIORITIES
            ):

                raise ValueError(
                    f"Invalid ticket priority: "
                    f"{normalized_priority}"
                )

            normalized_priority = (
                normalized_priority.lower()
            )

        # ----------------------------------------------------
        # Repository
        # ----------------------------------------------------

        result = (
            self.ticket_repository.list_tickets(
                limit=page_size,
                offset=offset,
                status=normalized_status,
                priority=normalized_priority,
                assigned_to=assigned_to,
                compliance_flag=(
                    compliance_flag
                    or None
                ),
            )
        )

        items = result.get(
            "items",
            [],
        )

        total = int(
            result.get(
                "total",
                0,
            )
            or 0
        )

        total_pages = (
            (
                total
                + page_size
                - 1
            )
            // page_size
            if total
            else 0
        )

        return {
            "items": [
                self._normalize_ticket(
                    ticket
                )
                for ticket in items
            ],
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        }

    # ========================================================
    # UPDATE STATUS
    # ========================================================

    def update_status(
        self,
        ticket_id: str,
        status: str,
        resolution_note: str | None = None,
        updated_by: str | None = None,
    ) -> dict[str, Any]:
        """
        Update ticket status.

        Supported API statuses:

            OPEN
            IN_REVIEW
            RESOLVED
            REJECTED
            CANCELLED
            CLOSED

        Database statuses:

            open
            in_review
            resolved
            closed
        """

        if not ticket_id:

            raise ValueError(
                "Ticket ID is required."
            )

        requested_status = (
            str(status)
            .strip()
            .upper()
        )

        if (
            requested_status
            not in TICKET_STATUSES
        ):

            raise ValueError(
                f"Invalid ticket status: "
                f"{requested_status}"
            )

        db_status_map = {
            "OPEN": "open",
            "IN_REVIEW": "in_review",
            "RESOLVED": "resolved",
            "REJECTED": "closed",
            "CANCELLED": "closed",
            "CLOSED": "closed",
        }

        db_status = (
            db_status_map[
                requested_status
            ]
        )

        ticket_uuid = (
            self._safe_uuid_required(
                ticket_id,
                "ticket_id",
            )
        )

        ticket = (
            self.ticket_repository.get_by_id(
                ticket_uuid
            )
        )

        if ticket is None:

            raise ValueError(
                "Ticket not found."
            )

        updated = (
            self.ticket_repository.update_status(
                ticket=ticket,
                status=db_status,
                resolution_note=(
                    resolution_note
                    if resolution_note
                    else None
                ),
                updated_by=updated_by,
            )
        )

        return self._normalize_ticket(
            updated
        )

    # ========================================================
    # ASSIGN TICKET
    # ========================================================

    def assign_ticket(
        self,
        ticket_id: str,
        assigned_to: str,
        assigned_by: str | None = None,
    ) -> dict[str, Any]:
        """
        Assign an existing ticket to a reviewer.

        This is intentionally separate from create_ticket().
        """

        if not ticket_id:

            raise ValueError(
                "Ticket ID is required."
            )

        if (
            not assigned_to
            or not assigned_to.strip()
        ):

            raise ValueError(
                "Assigned user is required."
            )

        ticket_uuid = (
            self._safe_uuid_required(
                ticket_id,
                "ticket_id",
            )
        )

        assigned_uuid = (
            self._safe_uuid_required(
                assigned_to,
                "assigned_to",
            )
        )

        ticket = (
            self.ticket_repository.get_by_id(
                ticket_uuid
            )
        )

        if ticket is None:

            raise ValueError(
                "Ticket not found."
            )

        updated = (
            self.ticket_repository.assign_ticket(
                ticket=ticket,
                user_id=assigned_uuid,
            )
        )

        return self._normalize_ticket(
            updated
        )

    # ========================================================
    # RESOLVE
    # ========================================================

    def resolve_ticket(
        self,
        ticket_id: str,
        resolution_note: str | None = None,
    ) -> dict[str, Any]:

        return self.update_status(
            ticket_id=ticket_id,
            status="RESOLVED",
            resolution_note=resolution_note,
        )

    # ========================================================
    # SUMMARY
    # ========================================================

    def get_summary(
        self,
    ) -> dict[str, Any]:

        return (
            self.ticket_repository.get_summary()
        )

    # ========================================================
    # BUILD TITLE
    # ========================================================

    @staticmethod
    def _build_title(
        flags: list[str],
    ) -> str:

        if not flags:

            return (
                "Enterprise AI Human Review"
            )

        text = ", ".join(
            str(flag)
            .replace(
                "_",
                " ",
            )
            .title()
            for flag in flags
        )

        return (
            f"Compliance Review: {text}"
        )

    # ========================================================
    # BUILD DESCRIPTION
    # ========================================================

    @staticmethod
    def _build_description(
        query: str,
        flags: list[str],
        confidence: float,
        source_documents: list[Any] | None,
        draft_answer: str | None,
    ) -> str:

        lines = [
            "Enterprise Compliance Agent "
            "requires human review.",
            "",
            f"User query: {query}",
            "",
            "Compliance flags:",
        ]

        if flags:

            for flag in flags:

                lines.append(
                    f"- {flag}"
                )

        else:

            lines.append(
                "- No explicit flag provided"
            )

        lines.extend(
            [
                "",
                (
                    "Retrieval confidence: "
                    f"{float(confidence):.4f}"
                ),
            ]
        )

        if source_documents:

            lines.extend(
                [
                    "",
                    "Retrieved sources:",
                ]
            )

            for source in source_documents:

                if isinstance(
                    source,
                    dict,
                ):

                    source_name = (
                        source.get(
                            "source"
                        )
                        or source.get(
                            "document_name"
                        )
                        or source.get(
                            "filename"
                        )
                        or "unknown"
                    )

                else:

                    source_name = source

                lines.append(
                    f"- {source_name}"
                )

        if draft_answer:

            lines.extend(
                [
                    "",
                    "Draft answer available for review.",
                ]
            )

        lines.extend(
            [
                "",
                "Recommended action:",
                "Review the retrieved enterprise "
                "documents and compliance flags "
                "before providing an automated response.",
            ]
        )

        return "\n".join(
            lines
        )

    # ========================================================
    # CALCULATE PRIORITY
    # ========================================================

    @staticmethod
    def _calculate_priority(
        flags: list[str],
    ) -> str:

        order = {
            "LOW": 1,
            "MEDIUM": 2,
            "HIGH": 3,
            "CRITICAL": 4,
        }

        highest = "LOW"

        for flag in flags:

            priority = FLAG_PRIORITY.get(
                str(flag).upper(),
                "MEDIUM",
            )

            if (
                order[priority]
                > order[highest]
            ):

                highest = priority

        return highest

    # ========================================================
    # CLEAN FLAGS
    # ========================================================

    @staticmethod
    def _clean_flags(
        flags: list[str] | None,
    ) -> list[str]:

        cleaned: list[str] = []

        for flag in (
            flags or []
        ):

            value = str(
                flag
            ).strip().upper()

            if value:

                cleaned.append(
                    value
                )

        return list(
            dict.fromkeys(
                cleaned
            )
        )

    # ========================================================
    # NORMALIZE TICKET
    # ========================================================

    @staticmethod
    def _normalize_ticket(
        ticket: Any,
    ) -> dict[str, Any]:

        if ticket is None:

            return {}

        # ----------------------------------------------------
        # SQLAlchemy Ticket model
        # ----------------------------------------------------

        if hasattr(
            ticket,
            "id",
        ):

            ticket_id = (
                str(ticket.id)
                if ticket.id is not None
                else None
            )

            request_id = (
                str(ticket.request_id)
                if ticket.request_id is not None
                else None
            )

            assigned_to = (
                str(ticket.assigned_to)
                if ticket.assigned_to is not None
                else None
            )

            created_at = (
                ticket.created_at
            )

            updated_at = (
                ticket.updated_at
            )

            raw_status = str(
                ticket.status or "open"
            ).lower()

            status_map = {
                "open": "OPEN",
                "in_review": "IN_REVIEW",
                "resolved": "RESOLVED",
                "closed": "CLOSED",
            }

            status = status_map.get(
                raw_status,
                raw_status.upper(),
            )

            priority = str(
                ticket.priority or "medium"
            ).upper()

            flags = list(
                ticket.compliance_flags
                or []
            )

            resolved_at = None

            if status == "RESOLVED":

                resolved_at = (
                    updated_at
                )

            return {
                "ticket_id": ticket_id,
                "request_id": request_id,
                "user_id": None,
                "title": (
                    ticket.ticket_type
                ),
                "description": (
                    ticket.reason
                ),
                "compliance_flags": flags,
                "confidence_score": 0.0,
                "priority": priority,
                "status": status,
                "assigned_to": assigned_to,
                "resolution_note": (
                    ticket.resolution_notes
                ),
                "created_at": created_at,
                "updated_at": updated_at,
                "resolved_at": resolved_at,
            }

        # ----------------------------------------------------
        # Dictionary
        # ----------------------------------------------------

        if isinstance(
            ticket,
            dict,
        ):

            data = dict(
                ticket
            )

            if "ticket_id" not in data:

                data["ticket_id"] = (
                    data.get("id")
                )

            if "request_id" not in data:

                data["request_id"] = (
                    data.get("request")
                )

            if "title" not in data:

                data["title"] = (
                    data.get(
                        "ticket_type"
                    )
                    or "Compliance Review"
                )

            if "description" not in data:

                data["description"] = (
                    data.get(
                        "reason"
                    )
                )

            if (
                "resolution_note"
                not in data
            ):

                data["resolution_note"] = (
                    data.get(
                        "resolution_notes"
                    )
                )

            if data.get(
                "priority"
            ):

                data["priority"] = (
                    str(
                        data["priority"]
                    ).upper()
                )

            if data.get(
                "status"
            ):

                raw_status = str(
                    data["status"]
                ).lower()

                data["status"] = {
                    "open": "OPEN",
                    "in_review": "IN_REVIEW",
                    "resolved": "RESOLVED",
                    "closed": "CLOSED",
                }.get(
                    raw_status,
                    raw_status.upper(),
                )

            if (
                "compliance_flags"
                not in data
            ):

                data[
                    "compliance_flags"
                ] = []

            if (
                "assigned_to"
                not in data
            ):

                data[
                    "assigned_to"
                ] = None

            return data

        return {}

    # ========================================================
    # UUID
    # ========================================================

    @staticmethod
    def _safe_uuid(
        value: str | None,
    ) -> uuid.UUID:
        """
        Convert a UUID string.

        If no value is provided or the value is invalid,
        generate a new UUID.
        """

        if value:

            try:

                return uuid.UUID(
                    str(value)
                )

            except (
                ValueError,
                AttributeError,
                TypeError,
            ):

                pass

        return uuid.uuid4()

    # ========================================================
    # REQUIRED UUID
    # ========================================================

    @staticmethod
    def _safe_uuid_required(
        value: str,
        field_name: str,
    ) -> uuid.UUID:

        try:

            return uuid.UUID(
                str(value)
            )

        except (
            ValueError,
            AttributeError,
            TypeError,
        ):

            raise ValueError(
                f"Invalid {field_name}: {value}"
            )


# ============================================================
# REQUEST-SCOPED SERVICE
# ============================================================


def get_ticket_service() -> TicketService:
    """
    Return a fresh TicketService.

    Do not create one global TicketService because the service
    can own a SQLAlchemy session through TicketRepository.
    """

    return TicketService()


# ============================================================
# CONVENIENCE FUNCTION
# ============================================================


def create_compliance_ticket(
    request_id: str,
    query: str,
    compliance_flags: list[str] | None = None,
    confidence: float = 0.0,
    user_id: str | None = None,
    source_documents: list[Any] | None = None,
    draft_answer: str | None = None,
) -> dict[str, Any]:

    service = (
        get_ticket_service()
    )

    try:

        return service.create_ticket(
            request_id=request_id,
            query=query,
            compliance_flags=compliance_flags,
            confidence=confidence,
            user_id=user_id,
            source_documents=source_documents,
            draft_answer=draft_answer,
        )

    finally:

        repository = (
            service.ticket_repository
        )

        if hasattr(
            repository,
            "close",
        ):

            repository.close()