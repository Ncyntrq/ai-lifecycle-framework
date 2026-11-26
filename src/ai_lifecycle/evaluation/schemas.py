import math
import uuid
from datetime import datetime
from typing import Annotated, Any, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
)

from ai_lifecycle.common.immutable_json import ImmutableJSONObject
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


class _PolicyDefinition(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", validate_default=True)

    policy_key: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
    ]
    version: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    source_plugin_registration_id: uuid.UUID | None = None
    conditions: Annotated[tuple[QualityGateCondition, ...], Field(min_length=1)]
    combination_rule: CombinationRule = CombinationRule.ALL
    metadata: ImmutableJSONObject = Field(default_factory=dict)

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
