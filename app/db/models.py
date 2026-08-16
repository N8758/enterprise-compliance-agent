from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import TypeDecorator

from app.db.base import Base


# ============================================================
# DATABASE COMPATIBILITY TYPES
# ============================================================


class JSONBCompat(TypeDecorator):
    """
    PostgreSQL:
        Uses JSONB.

    SQLite:
        Uses standard JSON.

    This allows the same ORM models to work with both
    PostgreSQL in production and SQLite during tests.
    """

    impl = JSON
    cache_ok = True

    def load_dialect_impl(
        self,
        dialect: Dialect,
    ):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import JSONB

            return dialect.type_descriptor(
                JSONB()
            )

        return dialect.type_descriptor(
            JSON()
        )


class UUIDCompat(TypeDecorator):
    """
    PostgreSQL:
        Uses native UUID.

    SQLite:
        Stores UUID values as CHAR(36).

    Python code still receives UUID objects.
    """

    impl = String(36)
    cache_ok = True

    def load_dialect_impl(
        self,
        dialect: Dialect,
    ):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(
                PGUUID(as_uuid=True)
            )

        return dialect.type_descriptor(
            String(36)
        )

    def process_bind_param(
        self,
        value,
        dialect: Dialect,
    ):
        if value is None:
            return None

        if isinstance(value, UUID):
            return value if dialect.name == "postgresql" else str(value)

        value = UUID(str(value))

        if dialect.name == "postgresql":
            return value

        return str(value)

    def process_result_value(
        self,
        value,
        dialect: Dialect,
    ):
        if value is None:
            return None

        if isinstance(value, UUID):
            return value

        return UUID(str(value))


# ============================================================
# USER
# ============================================================


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(
        UUIDCompat(),
        primary_key=True,
        default=uuid4,
    )

    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
    )

    password_hash: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="analyst",
        server_default="analyst",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    documents: Mapped[list["Document"]] = relationship(
        back_populates="uploader",
        foreign_keys="Document.uploaded_by",
    )

    assigned_tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="assignee",
        foreign_keys="Ticket.assigned_to",
    )

    audit_logs: Mapped[list["AuditLog"]] = relationship(
        back_populates="user",
    )

    __table_args__ = (
        CheckConstraint(
            "role IN ('admin', 'analyst', 'reviewer')",
            name="check_user_role",
        ),
    )


# ============================================================
# DOCUMENT
# ============================================================


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[UUID] = mapped_column(
        UUIDCompat(),
        primary_key=True,
        default=uuid4,
    )

    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    document_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    file_path: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    file_size: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
    )

    uploaded_by: Mapped[UUID | None] = mapped_column(
        UUIDCompat(),
        ForeignKey(
            "users.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="processing",
        server_default="processing",
    )

    checksum: Mapped[str | None] = mapped_column(
        String(128),
        nullable=True,
    )

    chunk_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    uploader: Mapped["User | None"] = relationship(
        back_populates="documents",
        foreign_keys=[uploaded_by],
    )

    chunks: Mapped[list["DocumentChunk"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ('processing', 'indexed', 'failed')",
            name="check_document_status",
        ),
    )


# ============================================================
# DOCUMENT CHUNK
# ============================================================


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id: Mapped[UUID] = mapped_column(
        UUIDCompat(),
        primary_key=True,
        default=uuid4,
    )

    document_id: Mapped[UUID] = mapped_column(
        UUIDCompat(),
        ForeignKey(
            "documents.id",
            ondelete="CASCADE",
        ),
        nullable=False,
    )

    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    page_number: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    source_reference: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    chunk_metadata: Mapped[dict[str, Any]] = mapped_column(
        "metadata",
        JSONBCompat(),
        nullable=False,
        default=dict,
        server_default="{}",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    document: Mapped["Document"] = relationship(
        back_populates="chunks",
    )

    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "chunk_index",
            name="uq_document_chunk_index",
        ),
    )


# ============================================================
# AGENT RUN
# ============================================================


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[UUID] = mapped_column(
        UUIDCompat(),
        primary_key=True,
        default=uuid4,
    )

    request_id: Mapped[UUID] = mapped_column(
        UUIDCompat(),
        nullable=False,
    )

    agent_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    input_data: Mapped[dict[str, Any]] = mapped_column(
        JSONBCompat(),
        nullable=False,
        default=dict,
        server_default="{}",
    )

    output_data: Mapped[dict[str, Any]] = mapped_column(
        JSONBCompat(),
        nullable=False,
        default=dict,
        server_default="{}",
    )

    confidence_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 4),
        nullable=True,
    )

    latency_ms: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    tokens_used: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    estimated_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 8),
        nullable=False,
        default=0,
        server_default="0",
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    __table_args__ = (
        CheckConstraint(
            "status IN "
            "('started', 'completed', 'failed', 'skipped')",
            name="check_agent_run_status",
        ),
    )


# ============================================================
# AUDIT LOG
# ============================================================


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[UUID] = mapped_column(
        UUIDCompat(),
        primary_key=True,
        default=uuid4,
    )

    request_id: Mapped[UUID] = mapped_column(
        UUIDCompat(),
        unique=True,
        nullable=False,
    )

    user_id: Mapped[UUID | None] = mapped_column(
        UUIDCompat(),
        ForeignKey(
            "users.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    query: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    agents_run: Mapped[list[Any]] = mapped_column(
        JSONBCompat(),
        nullable=False,
        default=list,
        server_default="[]",
    )

    retrieved_sources: Mapped[list[Any]] = mapped_column(
        JSONBCompat(),
        nullable=False,
        default=list,
        server_default="[]",
    )

    compliance_flags: Mapped[list[Any]] = mapped_column(
        JSONBCompat(),
        nullable=False,
        default=list,
        server_default="[]",
    )

    confidence_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 4),
        nullable=True,
    )

    model_used: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    tokens_used: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    latency_ms: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    estimated_cost: Mapped[Decimal] = mapped_column(
        Numeric(12, 8),
        nullable=False,
        default=0,
        server_default="0",
    )

    action_taken: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="none",
        server_default="none",
    )

    final_answer: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    user: Mapped["User | None"] = relationship(
        back_populates="audit_logs",
    )

    __table_args__ = (
        CheckConstraint(
            "action_taken IN "
            "('none', 'ticket_raised', "
            "'escalation_drafted', 'human_review')",
            name="check_audit_action",
        ),
    )


# ============================================================
# TICKET
# ============================================================


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[UUID] = mapped_column(
        UUIDCompat(),
        primary_key=True,
        default=uuid4,
    )

    request_id: Mapped[UUID] = mapped_column(
        UUIDCompat(),
        nullable=False,
    )

    ticket_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    priority: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="medium",
        server_default="medium",
    )

    reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    compliance_flags: Mapped[list[Any]] = mapped_column(
        JSONBCompat(),
        nullable=False,
        default=list,
        server_default="[]",
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="open",
        server_default="open",
    )

    assigned_to: Mapped[UUID | None] = mapped_column(
        UUIDCompat(),
        ForeignKey(
            "users.id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )

    escalation_email: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    resolution_notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    assignee: Mapped["User | None"] = relationship(
        back_populates="assigned_tickets",
        foreign_keys=[assigned_to],
    )

    __table_args__ = (
        CheckConstraint(
            "priority IN "
            "('low', 'medium', 'high', 'critical')",
            name="check_ticket_priority",
        ),
        CheckConstraint(
            "status IN "
            "('open', 'in_review', 'resolved', 'closed')",
            name="check_ticket_status",
        ),
    )