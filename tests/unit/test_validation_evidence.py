import uuid
from datetime import UTC, datetime
from typing import Any, cast

import pytest
from pydantic import ValidationError
from sqlalchemy import DateTime, Table, UniqueConstraint

from ai_lifecycle.domain_contract import ValidationOutput
from ai_lifecycle.workflow import (
    PreExecutionFailureCode,
    ValidationCapacityError,
    ValidationFailureCode,
    ValidationInProgressError,
    ValidationResultSnapshot,
    WorkflowFailureReason,
)
from ai_lifecycle.workflow.models import ValidationResult
from ai_lifecycle.workflow.validation import _InvocationGuard, _TechnicalFailure, _validate_output


def test_evidence_is_recursively_immutable_detached_and_roundtrips() -> None:
    metadata = {"nested": {"items": ["original"]}}
    evidence = _validate_output(
        ValidationOutput(valid=True, summary="ok", output_metadata=metadata)
    )
    snapshot = ValidationResultSnapshot(
        id=uuid.uuid4(),
        workflow_id=uuid.uuid4(),
        created_at=datetime.now(UTC),
        **evidence.model_dump(),
    )
    metadata["nested"]["items"].append("mutated")
    assert snapshot.metadata["nested"]["items"] == ("original",)
    with pytest.raises(TypeError):
        cast(dict[str, Any], snapshot.metadata)["secret"] = "new"
    with pytest.raises(TypeError):
        snapshot.metadata["nested"]["items"][0] = "new"
    with pytest.raises(ValidationError, match="frozen"):
        snapshot.valid = False
    assert ValidationResultSnapshot.model_validate(snapshot.model_dump(mode="json")) == snapshot


@pytest.mark.parametrize(
    "updates",
    [
        {"valid": "false"},
        {"valid": 0},
        {"violations": (3,)},
        {"warnings": "warning"},
        {"summary": None},
        {"output_metadata": {"bad": object()}},
        {"output_metadata": {"bad": float("nan")}},
        {"output_metadata": {"bad": float("inf")}},
        {"valid": True, "violations": ("non-empty violation while valid",)},
    ],
)
def test_unvalidated_contract_copies_cannot_inject_malformed_evidence(
    updates: dict[str, Any],
) -> None:
    output = ValidationOutput(valid=True, summary="ok").model_copy(update=updates)
    with pytest.raises(_TechnicalFailure) as failure:
        _validate_output(output)
    assert failure.value.reason.code is ValidationFailureCode.OUTPUT_INVALID


def test_core13_valid_true_with_violations_and_mig01_mig04_orm_metadata() -> None:
    from sqlalchemy.dialects.postgresql import JSONB

    from ai_lifecycle.workflow.models import Workflow

    # CORE-13: genuine ValidationOutput(valid=True, violations=(...)) fails as OUTPUT_INVALID.
    contradictory = ValidationOutput(
        valid=True,
        violations=("sample missing label",),
        summary="contradictory output",
    )
    with pytest.raises(_TechnicalFailure) as failure:
        _validate_output(contradictory)
    assert failure.value.reason.code is ValidationFailureCode.OUTPUT_INVALID

    # MIG-01: Workflow.failure_reason uses JSONB(none_as_null=True).
    wf_table = cast(Table, Workflow.__table__)
    failure_col_type = wf_table.c.failure_reason.type
    assert isinstance(failure_col_type, JSONB)
    assert failure_col_type.none_as_null is True

    # MIG-04: ValidationResult.metadata_ has Python-side default=dict.
    from sqlalchemy import ColumnDefault

    vr_table = cast(Table, ValidationResult.__table__)
    assert isinstance(vr_table.c.metadata.default, ColumnDefault)
    assert callable(vr_table.c.metadata.default.arg)
    assert vr_table.c.metadata.default.arg({}) == {}


def test_non_contract_output_is_rejected() -> None:
    with pytest.raises(_TechnicalFailure):
        _validate_output({"valid": False, "summary": "bad"})


def test_failure_stages_roundtrip_without_changing_preexecution_payload() -> None:
    old = WorkflowFailureReason(code=PreExecutionFailureCode.PLUGIN_UNAVAILABLE, message="old")
    assert old.model_dump(mode="json") == {
        "code": "PLUGIN_UNAVAILABLE",
        "stage": "PRE_EXECUTION",
        "message": "old",
        "required_capability": None,
    }
    new = WorkflowFailureReason(
        code=ValidationFailureCode.EXECUTION_FAILED, stage="VALIDATION", message="new"
    )
    assert WorkflowFailureReason.model_validate(new.model_dump(mode="json")) == new
    with pytest.raises(ValidationError, match="stage"):
        WorkflowFailureReason(code=ValidationFailureCode.EXECUTION_FAILED, message="wrong")


def test_model_constraints_and_provenance() -> None:
    table = cast(Table, ValidationResult.__table__)
    assert set(table.columns.keys()) == {
        "id",
        "workflow_id",
        "valid",
        "violations",
        "warnings",
        "summary",
        "created_at",
        "metadata",
    }
    assert all(not column.nullable for column in table.columns)
    assert any(
        isinstance(constraint, UniqueConstraint)
        and list(constraint.columns.keys()) == ["workflow_id"]
        for constraint in table.constraints
    )
    foreign_key = next(iter(table.c.workflow_id.foreign_keys))
    assert foreign_key.target_fullname == "workflows.id" and foreign_key.ondelete == "RESTRICT"
    assert isinstance(table.c.created_at.type, DateTime) and table.c.created_at.type.timezone


def test_guard_is_bounded_rejects_overlap_and_releases_on_failure() -> None:
    guard = _InvocationGuard(capacity=1)
    first, second = uuid.uuid4(), uuid.uuid4()
    with pytest.raises(RuntimeError), guard.claim(first):
        with pytest.raises(ValidationInProgressError), guard.claim(first):
            pass
        with pytest.raises(ValidationCapacityError), guard.claim(second):
            pass
        raise RuntimeError("interruption")
    with guard.claim(first):
        pass
    with guard.claim(second):
        pass
