import math
import uuid
from collections.abc import Mapping
from datetime import datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StrictBool,
    StrictStr,
    TypeAdapter,
    field_serializer,
    field_validator,
    model_validator,
)

from ai_lifecycle.dataset.preprocessing_contracts import (
    PreprocessingErrorInfo,
    PreprocessingFailureCode,
)
from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.evaluation.contracts import (
    EvaluationErrorInfo,
    EvaluationFailureCode,
    QualityGateErrorInfo,
    QualityGateFailureCode,
)
from ai_lifecycle.human_review.contracts import (
    ReviewTaskErrorInfo,
    ReviewTaskFailureCode,
)
from ai_lifecycle.model_lifecycle.contracts import (
    ModelRegistrationErrorInfo,
    ModelRegistrationFailureCode,
    TrainingErrorInfo,
    TrainingFailureCode,
)
from ai_lifecycle.workflow.state import WorkflowState

_JSON_OBJECT = TypeAdapter(dict[str, JsonValue])


def _freeze_json(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze_json(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_json(item) for item in value)
    if isinstance(value, float) and not math.isfinite(value):
        raise ValueError("JSON numbers must be finite")
    return value


def _serialize_json(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _serialize_json(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_serialize_json(item) for item in value]
    return value


def _immutable_json_object(value: Mapping[str, Any]) -> Mapping[str, Any]:
    validated = _JSON_OBJECT.validate_python(_serialize_json(value))
    return MappingProxyType({key: _freeze_json(item) for key, item in validated.items()})


class _WorkflowDTO(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", validate_default=True)


class LifecycleConfig(_WorkflowDTO):
    validation_config: Mapping[str, Any]
    training_config: Mapping[str, Any]
    evaluation_config: Mapping[str, Any]
    preprocessing_config: Mapping[str, Any] | None = None

    @field_validator(
        "validation_config", "training_config", "evaluation_config", "preprocessing_config"
    )
    @classmethod
    def freeze_configuration(cls, value: Mapping[str, Any] | None) -> Mapping[str, Any] | None:
        return None if value is None else _immutable_json_object(value)

    @field_serializer(
        "validation_config", "training_config", "evaluation_config", "preprocessing_config"
    )
    def serialize_configuration(self, value: Mapping[str, Any] | None) -> dict[str, Any] | None:
        return (
            None if value is None else {key: _serialize_json(item) for key, item in value.items()}
        )

    @property
    def preprocessing_enabled(self) -> bool:
        return self.preprocessing_config is not None

    @property
    def required_capabilities(self) -> tuple[PluginCapability, ...]:
        preprocessing = (PluginCapability.PREPROCESSING,) if self.preprocessing_enabled else ()
        return (
            PluginCapability.VALIDATION,
            *preprocessing,
            PluginCapability.TRAINING,
            PluginCapability.EVALUATION,
        )


class _WorkflowContext(_WorkflowDTO):
    source_dataset_version_id: uuid.UUID
    evaluation_dataset_version_id: uuid.UUID
    plugin_registration_id: uuid.UUID
    quality_gate_policy_id: uuid.UUID
    metadata: Mapping[str, Any] = Field(default_factory=dict)

    @field_validator("metadata")
    @classmethod
    def freeze_metadata(cls, value: Mapping[str, Any]) -> Mapping[str, Any]:
        return _immutable_json_object(value)

    @field_serializer("metadata")
    def serialize_metadata(self, value: Mapping[str, Any]) -> dict[str, Any]:
        return {key: _serialize_json(item) for key, item in value.items()}


class CreateWorkflowCommand(_WorkflowContext):
    lifecycle_config: LifecycleConfig


class PreExecutionFailureCode(StrEnum):
    SOURCE_DATASET_UNAVAILABLE = "SOURCE_DATASET_UNAVAILABLE"
    EVALUATION_DATASET_UNAVAILABLE = "EVALUATION_DATASET_UNAVAILABLE"
    PLUGIN_UNAVAILABLE = "PLUGIN_UNAVAILABLE"
    CAPABILITY_UNAVAILABLE = "CAPABILITY_UNAVAILABLE"
    POLICY_UNAVAILABLE = "POLICY_UNAVAILABLE"
    CONFIGURATION_INVALID = "CONFIGURATION_INVALID"
    PINNED_CONTEXT_MISMATCH = "PINNED_CONTEXT_MISMATCH"


class ValidationFailureCode(StrEnum):
    INPUT_UNAVAILABLE = "VALIDATION_INPUT_UNAVAILABLE"
    PLUGIN_UNAVAILABLE = "VALIDATION_PLUGIN_UNAVAILABLE"
    CONTEXT_INVALID = "VALIDATION_CONTEXT_INVALID"
    EXECUTION_FAILED = "VALIDATION_EXECUTION_FAILED"
    OUTPUT_INVALID = "VALIDATION_OUTPUT_INVALID"


class WorkflowFailureReason(_WorkflowDTO):
    code: (
        PreExecutionFailureCode
        | ValidationFailureCode
        | PreprocessingFailureCode
        | TrainingFailureCode
        | ModelRegistrationFailureCode
        | EvaluationFailureCode
        | QualityGateFailureCode
        | ReviewTaskFailureCode
    )
    stage: Literal[
        "PRE_EXECUTION",
        "VALIDATION",
        "PREPROCESSING",
        "TRAINING",
        "MODEL_REGISTRATION",
        "EVALUATION",
        "QUALITY_GATE",
        "REVIEW_TASK_CREATION",
    ] = "PRE_EXECUTION"
    message: str
    required_capability: PluginCapability | None = None

    @model_validator(mode="after")
    def require_stage_code_agreement(self) -> Self:
        expected_stage = (
            "VALIDATION"
            if isinstance(self.code, ValidationFailureCode)
            else "PREPROCESSING"
            if isinstance(self.code, PreprocessingFailureCode)
            else "TRAINING"
            if isinstance(self.code, TrainingFailureCode)
            else "MODEL_REGISTRATION"
            if isinstance(self.code, ModelRegistrationFailureCode)
            else "EVALUATION"
            if isinstance(self.code, EvaluationFailureCode)
            else "QUALITY_GATE"
            if isinstance(self.code, QualityGateFailureCode)
            else "REVIEW_TASK_CREATION"
            if isinstance(self.code, ReviewTaskFailureCode)
            else "PRE_EXECUTION"
        )
        if self.stage != expected_stage:
            raise ValueError("Failure code must belong to its execution stage")
        if isinstance(self.code, PreprocessingFailureCode):
            PreprocessingErrorInfo(code=self.code, message=self.message)
        elif isinstance(self.code, TrainingFailureCode):
            TrainingErrorInfo(code=self.code, message=self.message)
        elif isinstance(self.code, ModelRegistrationFailureCode):
            ModelRegistrationErrorInfo(code=self.code, message=self.message)
        elif isinstance(self.code, EvaluationFailureCode):
            EvaluationErrorInfo(code=self.code, message=self.message)
        elif isinstance(self.code, QualityGateFailureCode):
            QualityGateErrorInfo(code=self.code, message=self.message)
        elif isinstance(self.code, ReviewTaskFailureCode):
            ReviewTaskErrorInfo(code=self.code, message=self.message)
        return self


class WorkflowSnapshot(_WorkflowContext):
    id: uuid.UUID
    # Preserve even structurally invalid historical configuration on a FAILED attempt.
    lifecycle_config: JsonValue
    initiated_by: uuid.UUID
    state: WorkflowState
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    failure_reason: WorkflowFailureReason | None

    @field_validator("lifecycle_config", mode="before")
    @classmethod
    def normalize_configuration(cls, value: Any) -> Any:
        return _serialize_json(value)

    @field_validator("lifecycle_config", mode="after")
    @classmethod
    def freeze_configuration(cls, value: JsonValue) -> Any:
        return _freeze_json(value)

    @field_serializer("lifecycle_config")
    def serialize_configuration(self, value: Any) -> Any:
        return _serialize_json(value)


class _ValidationEvidence(_WorkflowDTO):
    valid: StrictBool
    violations: tuple[StrictStr, ...] = ()
    warnings: tuple[StrictStr, ...] = ()
    summary: StrictStr
    metadata: Mapping[str, Any] = Field(default_factory=dict)

    @field_validator("metadata")
    @classmethod
    def freeze_metadata(cls, value: Mapping[str, Any]) -> Mapping[str, Any]:
        return _immutable_json_object(value)

    @field_serializer("metadata")
    def serialize_metadata(self, value: Mapping[str, Any]) -> dict[str, Any]:
        return {key: _serialize_json(item) for key, item in value.items()}

    @model_validator(mode="after")
    def require_consistent_validity_and_violations(self) -> Self:
        if self.valid and self.violations:
            raise ValueError("Validation evidence cannot be valid=True with blocking violations")
        return self


class ValidationResultSnapshot(_ValidationEvidence):
    id: uuid.UUID
    workflow_id: uuid.UUID
    created_at: datetime


class ValidationExecutionOutcome(_WorkflowDTO):
    workflow: WorkflowSnapshot
    validation_result: ValidationResultSnapshot | None
