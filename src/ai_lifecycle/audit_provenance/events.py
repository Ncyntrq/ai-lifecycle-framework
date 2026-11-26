"""Pure AuditEvent taxonomy, command, and snapshot contracts with zero domain imports."""

import uuid
from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictStr, field_validator

from ai_lifecycle.common.immutable_json import ImmutableJSONObject


class _AuditProvenanceDTO(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        validate_default=True,
        revalidate_instances="always",
    )


class AuditEventType(StrEnum):
    """Canonical lifecycle and administrative audit event taxonomy."""

    DATASET_REGISTERED = "DATASET_REGISTERED"
    DATASET_VERSION_CREATED = "DATASET_VERSION_CREATED"
    PLUGIN_REGISTERED = "PLUGIN_REGISTERED"
    PLUGIN_ENABLED = "PLUGIN_ENABLED"
    PLUGIN_DISABLED = "PLUGIN_DISABLED"
    QUALITY_GATE_POLICY_REGISTERED = "QUALITY_GATE_POLICY_REGISTERED"
    QUALITY_GATE_POLICY_DISABLED = "QUALITY_GATE_POLICY_DISABLED"
    WORKFLOW_CREATED = "WORKFLOW_CREATED"
    WORKFLOW_STARTED = "WORKFLOW_STARTED"
    WORKFLOW_START_FAILED = "WORKFLOW_START_FAILED"
    DOMAIN_VALIDATION_COMPLETED = "DOMAIN_VALIDATION_COMPLETED"
    DOMAIN_VALIDATION_REJECTED = "DOMAIN_VALIDATION_REJECTED"
    DOMAIN_VALIDATION_EXECUTION_FAILED = "DOMAIN_VALIDATION_EXECUTION_FAILED"
    PREPROCESSING_COMPLETED = "PREPROCESSING_COMPLETED"
    PREPROCESSING_FAILED = "PREPROCESSING_FAILED"
    TRAINING_STARTED = "TRAINING_STARTED"
    TRAINING_COMPLETED = "TRAINING_COMPLETED"
    TRAINING_FAILED = "TRAINING_FAILED"
    MODEL_VERSION_REGISTERED = "MODEL_VERSION_REGISTERED"
    MODEL_REGISTRATION_FAILED = "MODEL_REGISTRATION_FAILED"
    EVALUATION_STARTED = "EVALUATION_STARTED"
    EVALUATION_COMPLETED = "EVALUATION_COMPLETED"
    EVALUATION_FAILED = "EVALUATION_FAILED"
    QUALITY_GATE_EVALUATED = "QUALITY_GATE_EVALUATED"
    QUALITY_GATE_EXECUTION_FAILED = "QUALITY_GATE_EXECUTION_FAILED"
    REVIEW_TASK_CREATED = "REVIEW_TASK_CREATED"
    REVIEW_TASK_CREATION_FAILED = "REVIEW_TASK_CREATION_FAILED"
    REVIEW_DECISION_RECORDED = "REVIEW_DECISION_RECORDED"


def _validate_identifier_label(value: str, *, field_name: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{field_name} must be non-blank")
    if len(stripped) > 128:
        raise ValueError(f"{field_name} must be at most 128 characters")
    return stripped


class RecordAuditEventCommand(_AuditProvenanceDTO):
    """Command to append one immutable AuditEvent record."""

    event_type: AuditEventType
    actor_id: uuid.UUID | None = None
    target_type: StrictStr
    target_id: uuid.UUID
    occurred_at: AwareDatetime | None = None
    details: ImmutableJSONObject = Field(default_factory=dict)
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @field_validator("target_type")
    @classmethod
    def validate_target_type(cls, value: str) -> str:
        return _validate_identifier_label(value, field_name="target_type")


class AuditEventSnapshot(_AuditProvenanceDTO):
    """Immutable read projection of a persisted AuditEvent."""

    id: uuid.UUID
    event_type: AuditEventType | StrictStr
    actor_id: uuid.UUID | None
    occurred_at: AwareDatetime
    target_type: StrictStr
    target_id: uuid.UUID
    details: ImmutableJSONObject = Field(default_factory=dict)
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @field_validator("event_type")
    @classmethod
    def validate_event_type(cls, value: AuditEventType | str) -> AuditEventType | str:
        if isinstance(value, AuditEventType):
            return value
        normalized = _validate_identifier_label(value, field_name="event_type")
        try:
            return AuditEventType(normalized)
        except ValueError:
            return normalized

    @field_validator("target_type")
    @classmethod
    def validate_target_type(cls, value: str) -> str:
        return _validate_identifier_label(value, field_name="target_type")


__all__ = [
    "AuditEventSnapshot",
    "AuditEventType",
    "RecordAuditEventCommand",
]
