import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from pydantic import ValidationError

from ai_lifecycle.domain_contract import ArtifactDescriptor, ComparisonOperator
from ai_lifecycle.evaluation.contracts import (
    CompleteEvaluationCommand,
    CreateEvaluationRunCommand,
    EvaluatedCondition,
    EvaluateQualityGateCommand,
    EvaluationCompletion,
    EvaluationErrorInfo,
    EvaluationFailureCode,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    FailEvaluationCommand,
    MarkEvaluationRunningCommand,
    QualityGateDecision,
    QualityGateErrorInfo,
    QualityGateEvaluation,
    QualityGateFailureCode,
    QualityGateResultSnapshot,
)
from ai_lifecycle.evaluation.models import EvaluationResult, EvaluationRun, QualityGateResult
from ai_lifecycle.evaluation.snapshots import (
    to_evaluation_result_snapshot,
    to_evaluation_run_snapshot,
    to_quality_gate_result_snapshot,
)

WORKFLOW_ID, RUN_ID, MODEL_ID, EVAL_DATASET_ID, PREPARED_ID, PLUGIN_ID, RESULT_ID, POLICY_ID = (
    uuid.UUID(f"bbbbbbbb-bbbb-4bbb-8bbb-{index:012x}") for index in range(1, 9)
)
NOW = datetime.now(UTC)


def run_payload(
    status: EvaluationRunStatus = EvaluationRunStatus.CREATED,
    *,
    prepared_id: uuid.UUID | None = None,
) -> dict[str, Any]:
    return {
        "id": RUN_ID,
        "workflow_id": WORKFLOW_ID,
        "model_version_id": MODEL_ID,
        "evaluation_dataset_version_id": EVAL_DATASET_ID,
        "prepared_data_artifact_id": prepared_id,
        "plugin_registration_id": PLUGIN_ID,
        "evaluation_config": {"batch_size": 16, "nested": ["exact"]},
        "metadata": {"origin": {"stage": ["eval"]}},
        "status": status,
        "started_at": None if status is EvaluationRunStatus.CREATED else NOW,
        "completed_at": NOW + timedelta(seconds=1)
        if status in {EvaluationRunStatus.SUCCEEDED, EvaluationRunStatus.FAILED}
        else None,
        "error_info": EvaluationErrorInfo.for_code(EvaluationFailureCode.EXECUTION_FAILED)
        if status is EvaluationRunStatus.FAILED
        else None,
    }


def result_snapshot(run_id: uuid.UUID = RUN_ID) -> EvaluationResultSnapshot:
    return EvaluationResultSnapshot(
        id=RESULT_ID,
        evaluation_run_id=run_id,
        metrics={"accuracy": 0.95, "recall": 0.91},
        summary="evaluated successfully",
        artifact_refs=(
            ArtifactDescriptor(
                artifact_ref=f"local://evaluations/{WORKFLOW_ID}/{RUN_ID}/report.json",
                artifact_hash="sha256:" + "e" * 64,
                metadata={"kind": "report"},
            ),
        ),
        created_at=NOW,
        metadata={"extra": {"nested": [1, 2]}},
    )


@pytest.mark.parametrize("code", list(EvaluationFailureCode))
def test_evaluation_error_info_requires_fixed_safe_message(code: EvaluationFailureCode) -> None:
    info = EvaluationErrorInfo.for_code(code)
    assert EvaluationErrorInfo.model_validate_json(info.model_dump_json()) == info
    with pytest.raises(ValidationError, match="safe message"):
        EvaluationErrorInfo(code=code, message="raw stack trace / secret path")
    with pytest.raises(ValidationError):
        EvaluationErrorInfo.model_validate({"code": code, "message": info.message, "extra": 1})


@pytest.mark.parametrize("code", list(QualityGateFailureCode))
def test_quality_gate_error_info_requires_fixed_safe_message(
    code: QualityGateFailureCode,
) -> None:
    info = QualityGateErrorInfo.for_code(code)
    assert QualityGateErrorInfo.model_validate_json(info.model_dump_json()) == info
    with pytest.raises(ValidationError, match="safe message"):
        QualityGateErrorInfo(code=code, message="unexpected custom diagnostic")


def test_commands_detach_freeze_and_roundtrip_json() -> None:
    eval_cfg: dict[str, Any] = {"iou": 0.5, "tags": [{"k": "v"}]}
    meta: dict[str, Any] = {"trace": {"items": ["a", "b"]}}
    cmd = CreateEvaluationRunCommand(
        workflow_id=WORKFLOW_ID,
        model_version_id=MODEL_ID,
        evaluation_dataset_version_id=EVAL_DATASET_ID,
        prepared_data_artifact_id=PREPARED_ID,
        plugin_registration_id=PLUGIN_ID,
        evaluation_config=eval_cfg,
        metadata=meta,
    )
    eval_cfg["tags"][0]["k"] = "mutated"
    meta["trace"]["items"].append("mutated")

    assert cmd.evaluation_config["tags"][0]["k"] == "v"
    assert cmd.metadata["trace"]["items"] == ("a", "b")
    with pytest.raises(TypeError):
        cmd.evaluation_config["new"] = 1  # type: ignore[index]
    with pytest.raises(TypeError):
        cmd.metadata["trace"]["new"] = 1
    assert CreateEvaluationRunCommand.model_validate_json(cmd.model_dump_json()) == cmd

    running_cmd = MarkEvaluationRunningCommand(evaluation_run_id=RUN_ID)
    assert MarkEvaluationRunningCommand.model_validate_json(running_cmd.model_dump_json()) == (
        running_cmd
    )

    fail_cmd = FailEvaluationCommand(
        evaluation_run_id=RUN_ID,
        error_info=EvaluationErrorInfo.for_code(EvaluationFailureCode.PLUGIN_UNAVAILABLE),
    )
    assert FailEvaluationCommand.model_validate_json(fail_cmd.model_dump_json()) == fail_cmd


@pytest.mark.parametrize(
    "bad_metrics",
    [
        {},
        {"": 0.9},
        {"   ": 0.9},
        {"accuracy": float("nan")},
        {"accuracy": float("inf")},
        {"accuracy": float("-inf")},
        {"accuracy": True},
        {"accuracy": "0.9"},
    ],
)
def test_complete_evaluation_and_result_reject_invalid_metrics(bad_metrics: Any) -> None:
    with pytest.raises(ValidationError):
        CompleteEvaluationCommand(
            evaluation_run_id=RUN_ID,
            metrics=bad_metrics,
            summary="bad",
        )
    with pytest.raises(ValidationError):
        EvaluationResultSnapshot(
            id=RESULT_ID,
            evaluation_run_id=RUN_ID,
            metrics=bad_metrics,
            summary="bad",
            created_at=NOW,
        )


def test_metrics_map_is_frozen_and_accepts_finite_int_as_float() -> None:
    raw_metrics: dict[str, Any] = {"accuracy": 1, "loss": 0.125}
    cmd = CompleteEvaluationCommand(
        evaluation_run_id=RUN_ID,
        metrics=raw_metrics,
        summary="done",
        output_metadata={"note": ["ok"]},
    )
    raw_metrics["accuracy"] = 0.0
    assert cmd.metrics["accuracy"] == 1.0
    assert type(cmd.metrics["accuracy"]) is float
    with pytest.raises(TypeError):
        cmd.metrics["new"] = 0.5  # type: ignore[index]
    assert CompleteEvaluationCommand.model_validate_json(cmd.model_dump_json()) == cmd


@pytest.mark.parametrize("status", list(EvaluationRunStatus))
def test_evaluation_run_snapshot_status_and_timestamp_invariants(
    status: EvaluationRunStatus,
) -> None:
    snap = EvaluationRunSnapshot.model_validate(run_payload(status))
    assert EvaluationRunSnapshot.model_validate_json(snap.model_dump_json()) == snap

    if status is EvaluationRunStatus.FAILED:
        pre_admission = run_payload(status)
        pre_admission["started_at"] = None
        assert EvaluationRunSnapshot.model_validate(pre_admission).started_at is None


@pytest.mark.parametrize(
    "status,override",
    [
        (EvaluationRunStatus.CREATED, {"started_at": NOW}),
        (EvaluationRunStatus.CREATED, {"completed_at": NOW}),
        (EvaluationRunStatus.RUNNING, {"started_at": None}),
        (EvaluationRunStatus.RUNNING, {"completed_at": NOW}),
        (EvaluationRunStatus.SUCCEEDED, {"started_at": None}),
        (EvaluationRunStatus.SUCCEEDED, {"completed_at": None}),
        (
            EvaluationRunStatus.SUCCEEDED,
            {"error_info": EvaluationErrorInfo.for_code(EvaluationFailureCode.EXECUTION_FAILED)},
        ),
        (EvaluationRunStatus.FAILED, {"completed_at": None}),
        (EvaluationRunStatus.FAILED, {"error_info": None}),
        (
            EvaluationRunStatus.SUCCEEDED,
            {"started_at": NOW, "completed_at": NOW - timedelta(seconds=5)},
        ),
    ],
)
def test_evaluation_run_snapshot_rejects_inconsistent_state(
    status: EvaluationRunStatus, override: dict[str, Any]
) -> None:
    with pytest.raises(ValidationError):
        EvaluationRunSnapshot.model_validate({**run_payload(status), **override})


def test_evaluation_completion_enforces_succeeded_and_matching_run() -> None:
    succeeded_run = EvaluationRunSnapshot.model_validate(run_payload(EvaluationRunStatus.SUCCEEDED))
    res = result_snapshot(RUN_ID)
    completion = EvaluationCompletion(evaluation_run=succeeded_run, evaluation_result=res)
    assert EvaluationCompletion.model_validate_json(completion.model_dump_json()) == completion

    # EvaluationResultSnapshot carries no duplicated workflow/model/dataset/plugin columns.
    dumped = res.model_dump()
    for forbidden in (
        "workflow_id",
        "model_version_id",
        "evaluation_dataset_version_id",
        "prepared_data_artifact_id",
        "plugin_registration_id",
    ):
        assert forbidden not in dumped

    with pytest.raises(ValidationError, match="SUCCEEDED"):
        EvaluationCompletion(
            evaluation_run=EvaluationRunSnapshot.model_validate(
                run_payload(EvaluationRunStatus.RUNNING)
            ),
            evaluation_result=res,
        )
    with pytest.raises(ValidationError, match="evaluation_run_id"):
        EvaluationCompletion(
            evaluation_run=succeeded_run,
            evaluation_result=result_snapshot(uuid.uuid4()),
        )


def test_quality_gate_result_snapshot_and_orm_row_projections() -> None:
    cond = EvaluatedCondition(
        metric="accuracy",
        operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
        threshold=0.9,
        observed_value=0.95,
        passed=True,
    )
    gate_cmd = EvaluateQualityGateCommand(
        evaluation_result_id=RESULT_ID,
        quality_gate_policy_id=POLICY_ID,
        metadata={"gate": "p0"},
    )
    assert EvaluateQualityGateCommand.model_validate_json(gate_cmd.model_dump_json()) == gate_cmd

    gate_snap = QualityGateResultSnapshot(
        id=uuid.uuid4(),
        evaluation_result_id=RESULT_ID,
        quality_gate_policy_id=POLICY_ID,
        decision=QualityGateDecision.PASS,
        evaluated_conditions=(cond,),
        created_at=NOW,
        metadata={"tag": "pass"},
    )
    evaluation = QualityGateEvaluation(quality_gate_result=gate_snap)
    assert evaluation.decision is QualityGateDecision.PASS
    assert evaluation.evaluated_conditions == (cond,)
    assert QualityGateEvaluation.model_validate_json(evaluation.model_dump_json()) == evaluation

    # Inconsistent passed flag or decision is rejected.
    with pytest.raises(ValidationError, match="passed"):
        EvaluatedCondition(
            metric="accuracy",
            operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
            threshold=0.9,
            observed_value=0.80,
            passed=True,
        )
    with pytest.raises(ValidationError, match="decision"):
        QualityGateResultSnapshot(
            id=uuid.uuid4(),
            evaluation_result_id=RESULT_ID,
            quality_gate_policy_id=POLICY_ID,
            decision=QualityGateDecision.FAIL,
            evaluated_conditions=(cond,),
            created_at=NOW,
        )

    # ORM row projection helpers detach nested dicts/lists cleanly.
    orm_run = EvaluationRun(
        id=RUN_ID,
        workflow_id=WORKFLOW_ID,
        model_version_id=MODEL_ID,
        evaluation_dataset_version_id=EVAL_DATASET_ID,
        prepared_data_artifact_id=None,
        plugin_registration_id=PLUGIN_ID,
        evaluation_config={"k": [1]},
        status=EvaluationRunStatus.SUCCEEDED,
        started_at=NOW,
        completed_at=NOW,
        error_info=None,
        metadata_={"m": "v"},
    )
    orm_res = EvaluationResult(
        id=RESULT_ID,
        evaluation_run_id=RUN_ID,
        metrics={"accuracy": 0.95},
        summary="ok",
        artifact_refs=[],
        created_at=NOW,
        metadata_={"r": 1},
    )
    orm_gate = QualityGateResult(
        id=gate_snap.id,
        evaluation_result_id=RESULT_ID,
        quality_gate_policy_id=POLICY_ID,
        decision=QualityGateDecision.PASS,
        evaluated_conditions=[cond.model_dump(mode="json")],
        created_at=NOW,
        metadata_={"tag": "pass"},
    )
    assert to_evaluation_run_snapshot(orm_run).status is EvaluationRunStatus.SUCCEEDED
    assert to_evaluation_result_snapshot(orm_res).metrics["accuracy"] == 0.95
    assert to_quality_gate_result_snapshot(orm_gate) == gate_snap
