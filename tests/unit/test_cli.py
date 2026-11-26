"""Unit tests for the stdlib argparse CLI entrypoint.

Verifies:
- Argument parser definitions, choices, flags, and mutually exclusive groups.
- Handlers for all 6 subcommands (seed-demo, run-workflow, list-reviews,
  submit-review, provenance, verify).
- JSON output formatting and error exit codes.
"""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock, patch

import pytest

from ai_lifecycle.cli.main import build_parser, main
from ai_lifecycle.human_review.contracts import ReviewDecisionType, ReviewTaskStatus
from ai_lifecycle.human_review.schemas import (
    ReviewDecisionSnapshot,
    ReviewTaskSnapshot,
)
from ai_lifecycle.workflow.orchestrator import WorkflowOrchestrationOutcome
from ai_lifecycle.workflow.review_contracts import HumanReviewDecisionOutcome
from ai_lifecycle.workflow.schemas import WorkflowSnapshot
from ai_lifecycle.workflow.state import WorkflowState


def test_parser_subcommands_and_arguments() -> None:
    parser = build_parser()

    # seed-demo
    args = parser.parse_args(["seed-demo", "--domain", "primary-cv"])
    assert args.command == "seed-demo"
    assert args.domain == "primary-cv"

    # run-workflow
    wf_id = str(uuid.uuid4())
    args = parser.parse_args(["run-workflow", wf_id, "--actor-id", str(uuid.uuid4())])
    assert args.command == "run-workflow"
    assert args.workflow_id == wf_id

    # list-reviews
    args = parser.parse_args(["list-reviews", "--limit", "25"])
    assert args.command == "list-reviews"
    assert args.limit == 25

    # submit-review
    task_id = str(uuid.uuid4())
    args = parser.parse_args(
        ["submit-review", task_id, "--decision", "APPROVE", "--comment", "LGTM"]
    )
    assert args.command == "submit-review"
    assert args.review_task_id == task_id
    assert args.decision == "APPROVE"
    assert args.comment == "LGTM"

    # provenance (mutually exclusive group)
    args = parser.parse_args(["provenance", "--workflow-id", wf_id])
    assert args.workflow_id == wf_id

    # verify
    args = parser.parse_args(["verify"])
    assert args.command == "verify"


def test_provenance_mutually_exclusive_group() -> None:
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["provenance"])


def test_cli_seed_demo(capsys: pytest.CaptureFixture[str]) -> None:
    with (
        patch("ai_lifecycle.cli.main.get_session_factory"),
        patch("ai_lifecycle.cli.main.seed_demo") as mock_seed,
    ):
        mock_seed.return_value = {"primary_cv": {"workflow_id": "wf-1"}}

        exit_code = main(["seed-demo", "--domain", "primary-cv"])
        assert exit_code == 0

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["status"] == "SUCCESS"
        assert data["seeded"]["primary_cv"]["workflow_id"] == "wf-1"


def test_cli_run_workflow(capsys: pytest.CaptureFixture[str]) -> None:
    wf_id = uuid.uuid4()
    with patch("ai_lifecycle.cli.main._get_orchestrator") as mock_get_orch:
        mock_orch = MagicMock()
        mock_orch.run_until_review_or_terminal.return_value = WorkflowOrchestrationOutcome(
            workflow_id=wf_id,
            final_state=WorkflowState.WAITING_FOR_REVIEW,
            stage_reached="QUALITY_GATE",
            error_info=None,
        )
        mock_get_orch.return_value = mock_orch

        exit_code = main(["run-workflow", str(wf_id)])
        assert exit_code == 0

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["final_state"] == "WAITING_FOR_REVIEW"
        assert data["workflow_id"] == str(wf_id)


def test_cli_list_reviews(capsys: pytest.CaptureFixture[str]) -> None:
    task_id = uuid.uuid4()
    now = datetime.now(UTC)
    with (
        patch("ai_lifecycle.cli.main.get_session_factory"),
        patch("ai_lifecycle.cli.main.HumanReviewQueryService") as mock_qs_cls,
    ):
        mock_qs = MagicMock()
        mock_qs.list_pending_review_tasks.return_value = (
            ReviewTaskSnapshot(
                id=task_id,
                quality_gate_result_id=uuid.uuid4(),
                status=ReviewTaskStatus.PENDING,
                created_at=now,
                completed_at=None,
                metadata={"test": "data"},
            ),
        )
        mock_qs_cls.return_value = mock_qs

        exit_code = main(["list-reviews", "--limit", "10"])
        assert exit_code == 0

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["pending_reviews_count"] == 1
        assert data["reviews"][0]["id"] == str(task_id)


def test_cli_submit_review(capsys: pytest.CaptureFixture[str]) -> None:
    task_id = uuid.uuid4()
    wf_id = uuid.uuid4()
    now = datetime.now(UTC)
    with (
        patch("ai_lifecycle.cli.main.get_session_factory"),
        patch("ai_lifecycle.cli.main.HumanReviewQueryService") as mock_hr_cls,
        patch("ai_lifecycle.cli.main.WorkflowCommandService") as mock_cs_cls,
    ):
        mock_hr = MagicMock()
        mock_detail = MagicMock()
        mock_detail.workflow_id = wf_id
        mock_hr.get_review_task_detail.return_value = mock_detail
        mock_hr_cls.return_value = mock_hr

        mock_cs = MagicMock()
        wf_snap = WorkflowSnapshot.model_validate(
            {
                "id": wf_id,
                "source_dataset_version_id": uuid.uuid4(),
                "evaluation_dataset_version_id": uuid.uuid4(),
                "plugin_registration_id": uuid.uuid4(),
                "quality_gate_policy_id": uuid.uuid4(),
                "lifecycle_config": {},
                "initiated_by": uuid.uuid4(),
                "state": "APPROVED",
                "created_at": now,
                "started_at": now,
                "completed_at": now,
                "failure_reason": None,
                "metadata": {},
            }
        )
        task_snap = ReviewTaskSnapshot(
            id=task_id,
            quality_gate_result_id=uuid.uuid4(),
            status=ReviewTaskStatus.COMPLETED,
            created_at=now,
            completed_at=now,
            metadata={},
        )
        dec_snap = ReviewDecisionSnapshot(
            id=uuid.uuid4(),
            review_task_id=task_id,
            decision=ReviewDecisionType.APPROVE,
            reviewer_id=uuid.uuid4(),
            decided_at=now,
            comment="Approved",
            metadata={},
        )
        mock_cs.submit_review_decision.return_value = HumanReviewDecisionOutcome(
            workflow=wf_snap,
            review_task=task_snap,
            review_decision=dec_snap,
        )
        mock_cs_cls.return_value = mock_cs

        exit_code = main(
            ["submit-review", str(task_id), "--decision", "APPROVE", "--comment", "Approved"]
        )
        assert exit_code == 0

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["status"] == "SUCCESS"
        assert data["decision"] == "APPROVE"
        assert data["workflow_state"] == "APPROVED"


def test_cli_provenance(capsys: pytest.CaptureFixture[str]) -> None:
    wf_id = uuid.uuid4()
    with (
        patch("ai_lifecycle.cli.main.get_session_factory"),
        patch("ai_lifecycle.cli.main.ProvenanceQueryService") as mock_ps_cls,
    ):
        mock_ps = MagicMock()
        mock_view = MagicMock()
        mock_view.model_dump_json.return_value = json.dumps({"workflow_id": str(wf_id)})
        mock_ps.get_workflow_provenance.return_value = mock_view
        mock_ps_cls.return_value = mock_ps

        exit_code = main(["provenance", "--workflow-id", str(wf_id)])
        assert exit_code == 0

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["workflow_id"] == str(wf_id)


def test_cli_verify(capsys: pytest.CaptureFixture[str]) -> None:
    from unittest.mock import call

    from ai_lifecycle.cli.seed import PRIMARY_CV_REF, SECONDARY_DETECTION_REF

    assert PRIMARY_CV_REF == "python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin"
    assert (
        SECONDARY_DETECTION_REF == "python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin"
    )
    with (
        patch("ai_lifecycle.cli.main.get_session_factory"),
        patch("ai_lifecycle.plugin_management.loader.LocalPythonPluginLoader") as mock_loader_cls,
    ):
        mock_loader = MagicMock()
        p1 = MagicMock()
        p1.metadata.plugin_id = "primary-cv"
        p2 = MagicMock()
        p2.metadata.plugin_id = "secondary-bbox-detector"
        mock_loader.load.side_effect = [p1, p2]
        mock_loader_cls.return_value = mock_loader

        assert main(["verify"]) == 0
        assert mock_loader.load.call_args_list == [
            call(PRIMARY_CV_REF),
            call(SECONDARY_DETECTION_REF),
        ]
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert "status" in data
        assert "diagnostics" in data


def test_cli_error_handling_returns_exit_1(capsys: pytest.CaptureFixture[str]) -> None:
    with patch("ai_lifecycle.cli.main.get_session_factory") as mock_factory:
        mock_factory.side_effect = RuntimeError("DB connection refused")
        exit_code = main(["list-reviews"])
        assert exit_code == 1

        captured = capsys.readouterr()
        data = json.loads(captured.err)
        assert data["status"] == "ERROR"
        assert data["error_type"] == "RuntimeError"
