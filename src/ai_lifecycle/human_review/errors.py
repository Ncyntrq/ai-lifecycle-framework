"""Domain errors for the Human Review module."""

import uuid


class HumanReviewError(Exception):
    """Base error for the Human Review module."""


class ReviewTaskNotFoundError(HumanReviewError):
    def __init__(self, review_task_id: uuid.UUID) -> None:
        self.review_task_id = review_task_id
        super().__init__(f"ReviewTask not found: {review_task_id}")


class ReviewDecisionNotFoundError(HumanReviewError):
    def __init__(self, review_decision_id: uuid.UUID) -> None:
        self.review_decision_id = review_decision_id
        super().__init__(f"ReviewDecision not found: {review_decision_id}")


class ReviewTaskNotEligibleError(HumanReviewError):
    def __init__(
        self,
        quality_gate_result_id: uuid.UUID | str = (
            "QualityGateResult is not eligible for ReviewTask creation"
        ),
    ) -> None:
        self.quality_gate_result_id = quality_gate_result_id
        if isinstance(quality_gate_result_id, uuid.UUID):
            super().__init__(
                f"QualityGateResult is not PASS and cannot create ReviewTask: "
                f"{quality_gate_result_id}"
            )
        else:
            super().__init__(quality_gate_result_id)


class DuplicateReviewTaskError(HumanReviewError):
    def __init__(self, quality_gate_result_id: uuid.UUID | str) -> None:
        self.quality_gate_result_id = quality_gate_result_id
        if isinstance(quality_gate_result_id, uuid.UUID):
            super().__init__(
                f"ReviewTask already exists for QualityGateResult: {quality_gate_result_id}"
            )
        else:
            super().__init__(quality_gate_result_id)


class ReviewTaskAlreadyCompletedError(HumanReviewError):
    def __init__(self, review_task_id: uuid.UUID | str) -> None:
        self.review_task_id = review_task_id
        if isinstance(review_task_id, uuid.UUID):
            super().__init__(f"ReviewTask is already COMPLETED: {review_task_id}")
        else:
            super().__init__(review_task_id)


class DuplicateReviewDecisionError(ReviewTaskAlreadyCompletedError):
    def __init__(self, review_task_id: uuid.UUID | str) -> None:
        self.review_task_id = review_task_id
        if isinstance(review_task_id, uuid.UUID):
            Exception.__init__(
                self, f"ReviewDecision already recorded for ReviewTask: {review_task_id}"
            )
        else:
            Exception.__init__(self, review_task_id)


class ReviewerMismatchError(HumanReviewError):
    """Command reviewer_id disagrees with the authenticated REVIEWER actor."""
