"""SQLAlchemy ORM models owned exclusively by the Model Lifecycle module."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from ai_lifecycle.infrastructure.database import Base
from ai_lifecycle.model_lifecycle.contracts import TrainingRunStatus


class TrainingRun(Base):
    __tablename__ = "training_runs"
    __table_args__ = (UniqueConstraint("workflow_id", name="uq_training_runs_workflow_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workflows.id", ondelete="RESTRICT"), nullable=False
    )
    source_dataset_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("dataset_versions.id", ondelete="RESTRICT"), nullable=False
    )
    prepared_data_artifact_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("prepared_data_artifacts.id", ondelete="RESTRICT"),
        nullable=True,
    )
    plugin_registration_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("plugin_registrations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    training_config: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    status: Mapped[TrainingRunStatus] = mapped_column(
        Enum(
            TrainingRunStatus,
            name="training_run_status",
            native_enum=False,
            create_constraint=True,
        ),
        nullable=False,
        default=TrainingRunStatus.CREATED,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_info: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )


class ModelVersion(Base):
    """Registered model version; dataset/workflow provenance derives via TrainingRun."""

    __tablename__ = "model_versions"
    __table_args__ = (
        UniqueConstraint("training_run_id", name="uq_model_versions_training_run_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    training_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("training_runs.id", ondelete="RESTRICT"), nullable=False
    )
    model_artifact_ref: Mapped[str] = mapped_column(Text, nullable=False)
    model_artifact_hash: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )
