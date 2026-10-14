import pytest

from ai_lifecycle.workflow import InvalidWorkflowTransitionError, WorkflowState
from ai_lifecycle.workflow.state import TERMINAL_STATES, require_transition

EXPECTED_TRANSITIONS = {
    ("CREATED", "IN_PROGRESS"),
    ("CREATED", "FAILED"),
    ("IN_PROGRESS", "VALIDATION_FAILED"),
    ("IN_PROGRESS", "GATE_FAILED"),
    ("IN_PROGRESS", "WAITING_FOR_REVIEW"),
    ("IN_PROGRESS", "FAILED"),
    ("WAITING_FOR_REVIEW", "APPROVED"),
    ("WAITING_FOR_REVIEW", "REJECTED"),
}


@pytest.mark.parametrize("current", list(WorkflowState))
@pytest.mark.parametrize("target", list(WorkflowState))
def test_exact_p0_transition_table(current: WorkflowState, target: WorkflowState) -> None:
    if (current.value, target.value) in EXPECTED_TRANSITIONS:
        require_transition(current, target)
    else:
        with pytest.raises(InvalidWorkflowTransitionError) as failure:
            require_transition(current, target)
        assert failure.value.current is current
        assert failure.value.target is target


def test_terminal_states_and_exact_enum() -> None:
    assert {state.value for state in TERMINAL_STATES} == {
        "VALIDATION_FAILED",
        "GATE_FAILED",
        "APPROVED",
        "REJECTED",
        "FAILED",
    }
    assert {state.value for state in WorkflowState} == {
        "CREATED",
        "IN_PROGRESS",
        "WAITING_FOR_REVIEW",
        "VALIDATION_FAILED",
        "GATE_FAILED",
        "APPROVED",
        "REJECTED",
        "FAILED",
    }
