"""SQLAlchemy ORM models owned exclusively by the Human Review module."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from ai_lifecycle.human_review.contracts import ReviewDecisionType, ReviewTaskStatus
from ai_lifecycle.infrastructure.database import Base


class ReviewTask(Base):
    """Human review work item created strictly from a PASS QualityGateResult."""

    __tablename__ = "review_tasks"
    __table_args__ = (
        UniqueConstraint("quality_gate_result_id", name="uq_review_tasks_quality_gate_result_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    quality_gate_result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quality_gate_results.id", ondelete="RESTRICT"),
        nullable=False,
    )
    status: Mapped[ReviewTaskStatus] = mapped_column(
        Enum(
            ReviewTaskStatus,
            name="review_task_status",
            native_enum=False,
            create_constraint=True,
        ),
        nullable=False,
        default=ReviewTaskStatus.PENDING,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )


class ReviewDecision(Base):
    """Explicit human judgment recorded against a single ReviewTask."""

    __tablename__ = "review_decisions"
    __table_args__ = (
        UniqueConstraint("review_task_id", name="uq_review_decisions_review_task_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    review_task_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("review_tasks.id", ondelete="RESTRICT"),
        nullable=False,
    )
    decision: Mapped[ReviewDecisionType] = mapped_column(
        Enum(
            ReviewDecisionType,
            name="review_decision_type",
            native_enum=False,
            create_constraint=True,
        ),
        nullable=False,
    )
    reviewer_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    decided_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )
