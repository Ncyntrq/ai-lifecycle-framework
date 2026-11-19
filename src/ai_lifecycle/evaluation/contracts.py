"""Pure Evaluation and Quality Gate contracts; zero Workflow or persistence imports."""

import math
import uuid
from collections.abc import Mapping
from enum import StrEnum
from types import MappingProxyType
from typing import Annotated, Any, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    PlainValidator,
    StrictBool,
    StrictStr,
    field_validator,
    model_validator,
)

from ai_lifecycle.common.immutable_json import ImmutableJSONObject, json_object_value
from ai_lifecycle.domain_contract import ArtifactDescriptor, ComparisonOperator


class _EvaluationDTO(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )


class EvaluationRunStatus(StrEnum):
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class QualityGateDecision(StrEnum):
    PASS = "PASS"
    FAIL = "FAIL"


class EvaluationFailureCode(StrEnum):
    INPUT_UNAVAILABLE = "EVALUATION_INPUT_UNAVAILABLE"
    MODEL_UNAVAILABLE = "EVALUATION_MODEL_UNAVAILABLE"
    PLUGIN_UNAVAILABLE = "EVALUATION_PLUGIN_UNAVAILABLE"
    CONTEXT_INVALID = "EVALUATION_CONTEXT_INVALID"
    PREPARATION_FAILED = "EVALUATION_PREPARATION_FAILED"
    EXECUTION_FAILED = "EVALUATION_EXECUTION_FAILED"
    OUTPUT_INVALID = "EVALUATION_OUTPUT_INVALID"
    ARTIFACT_INVALID = "EVALUATION_ARTIFACT_INVALID"
    RESULT_PERSISTENCE_FAILED = "EVALUATION_RESULT_PERSISTENCE_FAILED"


_EVALUATION_SAFE_MESSAGES: dict[EvaluationFailureCode, str] = {
    EvaluationFailureCode.INPUT_UNAVAILABLE: "Evaluation input data is unavailable.",
    EvaluationFailureCode.MODEL_UNAVAILABLE: "Evaluated ModelVersion artifact is unavailable.",
    EvaluationFailureCode.PLUGIN_UNAVAILABLE: "Evaluation plugin is unavailable.",
    EvaluationFailureCode.CONTEXT_INVALID: "Evaluation context is invalid.",
    EvaluationFailureCode.PREPARATION_FAILED: "Evaluation preparation failed.",
    EvaluationFailureCode.EXECUTION_FAILED: "Evaluation capability execution failed.",
    EvaluationFailureCode.OUTPUT_INVALID: "Evaluation output is invalid.",
    EvaluationFailureCode.ARTIFACT_INVALID: "Evaluation artifact is invalid.",
    EvaluationFailureCode.RESULT_PERSISTENCE_FAILED: "Evaluation result persistence failed.",
}


class EvaluationErrorInfo(_EvaluationDTO):
    """Persistable evaluation diagnostics contain only a code and its fixed safe message."""

    code: EvaluationFailureCode
    message: StrictStr

    @classmethod
    def for_code(cls, code: EvaluationFailureCode) -> Self:
        return cls(code=code, message=_EVALUATION_SAFE_MESSAGES[code])

    @model_validator(mode="after")
    def require_safe_message(self) -> Self:
        if self.message != _EVALUATION_SAFE_MESSAGES[self.code]:
            raise ValueError("Evaluation diagnostics require the fixed safe message")
        return self


class QualityGateFailureCode(StrEnum):
    POLICY_UNAVAILABLE = "QUALITY_GATE_POLICY_UNAVAILABLE"
    EVIDENCE_UNAVAILABLE = "QUALITY_GATE_EVIDENCE_UNAVAILABLE"
    METRIC_MISSING = "QUALITY_GATE_METRIC_MISSING"
    EVALUATION_INVALID = "QUALITY_GATE_EVALUATION_INVALID"


_QUALITY_GATE_SAFE_MESSAGES: dict[QualityGateFailureCode, str] = {
    QualityGateFailureCode.POLICY_UNAVAILABLE: "Pinned QualityGatePolicy is unavailable.",
    QualityGateFailureCode.EVIDENCE_UNAVAILABLE: (
        "Required EvaluationResult evidence is unavailable."
    ),
    QualityGateFailureCode.METRIC_MISSING: (
        "Required QualityGatePolicy metric is missing or non-finite."
    ),
    QualityGateFailureCode.EVALUATION_INVALID: "Quality Gate policy evaluation is invalid.",
}


class QualityGateErrorInfo(_EvaluationDTO):
    """Persistable Quality Gate diagnostics contain only a code and its fixed safe message."""

    code: QualityGateFailureCode
    message: StrictStr

    @classmethod
    def for_code(cls, code: QualityGateFailureCode) -> Self:
        return cls(code=code, message=_QUALITY_GATE_SAFE_MESSAGES[code])

    @model_validator(mode="after")
    def require_safe_message(self) -> Self:
        if self.message != _QUALITY_GATE_SAFE_MESSAGES[self.code]:
            raise ValueError("Quality Gate diagnostics require the fixed safe message")
        return self


def _validate_finite_float(value: Any, *, label: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{label} must be a finite number")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(f"{label} must be a finite number")
    return numeric


def _validate_metrics_map(value: Any) -> Mapping[str, float]:
    if not isinstance(value, Mapping):
        raise ValueError("Evaluation metrics must be a mapping")
    if not value:
        raise ValueError("Evaluation metrics must be non-empty")
    normalized: dict[str, float] = {}
    for key, raw in value.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Evaluation metric names must be non-blank strings")
        normalized[key] = _validate_finite_float(raw, label=f"Metric '{key}'")
    return MappingProxyType(normalized)


def _serialize_metrics_map(value: Mapping[str, float]) -> dict[str, float]:
    return {str(key): float(item) for key, item in value.items()}


ImmutableMetricsMap = Annotated[
    Mapping[str, float],
    PlainValidator(_validate_metrics_map),
    PlainSerializer(_serialize_metrics_map, return_type=dict[str, float]),
]


def _validate_artifact_descriptor(item: Any) -> ArtifactDescriptor:
    raw = item.model_dump(warnings=False) if isinstance(item, ArtifactDescriptor) else item
    checked = ArtifactDescriptor.model_validate(raw)
    if not checked.artifact_ref.strip():
        raise ValueError("Evaluation artifact_ref must be non-blank")
    if checked.artifact_hash is not None and not checked.artifact_hash.strip():
        raise ValueError("Evaluation artifact_hash must be non-blank when provided")
    detached_metadata = json_object_value(checked.metadata)
    if not isinstance(detached_metadata, dict):
        raise ValueError("Evaluation artifact descriptor metadata must be a JSON object")
    return ArtifactDescriptor(
        artifact_ref=checked.artifact_ref,
        artifact_hash=checked.artifact_hash,
        metadata=detached_metadata,
    )


def _compare_values(observed_value: float, operator: ComparisonOperator, threshold: float) -> bool:
    if operator is ComparisonOperator.GREATER_THAN_OR_EQUAL:
        return observed_value >= threshold
    if operator is ComparisonOperator.GREATER_THAN:
        return observed_value > threshold
    if operator is ComparisonOperator.LESS_THAN_OR_EQUAL:
        return observed_value <= threshold
    if operator is ComparisonOperator.LESS_THAN:
        return observed_value < threshold
    if operator is ComparisonOperator.EQUAL:
        return observed_value == threshold
    raise ValueError(f"Unsupported ComparisonOperator: {operator!r}")


class _EvaluationRunContext(_EvaluationDTO):
    workflow_id: uuid.UUID
    model_version_id: uuid.UUID
    evaluation_dataset_version_id: uuid.UUID
    prepared_data_artifact_id: uuid.UUID | None = None
    plugin_registration_id: uuid.UUID
    evaluation_config: ImmutableJSONObject
    metadata: ImmutableJSONObject = Field(default_factory=dict)


class CreateEvaluationRunCommand(_EvaluationRunContext):
    pass


class MarkEvaluationRunningCommand(_EvaluationDTO):
    evaluation_run_id: uuid.UUID


class CompleteEvaluationCommand(_EvaluationDTO):
    evaluation_run_id: uuid.UUID
    metrics: ImmutableMetricsMap
    summary: StrictStr
    artifact_refs: tuple[ArtifactDescriptor, ...] = ()
    output_metadata: ImmutableJSONObject = Field(default_factory=dict)

    @field_validator("artifact_refs", mode="before")
    @classmethod
    def normalize_artifact_refs(cls, value: Any) -> tuple[ArtifactDescriptor, ...]:
        if isinstance(value, (list, tuple)):
            return tuple(_validate_artifact_descriptor(item) for item in value)
        raise ValueError("artifact_refs must be a sequence of ArtifactDescriptor items")


class FailEvaluationCommand(_EvaluationDTO):
    evaluation_run_id: uuid.UUID
    error_info: EvaluationErrorInfo


class EvaluationRunSnapshot(_EvaluationRunContext):
    id: uuid.UUID
    status: EvaluationRunStatus
    started_at: AwareDatetime | None
    completed_at: AwareDatetime | None
    error_info: EvaluationErrorInfo | None

    @model_validator(mode="after")
    def require_consistent_evidence(self) -> Self:
        terminal = self.status in {EvaluationRunStatus.SUCCEEDED, EvaluationRunStatus.FAILED}
        if terminal != (self.completed_at is not None):
            raise ValueError("Only terminal evaluation runs have completed_at")
        if self.status is EvaluationRunStatus.CREATED and self.started_at is not None:
            raise ValueError("CREATED evaluation runs have no admission timestamp")
        if self.status in {EvaluationRunStatus.RUNNING, EvaluationRunStatus.SUCCEEDED}:
            if self.started_at is None:
                raise ValueError("Admitted evaluation runs require started_at")
        if self.started_at is not None and self.completed_at is not None:
            if self.completed_at < self.started_at:
                raise ValueError("Completion cannot precede admission")
        if (self.status is EvaluationRunStatus.FAILED) != (self.error_info is not None):
            raise ValueError("Only FAILED evaluation runs have error_info")
        return self


class EvaluationResultSnapshot(_EvaluationDTO):
    id: uuid.UUID
    evaluation_run_id: uuid.UUID
    metrics: ImmutableMetricsMap
    summary: StrictStr
    artifact_refs: tuple[ArtifactDescriptor, ...] = ()
    created_at: AwareDatetime
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @field_validator("artifact_refs", mode="before")
    @classmethod
    def normalize_artifact_refs(cls, value: Any) -> tuple[ArtifactDescriptor, ...]:
        if isinstance(value, (list, tuple)):
            return tuple(_validate_artifact_descriptor(item) for item in value)
        raise ValueError("artifact_refs must be a sequence of ArtifactDescriptor items")


class EvaluationCompletion(_EvaluationDTO):
    evaluation_run: EvaluationRunSnapshot
    evaluation_result: EvaluationResultSnapshot

    @model_validator(mode="after")
    def require_success_and_provenance(self) -> Self:
        if (
            self.evaluation_run.status is not EvaluationRunStatus.SUCCEEDED
            or self.evaluation_result.evaluation_run_id != self.evaluation_run.id
        ):
            raise ValueError(
                "EvaluationCompletion requires SUCCEEDED status and matching evaluation_run_id"
            )
        return self


class EvaluatedCondition(_EvaluationDTO):
    metric: StrictStr
    operator: ComparisonOperator
    threshold: float
    observed_value: float
    passed: StrictBool

    @field_validator("metric")
    @classmethod
    def require_non_blank_metric(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("EvaluatedCondition metric must be non-blank")
        return value

    @field_validator("threshold", "observed_value", mode="before")
    @classmethod
    def require_finite_numbers(cls, value: Any) -> float:
        return _validate_finite_float(value, label="EvaluatedCondition numeric value")

    @model_validator(mode="after")
    def require_consistent_pass_outcome(self) -> Self:
        expected = _compare_values(self.observed_value, self.operator, self.threshold)
        if self.passed != expected:
            raise ValueError("EvaluatedCondition passed flag does not match operator comparison")
        return self


class EvaluateQualityGateCommand(_EvaluationDTO):
    evaluation_result_id: uuid.UUID
    quality_gate_policy_id: uuid.UUID
    metadata: ImmutableJSONObject = Field(default_factory=dict)


class QualityGateResultSnapshot(_EvaluationDTO):
    id: uuid.UUID
    evaluation_result_id: uuid.UUID
    quality_gate_policy_id: uuid.UUID
    decision: QualityGateDecision
    evaluated_conditions: Annotated[tuple[EvaluatedCondition, ...], Field(min_length=1)]
    created_at: AwareDatetime
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @model_validator(mode="after")
    def require_consistent_decision(self) -> Self:
        expected = (
            QualityGateDecision.PASS
            if all(condition.passed for condition in self.evaluated_conditions)
            else QualityGateDecision.FAIL
        )
        if self.decision is not expected:
            raise ValueError("QualityGateResult decision does not match evaluated_conditions")
        return self


class QualityGateEvaluation(_EvaluationDTO):
    quality_gate_result: QualityGateResultSnapshot

    @property
    def decision(self) -> QualityGateDecision:
        return self.quality_gate_result.decision

    @property
    def evaluated_conditions(self) -> tuple[EvaluatedCondition, ...]:
        return self.quality_gate_result.evaluated_conditions
