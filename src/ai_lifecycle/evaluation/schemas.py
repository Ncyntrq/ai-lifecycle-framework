import math
import uuid
from collections.abc import Mapping
from datetime import datetime
from types import MappingProxyType
from typing import Annotated, Any, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StringConstraints,
    TypeAdapter,
    field_serializer,
    field_validator,
)

from ai_lifecycle.domain_contract import (
    CombinationRule,
    QualityGateCondition,
    QualityGatePolicySpec,
)
from ai_lifecycle.evaluation.contracts import (
    CompleteEvaluationCommand,
    CreateEvaluationRunCommand,
    EvaluatedCondition,
    EvaluateQualityGateCommand,
    EvaluationCompletion,
    EvaluationErrorInfo,
    EvaluationFailureCode,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    FailEvaluationCommand,
    MarkEvaluationRunningCommand,
    QualityGateDecision,
    QualityGateErrorInfo,
    QualityGateEvaluation,
    QualityGateFailureCode,
    QualityGateResultSnapshot,
)
from ai_lifecycle.evaluation.models import QualityGatePolicyStatus

_METADATA_ADAPTER = TypeAdapter(dict[str, JsonValue])


def _freeze_metadata(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({key: _freeze_metadata(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(_freeze_metadata(item) for item in value)
    return value


def _serialize_metadata(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {key: _serialize_metadata(item) for key, item in value.items()}
    if isinstance(value, tuple):
        return [_serialize_metadata(item) for item in value]
    return value


class _PolicyDefinition(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", validate_default=True)

    policy_key: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
    ]
    version: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    source_plugin_registration_id: uuid.UUID | None = None
    conditions: Annotated[tuple[QualityGateCondition, ...], Field(min_length=1)]
    combination_rule: CombinationRule = CombinationRule.ALL
    metadata: Mapping[str, Any] = Field(default_factory=dict)

    @field_validator("metadata", mode="after")
    @classmethod
    def freeze_metadata(cls, metadata: Mapping[str, Any]) -> Mapping[str, Any]:
        validated = _METADATA_ADAPTER.validate_python(metadata)
        return MappingProxyType({key: _freeze_metadata(value) for key, value in validated.items()})

    @field_serializer("metadata")
    def serialize_metadata(self, metadata: Mapping[str, Any]) -> dict[str, Any]:
        return {key: _serialize_metadata(value) for key, value in metadata.items()}

    @field_validator("conditions", mode="after")
    @classmethod
    def validate_conditions(
        cls, conditions: tuple[QualityGateCondition, ...]
    ) -> tuple[QualityGateCondition, ...]:
        # Revalidate Contract DTOs too: model_copy/model_construct can bypass validation.
        validated = tuple(
            QualityGateCondition.model_validate(condition.model_dump(warnings=False))
            for condition in conditions
        )
        for condition in validated:
            if not condition.metric.strip():
                raise ValueError("condition metric must be non-blank")
            if not math.isfinite(condition.threshold):
                raise ValueError("condition threshold must be a finite number")
        return validated


class RegisterQualityGatePolicyCommand(_PolicyDefinition):
    @classmethod
    def from_spec(
        cls,
        spec: QualityGatePolicySpec,
        *,
        source_plugin_registration_id: uuid.UUID | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Self:
        """Map the Domain Contract's policy_id (a logical key) to the Core policy_key."""
        return cls(
            policy_key=spec.policy_id,
            version=spec.version,
            source_plugin_registration_id=source_plugin_registration_id,
            conditions=spec.conditions,
            combination_rule=spec.combination_rule,
            metadata=metadata or {},
        )


class QualityGatePolicySnapshot(_PolicyDefinition):
    id: uuid.UUID
    status: QualityGatePolicyStatus
    created_at: datetime
    created_by: uuid.UUID


__all__ = [
    "CompleteEvaluationCommand",
    "CreateEvaluationRunCommand",
    "EvaluatedCondition",
    "EvaluateQualityGateCommand",
    "EvaluationCompletion",
    "EvaluationErrorInfo",
    "EvaluationFailureCode",
    "EvaluationResultSnapshot",
    "EvaluationRunSnapshot",
    "EvaluationRunStatus",
    "FailEvaluationCommand",
    "MarkEvaluationRunningCommand",
    "QualityGateDecision",
    "QualityGateErrorInfo",
    "QualityGateEvaluation",
    "QualityGateFailureCode",
    "QualityGatePolicySnapshot",
    "QualityGateResultSnapshot",
    "RegisterQualityGatePolicyCommand",
]
