"""Unit and API tests for asynchronous WorkflowJob queuing and worker execution."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from _asgi_client import AsgiTestClient
from ai_lifecycle.api.dependencies import get_workflow_job_service
from ai_lifecycle.api.main import create_app
from ai_lifecycle.common.authorization import Role
from ai_lifecycle.infrastructure.local_artifact_store import LocalArtifactStore
from ai_lifecycle.worker import run_once
from ai_lifecycle.workflow.errors import WorkflowJobConflictError, WorkflowJobNotFoundError
from ai_lifecycle.workflow.jobs import WorkflowJobSnapshot, WorkflowJobStatus


def _job_snapshot(
    workflow_id: uuid.UUID,
    actor_id: uuid.UUID,
    status: WorkflowJobStatus = WorkflowJobStatus.QUEUED,
) -> WorkflowJobSnapshot:
    return WorkflowJobSnapshot(
        id=uuid.uuid4(),
        workflow_id=workflow_id,
        actor_id=actor_id,
        actor_roles=(Role.ML_ENGINEER,),
        status=status,
        created_at=datetime.now(UTC),
        started_at=None,
        completed_at=None,
        error_message=None,
    )


def test_run_async_and_job_status_routes() -> None:
    wf_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    snap = _job_snapshot(wf_id, actor_id, WorkflowJobStatus.QUEUED)

    app = create_app()
    job_service = MagicMock()
    job_service.enqueue_job.return_value = snap
    job_service.get_latest_job_for_workflow.return_value = snap
    app.dependency_overrides[get_workflow_job_service] = lambda: job_service

    client = AsgiTestClient(app)
    ml_headers = {"X-Actor-Id": str(actor_id), "X-Actor-Roles": Role.ML_ENGINEER.value}
    reviewer_headers = {"X-Actor-Id": str(actor_id), "X-Actor-Roles": Role.REVIEWER.value}

    queued = client.post(f"/workflows/{wf_id}/run-async", headers=ml_headers)
    assert queued.status_code == 202
    assert queued.json()["status"] == "QUEUED"

    status_ok = client.get(f"/workflows/{wf_id}/job", headers=reviewer_headers)
    assert status_ok.status_code == 200
    assert status_ok.json()["id"] == str(snap.id)

    job_service.enqueue_job.side_effect = WorkflowJobConflictError("duplicate active job")
    conflict = client.post(f"/workflows/{wf_id}/run-async", headers=ml_headers)
    assert conflict.status_code == 409

    job_service.get_latest_job_for_workflow.side_effect = WorkflowJobNotFoundError(wf_id)
    missing = client.get(f"/workflows/{wf_id}/job", headers=ml_headers)
    assert missing.status_code == 404


def test_worker_run_once_handles_idle_success_and_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_session = MagicMock()
    fake_cm = MagicMock()
    fake_cm.__enter__.return_value = fake_session
    fake_cm.__exit__.return_value = False
    factory = MagicMock(return_value=fake_cm)

    store = LocalArtifactStore(tmp_path)
    wf_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    claimed_job = _job_snapshot(wf_id, actor_id, WorkflowJobStatus.RUNNING)

    job_svc = MagicMock()
    monkeypatch.setattr("ai_lifecycle.worker.WorkflowJobService", lambda _sess: job_svc)

    # 1. Idle queue
    job_svc.claim_next_job.return_value = None
    assert run_once(factory, store, orchestrator=MagicMock()) is False

    # 2. Successful run
    job_svc.claim_next_job.return_value = claimed_job
    orch_ok = MagicMock()
    assert run_once(factory, store, orchestrator=orch_ok) is True
    orch_ok.run_until_review_or_terminal.assert_called_once()
    job_svc.complete_job.assert_called_once_with(claimed_job.id)

    # 3. Failing run records failure on job and keeps worker alive
    job_svc.complete_job.reset_mock()
    orch_fail = MagicMock()
    orch_fail.run_until_review_or_terminal.side_effect = RuntimeError("worker boom")
    assert run_once(factory, store, orchestrator=orch_fail) is True
    job_svc.fail_job.assert_called_once_with(claimed_job.id, "worker boom")
