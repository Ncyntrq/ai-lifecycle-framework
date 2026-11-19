"""Pure stage outcome contracts for Phase VIII Evaluation and Quality Gate coordination."""

import math
from collections.abc import Mapping
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

from ai_lifecycle.evaluation.contracts import (
    EvaluationCompletion,
    EvaluationErrorInfo,
    EvaluationFailureCode,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    QualityGateDecision,
    QualityGateErrorInfo,
    QualityGateFailureCode,
    QualityGateResultSnapshot,
)
from ai_lifecycle.workflow.schemas import LifecycleConfig, WorkflowSnapshot
from ai_lifecycle.workflow.state import WorkflowState


def _same_json_value(left: Any, right: Any) -> bool:
    """Compare validated JSON structurally without Python's bool/number coercion."""
    if isinstance(left, Mapping) and isinstance(right, Mapping):
        return left.keys() == right.keys() and all(
            isinstance(key, str) and _same_json_value(left[key], right[key]) for key in left
        )
    if isinstance(left, (list, tuple)) and isinstance(right, (list, tuple)):
        return len(left) == len(right) and all(
            _same_json_value(a, b) for a, b in zip(left, right, strict=True)
        )
    return (
        type(left) is type(right)
        and type(left) in (type(None), bool, int, float, str)
        and (not isinstance(left, float) or math.isfinite(left))
        and bool(left == right)
    )


class EvaluationExecutionOutcome(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )

    workflow: WorkflowSnapshot
    evaluation_run: EvaluationRunSnapshot | None = None
    evaluation_result: EvaluationResultSnapshot | None = None

    @model_validator(mode="after")
    def require_consistent_outcome(self) -> Self:
        configuration = LifecycleConfig.model_validate(self.workflow.lifecycle_config)
        if self.evaluation_run is not None:
            if (
                self.evaluation_run.workflow_id != self.workflow.id
                or self.evaluation_run.evaluation_dataset_version_id
                != self.workflow.evaluation_dataset_version_id
                or self.evaluation_run.plugin_registration_id
                != self.workflow.plugin_registration_id
            ):
                raise ValueError(
                    "Evaluation outcome must preserve exact Workflow/dataset/plugin identity"
                )
            if not _same_json_value(
                self.evaluation_run.evaluation_config, configuration.evaluation_config
            ):
                raise ValueError("EvaluationRun configuration must match pinned Workflow config")
            if (
                self.workflow.source_dataset_version_id
                != self.workflow.evaluation_dataset_version_id
                and self.evaluation_run.prepared_data_artifact_id is not None
            ):
                raise ValueError(
                    "EvaluationRun prepared_data_artifact_id must be None when source != evaluation"
                )
            if (
                not configuration.preprocessing_enabled
                and self.evaluation_run.prepared_data_artifact_id is not None
            ):
                raise ValueError(
                    "EvaluationRun prepared_data_artifact_id must be None when "
                    "preprocessing is disabled"
                )

        if self.evaluation_result is not None:
            if (
                self.evaluation_run is None
                or self.workflow.state is not WorkflowState.IN_PROGRESS
                or self.workflow.failure_reason is not None
                or self.workflow.completed_at is not None
            ):
                raise ValueError("Successful evaluation leaves Workflow IN_PROGRESS")
            EvaluationCompletion(
                evaluation_run=self.evaluation_run,
                evaluation_result=self.evaluation_result,
            )
            if (
                self.workflow.source_dataset_version_id
                == self.workflow.evaluation_dataset_version_id
                and configuration.preprocessing_enabled
                and self.evaluation_run.prepared_data_artifact_id is None
            ):
                raise ValueError(
                    "Same-dataset evaluation with preprocessing enabled must reference "
                    "PreparedDataArtifact"
                )
        else:
            reason = self.workflow.failure_reason
            if (
                self.workflow.state is not WorkflowState.FAILED
                or self.workflow.completed_at is None
                or reason is None
                or reason.stage != "EVALUATION"
                or not isinstance(reason.code, EvaluationFailureCode)
            ):
                raise ValueError("Failed evaluation requires committed EVALUATION failure reason")
            if self.evaluation_run is not None:
                if (
                    self.evaluation_run.status is not EvaluationRunStatus.FAILED
                    or self.evaluation_run.error_info is None
                ):
                    raise ValueError(
                        "Failed evaluation outcome requires FAILED EvaluationRun evidence"
                    )
                if (
                    reason.code != self.evaluation_run.error_info.code
                    or reason.message != self.evaluation_run.error_info.message
                ):
                    raise ValueError("Workflow and EvaluationRun failure diagnostics must agree")
        return self


class EvaluationInvalidConfigurationOutcome(BaseModel):
    """R1 Option 2 committed technical-failure variant for malformed historical config."""

    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )

    workflow: WorkflowSnapshot

    @model_validator(mode="after")
    def require_malformed_committed_failure(self) -> Self:
        reason = self.workflow.failure_reason
        if (
            self.workflow.state is not WorkflowState.FAILED
            or self.workflow.completed_at is None
            or reason is None
            or reason.stage != "EVALUATION"
            or reason.code is not EvaluationFailureCode.CONTEXT_INVALID
        ):
            raise ValueError(
                "Malformed configuration outcome requires committed FAILED EVALUATION reason"
            )
        EvaluationErrorInfo(
            code=EvaluationFailureCode.CONTEXT_INVALID,
            message=reason.message,
        )
        try:
            LifecycleConfig.model_validate(self.workflow.lifecycle_config)
        except (ValidationError, ValueError, TypeError):
            return self
        raise ValueError("Valid lifecycle configuration must use EvaluationExecutionOutcome")


EvaluationStageOutcome = EvaluationExecutionOutcome | EvaluationInvalidConfigurationOutcome


class QualityGateExecutionOutcome(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )

    workflow: WorkflowSnapshot
    evaluation_run: EvaluationRunSnapshot | None = None
    evaluation_result: EvaluationResultSnapshot | None = None
    quality_gate_result: QualityGateResultSnapshot | None = None

    @model_validator(mode="after")
    def require_consistent_gate_outcome(self) -> Self:
        if self.evaluation_run is not None and self.evaluation_run.workflow_id != self.workflow.id:
            raise ValueError("QualityGateExecutionOutcome evaluation_run must belong to Workflow")
        if self.evaluation_result is not None and self.evaluation_run is not None:
            EvaluationCompletion(
                evaluation_run=self.evaluation_run,
                evaluation_result=self.evaluation_result,
            )

        if self.quality_gate_result is not None:
            if (
                self.quality_gate_result.quality_gate_policy_id
                != self.workflow.quality_gate_policy_id
            ):
                raise ValueError(
                    "QualityGateResult policy must match Workflow pinned quality_gate_policy_id"
                )
            if (
                self.evaluation_result is not None
                and self.quality_gate_result.evaluation_result_id != self.evaluation_result.id
            ):
                raise ValueError("QualityGateResult must reference exact EvaluationResult")
            if self.quality_gate_result.decision is QualityGateDecision.PASS:
                if (
                    self.workflow.state is not WorkflowState.IN_PROGRESS
                    or self.workflow.completed_at is not None
                    or self.workflow.failure_reason is not None
                ):
                    raise ValueError(
                        "PASS QualityGateResult must leave Workflow IN_PROGRESS without failure"
                    )
            else:
                if (
                    self.workflow.state is not WorkflowState.GATE_FAILED
                    or self.workflow.completed_at is None
                    or self.workflow.failure_reason is not None
                ):
                    raise ValueError(
                        "FAIL QualityGateResult must transition Workflow to GATE_FAILED "
                        "without technical failure_reason"
                    )
        else:
            reason = self.workflow.failure_reason
            if (
                self.workflow.state is not WorkflowState.FAILED
                or self.workflow.completed_at is None
                or reason is None
                or reason.stage != "QUALITY_GATE"
                or not isinstance(reason.code, QualityGateFailureCode)
            ):
                raise ValueError(
                    "Technical Quality Gate failure requires zero QualityGateResult and "
                    "committed QUALITY_GATE failure reason"
                )
            QualityGateErrorInfo(code=reason.code, message=reason.message)
        return self
