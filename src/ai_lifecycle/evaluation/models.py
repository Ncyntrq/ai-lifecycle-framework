import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import DateTime, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from ai_lifecycle.domain_contract import CombinationRule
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
