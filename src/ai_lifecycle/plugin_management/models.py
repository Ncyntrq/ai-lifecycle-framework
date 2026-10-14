import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from ai_lifecycle.infrastructure.database import Base


class PluginValidationStatus(StrEnum):
    VALID = "VALID"
    INVALID = "INVALID"


class PluginStatus(StrEnum):
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"
    INVALID = "INVALID"


class PluginRegistration(Base):
    __tablename__ = "plugin_registrations"
    __table_args__ = (
        UniqueConstraint(
            "plugin_id",
            "version",
            name="uq_plugin_registrations_plugin_id_version",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    plugin_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    version: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    domain_type: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    capabilities: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
    )
    artifact_ref: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    artifact_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    registration_metadata: Mapped[dict[str, object]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    validation_status: Mapped[PluginValidationStatus] = mapped_column(
        Enum(
            PluginValidationStatus,
            name="plugin_validation_status",
            native_enum=False,
            create_constraint=True,
        ),
        nullable=False,
    )
    status: Mapped[PluginStatus] = mapped_column(
        Enum(
            PluginStatus,
            name="plugin_status",
            native_enum=False,
            create_constraint=True,
        ),
        nullable=False,
    )
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )
    registered_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        nullable=False,
    )
