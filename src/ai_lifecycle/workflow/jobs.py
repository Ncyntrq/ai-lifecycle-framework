"""PostgreSQL-backed asynchronous Workflow execution job queue service."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.workflow.errors import (
    WorkflowJobConflictError,
    WorkflowJobNotFoundError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.models import Workflow, WorkflowJob
from ai_lifecycle.workflow.state import WorkflowState


class WorkflowJobStatus(StrEnum):
    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class WorkflowJobSnapshot(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: uuid.UUID
    workflow_id: uuid.UUID
    actor_id: uuid.UUID
    actor_roles: tuple[Role, ...]
    status: WorkflowJobStatus
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    error_message: str | None


def _to_snapshot(job: WorkflowJob) -> WorkflowJobSnapshot:
    return WorkflowJobSnapshot(
        id=job.id,
        workflow_id=job.workflow_id,
        actor_id=job.actor_id,
        actor_roles=tuple(sorted((Role(r) for r in job.actor_roles), key=lambda r: r.value)),
        status=WorkflowJobStatus(job.status),
        created_at=job.created_at,
        started_at=job.started_at,
        completed_at=job.completed_at,
        error_message=job.error_message,
    )


class WorkflowJobService:
    """Manage background workflow execution jobs; caller owns commit/rollback."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def enqueue_job(self, workflow_id: uuid.UUID, actor: ActorContext) -> WorkflowJobSnapshot:
        require_role(actor, Role.ML_ENGINEER)

        stmt = select(Workflow).where(Workflow.id == workflow_id).with_for_update()
        workflow = self._session.scalars(stmt).first()
        if workflow is None:
            raise WorkflowNotFoundError(workflow_id)
        if workflow.initiated_by != actor.actor_id:
            raise WorkflowOwnershipError(workflow_id)
        if workflow.state not in {WorkflowState.CREATED, WorkflowState.IN_PROGRESS}:
            raise WorkflowJobConflictError(
                f"Workflow {workflow_id} in state {workflow.state.value} cannot be enqueued"
            )

        active_stmt = (
            select(WorkflowJob)
            .where(
                WorkflowJob.workflow_id == workflow_id,
                WorkflowJob.status.in_(
                    [WorkflowJobStatus.QUEUED.value, WorkflowJobStatus.RUNNING.value]
                ),
            )
            .with_for_update()
        )
        if self._session.scalars(active_stmt).first() is not None:
            raise WorkflowJobConflictError(
                f"Workflow {workflow_id} already has an active queued or running job"
            )

        job = WorkflowJob(
            id=uuid.uuid4(),
            workflow_id=workflow_id,
            actor_id=actor.actor_id,
            actor_roles=sorted(r.value for r in actor.roles),
            status=WorkflowJobStatus.QUEUED.value,
            created_at=datetime.now(UTC),
        )
        self._session.add(job)
        self._session.flush()
        return _to_snapshot(job)

    def claim_next_job(self) -> WorkflowJobSnapshot | None:
        """Atomically claim the oldest QUEUED job using FOR UPDATE SKIP LOCKED."""
        stmt = (
            select(WorkflowJob)
            .where(WorkflowJob.status == WorkflowJobStatus.QUEUED.value)
            .order_by(WorkflowJob.created_at.asc(), WorkflowJob.id.asc())
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        job = self._session.scalars(stmt).first()
        if job is None:
            return None
        job.status = WorkflowJobStatus.RUNNING.value
        job.started_at = datetime.now(UTC)
        self._session.flush()
        return _to_snapshot(job)

    def complete_job(self, job_id: uuid.UUID) -> WorkflowJobSnapshot:
        job = self._session.get(WorkflowJob, job_id)
        if job is None:
            raise WorkflowJobNotFoundError(job_id)
        now = datetime.now(UTC)
        job.status = WorkflowJobStatus.SUCCEEDED.value
        job.completed_at = max(now, job.started_at) if job.started_at is not None else now
        job.error_message = None
        self._session.flush()
        return _to_snapshot(job)

    def fail_job(self, job_id: uuid.UUID, error_message: str) -> WorkflowJobSnapshot:
        job = self._session.get(WorkflowJob, job_id)
        if job is None:
            raise WorkflowJobNotFoundError(job_id)
        now = datetime.now(UTC)
        job.status = WorkflowJobStatus.FAILED.value
        job.completed_at = max(now, job.started_at) if job.started_at is not None else now
        job.error_message = error_message[:4000]
        self._session.flush()
        return _to_snapshot(job)

    def get_job(self, job_id: uuid.UUID) -> WorkflowJobSnapshot:
        job = self._session.get(WorkflowJob, job_id)
        if job is None:
            raise WorkflowJobNotFoundError(job_id)
        return _to_snapshot(job)

    def get_latest_job_for_workflow(self, workflow_id: uuid.UUID) -> WorkflowJobSnapshot:
        stmt = (
            select(WorkflowJob)
            .where(WorkflowJob.workflow_id == workflow_id)
            .order_by(WorkflowJob.created_at.desc(), WorkflowJob.id.desc())
            .limit(1)
        )
        job = self._session.scalars(stmt).first()
        if job is None:
            raise WorkflowJobNotFoundError(workflow_id)
        return _to_snapshot(job)
