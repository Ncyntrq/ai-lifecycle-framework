import uuid


class WorkflowError(Exception):
    """Base error for Workflow command/query failures."""


class WorkflowNotFoundError(WorkflowError):
    def __init__(self, workflow_id: uuid.UUID) -> None:
        super().__init__(f"Workflow not found: {workflow_id}")


class WorkflowOwnershipError(WorkflowError):
    def __init__(self, workflow_id: uuid.UUID) -> None:
        super().__init__(f"Only the initiating actor may execute Workflow: {workflow_id}")


class ValidationNotAllowedError(WorkflowError):
    """The Workflow state does not permit a new validation invocation."""


class ValidationAlreadyRecordedError(WorkflowError):
    """Official validation evidence already exists."""


class ValidationInProgressError(WorkflowError):
    """Another invocation in this process owns the Workflow execution guard."""


class ValidationCapacityError(WorkflowError):
    """The bounded process execution guard has no free capacity."""


class ValidationContextChangedError(WorkflowError):
    """Pinned Workflow context changed while the plugin was executing."""


class ValidationResultNotFoundError(WorkflowError):
    def __init__(self, result_id: uuid.UUID) -> None:
        super().__init__(f"ValidationResult not found: {result_id}")


class PreprocessingNotAllowedError(WorkflowError):
    """The Workflow state or prerequisites do not permit preprocessing."""


class PreprocessingAlreadyRecordedError(WorkflowError):
    """Official preprocessing evidence already exists for this Workflow."""


class PreprocessingContextChangedError(WorkflowError):
    """Pinned Workflow, dataset, plugin, or operation context changed mid-stage."""


class TrainingNotAllowedError(WorkflowError):
    """The Workflow state or prerequisites do not permit training."""


class TrainingAlreadyRecordedError(WorkflowError):
    """Official training evidence already exists for this Workflow."""


class TrainingInProgressError(WorkflowError):
    """Another invocation in this process owns the Workflow training execution guard."""


class TrainingCapacityError(WorkflowError):
    """The bounded process training execution guard has no free capacity."""


class TrainingContextChangedError(WorkflowError):
    """Pinned Workflow, dataset, plugin, or training context changed mid-stage."""


class EvaluationNotAllowedError(WorkflowError):
    """The Workflow state or prerequisites do not permit evaluation."""


class EvaluationAlreadyRecordedError(WorkflowError):
    """Official evaluation evidence already exists for this Workflow."""


class EvaluationInProgressError(WorkflowError):
    """Another invocation in this process owns the Workflow evaluation execution guard."""


class EvaluationCapacityError(WorkflowError):
    """The bounded process evaluation execution guard has no free capacity."""


class EvaluationContextChangedError(WorkflowError):
    """Pinned Workflow, model, dataset, plugin, or evaluation context changed mid-stage."""


class QualityGateNotAllowedError(WorkflowError):
    """The Workflow state or prerequisites do not permit quality gate evaluation."""


class QualityGateAlreadyRecordedError(WorkflowError):
    """Official quality gate evidence already exists for this Workflow."""


class ReviewTaskCreationNotAllowedError(WorkflowError):
    """The Workflow state or prerequisites do not permit review task creation."""


class ReviewTaskAlreadyCreatedError(WorkflowError):
    """Official review task evidence already exists for this Workflow."""


class ReviewDecisionNotAllowedError(WorkflowError):
    """The Workflow state or prerequisites do not permit recording a review decision."""


class ReviewTaskWorkflowMismatchError(WorkflowError):
    """The supplied ReviewTask does not belong to this Workflow."""


class WorkflowJobNotFoundError(WorkflowError):
    def __init__(self, target: uuid.UUID) -> None:
        super().__init__(f"WorkflowJob not found for target: {target}")


class WorkflowJobConflictError(WorkflowError):
    """Workflow cannot enqueue an asynchronous execution job in its current state."""
