"""Unit tests for the stdlib argparse CLI entrypoint and database readiness helper.

Verifies:
- Argument parser definitions, choices, flags (`--new-workflow`, bounded `--limit`),
  and mutually exclusive groups.
- Handlers for all 6 subcommands (seed-demo, run-workflow, list-reviews,
  submit-review, provenance, verify).
- CLI-01 nested MappingProxyType JSON serialization in list-reviews.
- CLI-02 strictly read-only ARTIFACT_ROOT verification & SELECT 1-first Alembic head parity.
- CLI-04 Windows cp1252 ASCII-safe JSON output in provenance.
- CLI-05 WorkflowState.FAILED exit 1 vs negative business outcomes exit 0,
  least-privilege ML_ENGINEER role, distinct DEFAULT_REVIEWER_ACTOR_ID, bounded --limit.
- CLI-06 ValueError on missing provenance flags.
- Real subprocess execution of `python -B -m ai_lifecycle.cli` (cli/__main__.py).
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock, call, patch

import pytest

from ai_lifecycle.cli.main import (
    DEFAULT_REVIEWER_ACTOR_ID,
    build_parser,
    handle_provenance,
    main,
)
from ai_lifecycle.cli.seed import DEFAULT_SEEDED_ACTOR, PRIMARY_CV_REF, SECONDARY_DETECTION_REF
from ai_lifecycle.common.authorization import Role
from ai_lifecycle.human_review.contracts import ReviewDecisionType, ReviewTaskStatus
from ai_lifecycle.human_review.schemas import (
    ReviewDecisionSnapshot,
    ReviewTaskSnapshot,
)
from ai_lifecycle.infrastructure.database import (
    DatabaseReadinessResult,
    check_database_readiness,
    get_expected_alembic_heads,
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
    assert args.new_workflow is False

    args_new = parser.parse_args(["seed-demo", "--domain", "both", "--new-workflow"])
    assert args_new.new_workflow is True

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


@pytest.mark.parametrize("bad_limit", ["0", "-5", "1001", "not-an-int"])
def test_list_reviews_limit_bounds_rejected(bad_limit: str) -> None:
    parser = build_parser()
    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args(["list-reviews", "--limit", bad_limit])
    assert exc_info.value.code == 2


def test_provenance_mutually_exclusive_group() -> None:
    parser = build_parser()
    with pytest.raises(SystemExit):
        parser.parse_args(["provenance"])


def test_cli_seed_demo_and_new_workflow_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with (
        patch("ai_lifecycle.cli.main.get_session_factory"),
        patch("ai_lifecycle.cli.main.seed_demo") as mock_seed,
    ):
        mock_seed.return_value = {"primary_cv": {"workflow_id": "wf-1"}}

        exit_code = main(["seed-demo", "--domain", "primary-cv", "--new-workflow"])
        assert exit_code == 0

        assert mock_seed.call_args.kwargs["create_new_workflow"] is True
        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["status"] == "SUCCESS"
        assert data["seeded"]["primary_cv"]["workflow_id"] == "wf-1"


@pytest.mark.parametrize(
    ("final_state", "expected_exit"),
    [
        (WorkflowState.WAITING_FOR_REVIEW, 0),
        (WorkflowState.VALIDATION_FAILED, 0),
        (WorkflowState.GATE_FAILED, 0),
        (WorkflowState.APPROVED, 0),
        (WorkflowState.REJECTED, 0),
        (WorkflowState.FAILED, 1),
    ],
)
def test_cli_run_workflow_exit_codes_and_least_privilege_role(
    capsys: pytest.CaptureFixture[str],
    final_state: WorkflowState,
    expected_exit: int,
) -> None:
    wf_id = uuid.uuid4()
    with patch("ai_lifecycle.cli.main._get_orchestrator") as mock_get_orch:
        mock_orch = MagicMock()
        mock_orch.run_until_review_or_terminal.return_value = WorkflowOrchestrationOutcome(
            workflow_id=wf_id,
            final_state=final_state,
            stage_reached="STAGE",
            error_info={"code": "ERR"} if final_state is WorkflowState.FAILED else None,
        )
        mock_get_orch.return_value = mock_orch

        exit_code = main(["run-workflow", str(wf_id)])
        assert exit_code == expected_exit

        actor_passed = mock_orch.run_until_review_or_terminal.call_args.args[1]
        assert actor_passed.roles == frozenset({Role.ML_ENGINEER})
        assert Role.ADMIN not in actor_passed.roles

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["final_state"] == final_state.value
        assert data["workflow_id"] == str(wf_id)


def test_cli_list_reviews_serializes_nested_mapping_proxy(
    capsys: pytest.CaptureFixture[str],
) -> None:
    task_id = uuid.uuid4()
    now = datetime.now(UTC)
    with (
        patch("ai_lifecycle.cli.main.get_session_factory"),
        patch("ai_lifecycle.cli.main.HumanReviewQueryService") as mock_qs_cls,
    ):
        mock_qs = MagicMock()
        # ReviewTaskSnapshot freezes nested dicts into MappingProxyType and lists into tuples.
        mock_qs.list_pending_review_tasks.return_value = (
            ReviewTaskSnapshot(
                id=task_id,
                quality_gate_result_id=uuid.uuid4(),
                status=ReviewTaskStatus.PENDING,
                created_at=now,
                completed_at=None,
                metadata={
                    "nested": {"deep": {"tags": ["a", "b"], "score": 0.95}},
                    "items": [{"k": "v"}],
                },
            ),
        )
        mock_qs_cls.return_value = mock_qs

        exit_code = main(["list-reviews", "--limit", "10"])
        assert exit_code == 0

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["pending_reviews_count"] == 1
        assert data["reviews"][0]["id"] == str(task_id)
        assert data["reviews"][0]["metadata"] == {
            "nested": {"deep": {"tags": ["a", "b"], "score": 0.95}},
            "items": [{"k": "v"}],
        }


def test_cli_submit_review_uses_distinct_default_reviewer_id(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert DEFAULT_REVIEWER_ACTOR_ID != DEFAULT_SEEDED_ACTOR.actor_id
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
                "initiated_by": DEFAULT_SEEDED_ACTOR.actor_id,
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
            reviewer_id=DEFAULT_REVIEWER_ACTOR_ID,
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

        actor_passed = mock_cs.submit_review_decision.call_args.args[1]
        assert actor_passed.actor_id == DEFAULT_REVIEWER_ACTOR_ID
        assert actor_passed.roles == frozenset({Role.REVIEWER})

        captured = capsys.readouterr()
        data = json.loads(captured.out)
        assert data["status"] == "SUCCESS"
        assert data["decision"] == "APPROVE"
        assert data["workflow_state"] == "APPROVED"


def test_cli_provenance_and_cp1252_unicode_safety(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    wf_id = uuid.uuid4()
    with (
        patch("ai_lifecycle.cli.main.get_session_factory"),
        patch("ai_lifecycle.cli.main.ProvenanceQueryService") as mock_ps_cls,
    ):
        mock_ps = MagicMock()
        mock_view = MagicMock()
        mock_view.model_dump.return_value = {
            "workflow_id": str(wf_id),
            "comment": "Đã duyệt mô hình — đạt chuẩn kiểm định ✓",
        }
        mock_ps.get_workflow_provenance.return_value = mock_view
        mock_ps_cls.return_value = mock_ps

        # Simulate Windows cp1252 console stream that crashes on unescaped Vietnamese/Unicode.
        raw_buffer = io.BytesIO()
        cp1252_stream = io.TextIOWrapper(raw_buffer, encoding="cp1252", errors="strict")
        monkeypatch.setattr(sys, "stdout", cp1252_stream)

        exit_code = main(["provenance", "--workflow-id", str(wf_id)])
        assert exit_code == 0
        cp1252_stream.flush()
        rendered = raw_buffer.getvalue().decode("ascii")
        data = json.loads(rendered)
        assert data["workflow_id"] == str(wf_id)
        assert data["comment"] == "Đã duyệt mô hình — đạt chuẩn kiểm định ✓"


def test_cli_provenance_missing_flags_raises_value_error() -> None:
    with patch("ai_lifecycle.cli.main.get_session_factory"):
        ns = SimpleNamespace(workflow_id=None, model_version_id=None, review_decision_id=None)
        with pytest.raises(ValueError, match="--workflow-id"):
            handle_provenance(ns)  # type: ignore[arg-type]


def test_cli_verify_passes_only_when_all_5_checks_pass(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert PRIMARY_CV_REF == "python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin"
    assert (
        SECONDARY_DETECTION_REF == "python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin"
    )
    artifact_root = tmp_path / "artifacts"
    artifact_root.mkdir()
    fake_settings = SimpleNamespace(artifact_root=artifact_root)
    ok_readiness = DatabaseReadinessResult(
        database_connected=True,
        alembic_current=("d83e5a17c402",),
        alembic_expected_heads=("d83e5a17c402",),
        schema_current=True,
        error=None,
    )

    with (
        patch("ai_lifecycle.cli.main.get_settings", return_value=fake_settings),
        patch("ai_lifecycle.cli.main.check_database_readiness", return_value=ok_readiness),
        patch("ai_lifecycle.plugin_management.loader.LocalPythonPluginLoader") as mock_loader_cls,
    ):
        mock_loader = MagicMock()
        p1 = MagicMock()
        p1.metadata.plugin_id = "primary-cv-classifier"
        p2 = MagicMock()
        p2.metadata.plugin_id = "secondary-bbox-detector"
        mock_loader.load.side_effect = [p1, p2]
        mock_loader_cls.return_value = mock_loader

        assert main(["verify"]) == 0
        assert mock_loader.load.call_args_list == [
            call(PRIMARY_CV_REF),
            call(SECONDARY_DETECTION_REF),
        ]
        data = json.loads(capsys.readouterr().out)
        assert data["status"] == "PASS"
        assert data["diagnostics"]["artifact_root_accessible"] is True
        assert data["diagnostics"]["database_connected"] is True
        assert data["diagnostics"]["schema_current"] is True
        assert data["diagnostics"]["alembic_head"] == "d83e5a17c402"


@pytest.mark.parametrize(
    ("missing_root", "readiness", "plugin_error"),
    [
        (
            True,
            DatabaseReadinessResult(
                database_connected=True,
                alembic_current=("d83e5a17c402",),
                alembic_expected_heads=("d83e5a17c402",),
                schema_current=True,
            ),
            False,
        ),
        (
            False,
            DatabaseReadinessResult(
                database_connected=False,
                alembic_current=(),
                alembic_expected_heads=("d83e5a17c402",),
                schema_current=False,
                error="Database connectivity check failed",
            ),
            False,
        ),
        (
            False,
            DatabaseReadinessResult(
                database_connected=True,
                alembic_current=("stale_rev",),
                alembic_expected_heads=("d83e5a17c402",),
                schema_current=False,
                error="Database schema revision does not match expected Alembic head",
            ),
            False,
        ),
        (
            False,
            DatabaseReadinessResult(
                database_connected=True,
                alembic_current=("d83e5a17c402",),
                alembic_expected_heads=("d83e5a17c402",),
                schema_current=True,
            ),
            True,
        ),
    ],
)
def test_cli_verify_fails_closed_and_never_creates_missing_root(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    missing_root: bool,
    readiness: DatabaseReadinessResult,
    plugin_error: bool,
) -> None:
    artifact_root = tmp_path / "missing_artifacts"
    if not missing_root:
        artifact_root.mkdir()
    fake_settings = SimpleNamespace(artifact_root=artifact_root)

    with (
        patch("ai_lifecycle.cli.main.get_settings", return_value=fake_settings),
        patch("ai_lifecycle.cli.main.check_database_readiness", return_value=readiness),
        patch("ai_lifecycle.plugin_management.loader.LocalPythonPluginLoader") as mock_loader_cls,
    ):
        mock_loader = MagicMock()
        if plugin_error:
            mock_loader.load.side_effect = RuntimeError("broken plugin")
        else:
            p = MagicMock()
            p.metadata.plugin_id = "ok"
            mock_loader.load.return_value = p
        mock_loader_cls.return_value = mock_loader

        assert main(["verify"]) == 1
        data = json.loads(capsys.readouterr().out)
        assert data["status"] == "FAIL"
        if missing_root:
            assert data["diagnostics"]["artifact_root_accessible"] is False
            assert not artifact_root.exists()


def test_check_database_readiness_runs_select_1_before_alembic_version() -> None:
    assert get_expected_alembic_heads() == ("d83e5a17c402",)

    # Case 1: Connected + schema matches head -> ready, rolled back & closed.
    executed: list[str] = []
    rolled_back = False
    closed = False

    class _OkSession:
        def execute(self, stmt: Any) -> Any:
            sql = str(stmt)
            executed.append(sql)
            if "alembic_version" in sql:
                return SimpleNamespace(
                    scalars=lambda: SimpleNamespace(all=lambda: ["d83e5a17c402"])
                )
            return SimpleNamespace(scalar=lambda: 1)

        def rollback(self) -> None:
            nonlocal rolled_back
            rolled_back = True

        def close(self) -> None:
            nonlocal closed
            closed = True

    res_ok = check_database_readiness(session_factory=lambda: _OkSession())  # type: ignore[arg-type,return-value]
    assert executed == [
        "SET TRANSACTION READ ONLY",
        "SELECT 1",
        "SELECT version_num FROM alembic_version",
    ]
    assert rolled_back and closed
    assert res_ok.database_connected is True
    assert res_ok.schema_current is True
    assert res_ok.alembic_current == ("d83e5a17c402",)
    assert res_ok.error is None

    # Case 2: SELECT 1 succeeds, alembic_version missing -> connected=True, schema_current=False.
    executed2: list[str] = []

    class _MissingTableSession:
        def execute(self, stmt: Any) -> Any:
            sql = str(stmt)
            executed2.append(sql)
            if "alembic_version" in sql:
                raise RuntimeError("UndefinedTable: alembic_version")
            return SimpleNamespace(scalar=lambda: 1)

        def rollback(self) -> None:
            pass

        def close(self) -> None:
            pass

    res_missing = check_database_readiness(session_factory=lambda: _MissingTableSession())  # type: ignore[arg-type,return-value]
    assert executed2[:2] == ["SET TRANSACTION READ ONLY", "SELECT 1"]
    assert res_missing.database_connected is True
    assert res_missing.schema_current is False
    assert res_missing.alembic_current == ()
    assert res_missing.error == "Alembic version table unavailable or unreadable"

    # Case 3: DB unreachable -> database_connected=False, secret password never leaked!
    def _boom_factory() -> Any:
        raise RuntimeError("postgresql+pg8000://user:TOP_SECRET_PW@localhost:55432/db")

    res_down = check_database_readiness(session_factory=_boom_factory)
    assert res_down.database_connected is False
    assert res_down.schema_current is False
    assert res_down.error == "Database connectivity check failed"
    assert "TOP_SECRET_PW" not in (res_down.error or "")

    # Case 4: Missing alembic.ini -> fails closed cleanly without DB connection.
    res_no_ini = check_database_readiness(
        alembic_ini_path=Path("nonexistent_alembic_config_w2e.ini"),
        session_factory=_boom_factory,
    )
    assert res_no_ini.database_connected is False
    assert res_no_ini.alembic_expected_heads == ()
    assert res_no_ini.schema_current is False
    assert res_no_ini.error == "Alembic migration metadata unavailable"

    # Case 5: Schema drift -> database_connected=True, schema_current=False.
    class _DriftSession:
        def execute(self, stmt: Any) -> Any:
            if "alembic_version" in str(stmt):
                return SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: ["stale_rev"]))
            return SimpleNamespace(scalar=lambda: 1)

        def rollback(self) -> None:
            pass

        def close(self) -> None:
            pass

    res_drift = check_database_readiness(session_factory=lambda: _DriftSession())  # type: ignore[arg-type,return-value]
    assert res_drift.database_connected is True
    assert res_drift.schema_current is False
    assert res_drift.alembic_current == ("stale_rev",)
    assert res_drift.error == "Database schema revision does not match expected Alembic head"


def test_cli_error_handling_returns_exit_1(capsys: pytest.CaptureFixture[str]) -> None:
    with patch("ai_lifecycle.cli.main.get_session_factory") as mock_factory:
        mock_factory.side_effect = RuntimeError("DB connection refused")
        exit_code = main(["list-reviews"])
        assert exit_code == 1

        captured = capsys.readouterr()
        data = json.loads(captured.err)
        assert data["status"] == "ERROR"
        assert data["error_type"] == "RuntimeError"


def test_cli_module_subprocess_entrypoint() -> None:
    """Exercise `python -B -m ai_lifecycle.cli` (cli/__main__.py) via real subprocess."""
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("DATABASE_URL", None)

    help_proc = subprocess.run(
        [sys.executable, "-B", "-m", "ai_lifecycle.cli", "--help"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert help_proc.returncode == 0
    assert "seed-demo" in help_proc.stdout
    assert "verify" in help_proc.stdout

    # Subprocess with missing DATABASE_URL fails cleanly with JSON error on stderr and exit 1.
    err_proc = subprocess.run(
        [sys.executable, "-B", "-m", "ai_lifecycle.cli", "list-reviews"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert err_proc.returncode == 1
    payload = json.loads(err_proc.stderr)
    assert payload["status"] == "ERROR"
    assert payload["error_type"] == "RuntimeError"
