"""Pure frozen DTOs, snapshots, and evidence projections for Human Review."""

import uuid
from typing import Self

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictStr, model_validator

from ai_lifecycle.common.immutable_json import ImmutableJSONObject
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.evaluation.contracts import (
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    QualityGateDecision,
    QualityGateResultSnapshot,
)
from ai_lifecycle.evaluation.schemas import QualityGatePolicySnapshot
from ai_lifecycle.human_review.contracts import ReviewDecisionType, ReviewTaskStatus
from ai_lifecycle.model_lifecycle.snapshots import ModelVersionSnapshot, TrainingRunSnapshot
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot


class _HumanReviewDTO(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )


class CreateReviewTaskCommand(_HumanReviewDTO):
    quality_gate_result_id: uuid.UUID
    metadata: ImmutableJSONObject = Field(default_factory=dict)


class RecordReviewDecisionCommand(_HumanReviewDTO):
    review_task_id: uuid.UUID
    decision: ReviewDecisionType
    reviewer_id: uuid.UUID
    comment: StrictStr | None = None
    metadata: ImmutableJSONObject = Field(default_factory=dict)


class ReviewTaskSnapshot(_HumanReviewDTO):
    id: uuid.UUID
    quality_gate_result_id: uuid.UUID
    status: ReviewTaskStatus
    created_at: AwareDatetime
    completed_at: AwareDatetime | None = None
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @model_validator(mode="after")
    def require_consistent_completion(self) -> Self:
        completed = self.status is ReviewTaskStatus.COMPLETED
        if completed != (self.completed_at is not None):
            raise ValueError(
                "ReviewTask status COMPLETED requires completed_at and PENDING forbids it"
            )
        if self.completed_at is not None and self.completed_at < self.created_at:
            raise ValueError("ReviewTask completed_at cannot precede created_at")
        return self


class ReviewDecisionSnapshot(_HumanReviewDTO):
    id: uuid.UUID
    review_task_id: uuid.UUID
    decision: ReviewDecisionType
    reviewer_id: uuid.UUID
    decided_at: AwareDatetime
    comment: StrictStr | None = None
    metadata: ImmutableJSONObject = Field(default_factory=dict)


class ReviewCompletion(_HumanReviewDTO):
    review_task: ReviewTaskSnapshot
    review_decision: ReviewDecisionSnapshot

    @model_validator(mode="after")
    def require_completed_and_matching_task(self) -> Self:
        if (
            self.review_task.status is not ReviewTaskStatus.COMPLETED
            or self.review_decision.review_task_id != self.review_task.id
        ):
            raise ValueError(
                "ReviewCompletion requires COMPLETED ReviewTask and matching review_task_id"
            )
        return self


class ReviewTaskEvidenceView(_HumanReviewDTO):
    review_task: ReviewTaskSnapshot
    review_decision: ReviewDecisionSnapshot | None = None
    workflow_id: uuid.UUID
    quality_gate_result: QualityGateResultSnapshot
    quality_gate_policy: QualityGatePolicySnapshot
    evaluation_result: EvaluationResultSnapshot
    evaluation_run: EvaluationRunSnapshot
    model_version: ModelVersionSnapshot
    training_run: TrainingRunSnapshot
    source_dataset_version: DatasetVersionSnapshot
    evaluation_dataset_version: DatasetVersionSnapshot
    plugin_registration: PluginRegistrationSnapshot

    @model_validator(mode="after")
    def require_consistent_provenance_chain(self) -> Self:
        if self.review_task.status is ReviewTaskStatus.PENDING:
            if self.review_decision is not None:
                raise ValueError("PENDING ReviewTask must not have a ReviewDecision")
        else:
            if self.review_decision is None:
                raise ValueError("COMPLETED ReviewTask requires a ReviewDecision")
            ReviewCompletion(review_task=self.review_task, review_decision=self.review_decision)

        if self.quality_gate_result.decision is not QualityGateDecision.PASS:
            raise ValueError("ReviewTaskEvidenceView requires a PASS QualityGateResult")
        if self.review_task.quality_gate_result_id != self.quality_gate_result.id:
            raise ValueError("ReviewTask must reference quality_gate_result.id")
        if self.quality_gate_result.quality_gate_policy_id != self.quality_gate_policy.id:
            raise ValueError("QualityGateResult must reference quality_gate_policy.id")
        if self.quality_gate_result.evaluation_result_id != self.evaluation_result.id:
            raise ValueError("QualityGateResult must reference evaluation_result.id")
        if self.evaluation_result.evaluation_run_id != self.evaluation_run.id:
            raise ValueError("EvaluationResult must reference evaluation_run.id")
        if self.evaluation_run.model_version_id != self.model_version.id:
            raise ValueError("EvaluationRun must reference model_version.id")
        if self.model_version.training_run_id != self.training_run.id:
            raise ValueError("ModelVersion must reference training_run.id")
        if (
            self.evaluation_run.workflow_id != self.workflow_id
            or self.training_run.workflow_id != self.workflow_id
        ):
            raise ValueError("Evidence entities must share the same workflow_id")
        if self.training_run.source_dataset_version_id != self.source_dataset_version.id:
            raise ValueError("TrainingRun must reference source_dataset_version.id")
        if self.evaluation_run.evaluation_dataset_version_id != self.evaluation_dataset_version.id:
            raise ValueError("EvaluationRun must reference evaluation_dataset_version.id")
        if (
            self.training_run.plugin_registration_id != self.plugin_registration.id
            or self.evaluation_run.plugin_registration_id != self.plugin_registration.id
        ):
            raise ValueError("Execution runs must reference plugin_registration.id")
        return self


__all__ = [
    "CreateReviewTaskCommand",
    "RecordReviewDecisionCommand",
    "ReviewCompletion",
    "ReviewDecisionSnapshot",
    "ReviewTaskEvidenceView",
    "ReviewTaskSnapshot",
]
