import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from ai_lifecycle.domain_contract import CombinationRule
from ai_lifecycle.evaluation.contracts import EvaluationRunStatus, QualityGateDecision
from ai_lifecycle.infrastructure.database import Base


class QualityGatePolicyStatus(StrEnum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class QualityGatePolicy(Base):
    __tablename__ = "quality_gate_policies"
    __table_args__ = (
        UniqueConstraint(
            "policy_key", "version", name="uq_quality_gate_policies_policy_key_version"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    policy_key: Mapped[str] = mapped_column(String(255), nullable=False)
    version: Mapped[str] = mapped_column(String(100), nullable=False)
    source_plugin_registration_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("plugin_registrations.id", ondelete="RESTRICT"),
        nullable=True,
    )
    conditions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    combination_rule: Mapped[CombinationRule] = mapped_column(
        Enum(
            CombinationRule,
            name="quality_gate_combination_rule",
            native_enum=False,
            create_constraint=True,
        ),
        nullable=False,
    )
    status: Mapped[QualityGatePolicyStatus] = mapped_column(
        Enum(
            QualityGatePolicyStatus,
            name="quality_gate_policy_status",
            native_enum=False,
            create_constraint=True,
        ),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )


class EvaluationRun(Base):
    __tablename__ = "evaluation_runs"
    __table_args__ = (UniqueConstraint("workflow_id", name="uq_evaluation_runs_workflow_id"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workflows.id", ondelete="RESTRICT"), nullable=False
    )
    model_version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("model_versions.id", ondelete="RESTRICT"), nullable=False
    )
    evaluation_dataset_version_id: Mapped[uuid.UUID] = mapped_column(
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
    evaluation_config: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    status: Mapped[EvaluationRunStatus] = mapped_column(
        Enum(
            EvaluationRunStatus,
            name="evaluation_run_status",
            native_enum=False,
            create_constraint=True,
        ),
        nullable=False,
        default=EvaluationRunStatus.CREATED,
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_info: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )


class EvaluationResult(Base):
    __tablename__ = "evaluation_results"
    __table_args__ = (
        UniqueConstraint("evaluation_run_id", name="uq_evaluation_results_evaluation_run_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("evaluation_runs.id", ondelete="RESTRICT"), nullable=False
    )
    metrics: Mapped[dict[str, float]] = mapped_column(JSONB, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_refs: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )


class QualityGateResult(Base):
    """Persisted Core Quality Gate evaluation evidence.

    Deliberate P0 tightening relative to conceptual LDM-27: P0 enforces a
    strict 1:1 ``UNIQUE(evaluation_result_id)`` constraint
    (``uq_quality_gate_results_evaluation_result_id``) because each linear P0
    Workflow evaluates its single ``EvaluationResult`` once against the
    workflow's pinned ``QualityGatePolicy``. Post-P0 multi-policy or
    re-evaluation workflows (LDM-27 ``0..N``) will require a dedicated
    additive migration relaxing this uniqueness constraint.
    """

    __tablename__ = "quality_gate_results"
    __table_args__ = (
        UniqueConstraint(
            "evaluation_result_id", name="uq_quality_gate_results_evaluation_result_id"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    evaluation_result_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("evaluation_results.id", ondelete="RESTRICT"),
        nullable=False,
    )
    quality_gate_policy_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quality_gate_policies.id", ondelete="RESTRICT"),
        nullable=False,
    )
    decision: Mapped[QualityGateDecision] = mapped_column(
        Enum(
            QualityGateDecision,
            name="quality_gate_decision",
            native_enum=False,
            create_constraint=True,
        ),
        nullable=False,
    )
    evaluated_conditions: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    metadata_: Mapped[dict[str, Any]] = mapped_column(
        "metadata", JSONB, nullable=False, default=dict
    )
