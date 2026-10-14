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
