from enum import StrEnum
from types import MappingProxyType


class WorkflowState(StrEnum):
    CREATED = "CREATED"
    IN_PROGRESS = "IN_PROGRESS"
    WAITING_FOR_REVIEW = "WAITING_FOR_REVIEW"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    GATE_FAILED = "GATE_FAILED"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"


TERMINAL_STATES = frozenset(
    {
        WorkflowState.VALIDATION_FAILED,
        WorkflowState.GATE_FAILED,
        WorkflowState.APPROVED,
        WorkflowState.REJECTED,
        WorkflowState.FAILED,
    }
)

_ALLOWED_TRANSITIONS = MappingProxyType(
    {
        WorkflowState.CREATED: frozenset({WorkflowState.IN_PROGRESS, WorkflowState.FAILED}),
        WorkflowState.IN_PROGRESS: frozenset(
            {
                WorkflowState.VALIDATION_FAILED,
                WorkflowState.GATE_FAILED,
                WorkflowState.WAITING_FOR_REVIEW,
                WorkflowState.FAILED,
            }
        ),
        WorkflowState.WAITING_FOR_REVIEW: frozenset(
            {WorkflowState.APPROVED, WorkflowState.REJECTED}
        ),
    }
)


class InvalidWorkflowTransitionError(Exception):
    def __init__(self, current: WorkflowState, target: WorkflowState) -> None:
        self.current = current
        self.target = target
        super().__init__(f"Workflow transition is not allowed: {current.value} -> {target.value}")


def require_transition(current: WorkflowState, target: WorkflowState) -> None:
    """Validate only the structural rule; this does not authorize or persist a transition."""
    if target not in _ALLOWED_TRANSITIONS.get(current, frozenset()):
        raise InvalidWorkflowTransitionError(current, target)
