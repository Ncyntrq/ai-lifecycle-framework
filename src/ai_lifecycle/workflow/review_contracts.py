"""Pure stage outcome and command contracts for Phase IX Human Review workflow coordination."""

import uuid
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, StrictStr, model_validator

from ai_lifecycle.common.immutable_json import ImmutableJSONObject
from ai_lifecycle.human_review.contracts import (
    ReviewDecisionType,
    ReviewTaskErrorInfo,
    ReviewTaskFailureCode,
    ReviewTaskStatus,
)
from ai_lifecycle.human_review.schemas import (
    ReviewCompletion,
    ReviewDecisionSnapshot,
    ReviewTaskSnapshot,
)
from ai_lifecycle.workflow.schemas import WorkflowSnapshot
from ai_lifecycle.workflow.state import WorkflowState


class _WorkflowReviewDTO(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )


class ReviewTaskCreationOutcome(_WorkflowReviewDTO):
    """Outcome of attempting to create a ReviewTask after Quality Gate PASS."""

    workflow: WorkflowSnapshot
    review_task: ReviewTaskSnapshot | None = None

    @model_validator(mode="after")
    def require_consistent_creation_outcome(self) -> Self:
        if self.review_task is not None:
            if (
                self.workflow.state is not WorkflowState.WAITING_FOR_REVIEW
                or self.workflow.completed_at is not None
                or self.workflow.failure_reason is not None
            ):
                raise ValueError(
                    "Successful review task creation requires Workflow WAITING_FOR_REVIEW "
                    "without completion or failure reason"
                )
            if self.review_task.status is not ReviewTaskStatus.PENDING:
                raise ValueError("Created ReviewTask must be in PENDING status")
        else:
            reason = self.workflow.failure_reason
            if (
                self.workflow.state is not WorkflowState.FAILED
                or self.workflow.completed_at is None
                or reason is None
                or reason.stage != "REVIEW_TASK_CREATION"
                or not isinstance(reason.code, ReviewTaskFailureCode)
            ):
                raise ValueError(
                    "Failed review task creation requires committed FAILED Workflow "
                    "with REVIEW_TASK_CREATION failure reason"
                )
            ReviewTaskErrorInfo(code=reason.code, message=reason.message)
        return self


class SubmitWorkflowReviewCommand(_WorkflowReviewDTO):
    """Command to record a human review decision via Workflow orchestration."""

    workflow_id: uuid.UUID
    review_task_id: uuid.UUID
    decision: ReviewDecisionType
    comment: StrictStr | None = None
    metadata: ImmutableJSONObject = Field(default_factory=dict)


class HumanReviewDecisionOutcome(_WorkflowReviewDTO):
    """Outcome of an atomic review decision and Workflow state transition."""

    workflow: WorkflowSnapshot
    review_task: ReviewTaskSnapshot
    review_decision: ReviewDecisionSnapshot

    @model_validator(mode="after")
    def require_consistent_decision_outcome(self) -> Self:
        ReviewCompletion(
            review_task=self.review_task,
            review_decision=self.review_decision,
        )
        if self.review_decision.decision is ReviewDecisionType.APPROVE:
            if self.workflow.state is not WorkflowState.APPROVED:
                raise ValueError("APPROVE decision requires Workflow APPROVED")
        elif self.review_decision.decision is ReviewDecisionType.REJECT:
            if self.workflow.state is not WorkflowState.REJECTED:
                raise ValueError("REJECT decision requires Workflow REJECTED")
        else:
            raise ValueError(f"Unsupported ReviewDecisionType: {self.review_decision.decision}")

        if (
            self.workflow.completed_at is None
            or self.workflow.completed_at != self.review_decision.decided_at
        ):
            raise ValueError("Workflow completed_at must match review_decision.decided_at")
        if self.workflow.failure_reason is not None:
            raise ValueError("Decided Workflow cannot carry failure_reason")
        return self


__all__ = [
    "HumanReviewDecisionOutcome",
    "ReviewTaskCreationOutcome",
    "SubmitWorkflowReviewCommand",
]
