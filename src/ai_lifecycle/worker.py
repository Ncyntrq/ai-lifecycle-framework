"""Background worker loop executing queued WorkflowJobs asynchronously."""

from __future__ import annotations

import logging
import signal
import sys
import time
from types import FrameType

from sqlalchemy.orm import Session, sessionmaker

from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.infrastructure.database import get_session_factory
from ai_lifecycle.infrastructure.local_artifact_store import LocalArtifactStore
from ai_lifecycle.workflow.evaluation import ModelEvaluationCoordinator
from ai_lifecycle.workflow.jobs import WorkflowJobService
from ai_lifecycle.workflow.orchestrator import WorkflowOrchestrator
from ai_lifecycle.workflow.preprocessing import SourcePreprocessingCoordinator
from ai_lifecycle.workflow.review import HumanReviewCoordinator
from ai_lifecycle.workflow.training import ModelTrainingCoordinator
from ai_lifecycle.workflow.validation import DomainValidationCoordinator

logger = logging.getLogger(__name__)


def build_orchestrator(
    session_factory: sessionmaker[Session],
    store: LocalArtifactStore,
) -> WorkflowOrchestrator:
    return WorkflowOrchestrator(
        session_factory=session_factory,
        validation_coordinator=DomainValidationCoordinator(session_factory),
        preprocessing_coordinator=SourcePreprocessingCoordinator(session_factory, store),
        training_coordinator=ModelTrainingCoordinator(session_factory, store),
        evaluation_coordinator=ModelEvaluationCoordinator(session_factory, store),
        human_review_coordinator=HumanReviewCoordinator(session_factory),
        audit_service=AuditCommandService,
    )


def run_once(
    session_factory: sessionmaker[Session],
    store: LocalArtifactStore,
    *,
    orchestrator: WorkflowOrchestrator | None = None,
) -> bool:
    """Claim and execute at most one QUEUED WorkflowJob. Returns True if a job ran."""
    with session_factory() as session, session.begin():
        job = WorkflowJobService(session).claim_next_job()

    if job is None:
        return False

    actor = ActorContext(actor_id=job.actor_id, roles=frozenset(job.actor_roles))
    runner = orchestrator or build_orchestrator(session_factory, store)
    try:
        runner.run_until_review_or_terminal(job.workflow_id, actor)
    except Exception as exc:
        logger.exception("WorkflowJob %s (workflow=%s) failed: %s", job.id, job.workflow_id, exc)
        with session_factory() as session, session.begin():
            WorkflowJobService(session).fail_job(job.id, str(exc))
        return True

    with session_factory() as session, session.begin():
        WorkflowJobService(session).complete_job(job.id)
    return True


def run_worker_forever() -> int:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s [worker] %(message)s",
    )
    store = LocalArtifactStore(settings.artifact_root)
    factory = get_session_factory()
    poll_interval = max(0.2, float(settings.worker_poll_interval_seconds))
    running = True

    def _stop(_signum: int, _frame: FrameType | None) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    logger.info("Workflow worker started (poll_interval=%.2fs)", poll_interval)
    while running:
        try:
            did_work = run_once(factory, store)
        except Exception as exc:
            logger.exception("Worker poll iteration failed: %s", exc)
            did_work = False
        if not did_work and running:
            time.sleep(poll_interval)
    logger.info("Workflow worker stopped cleanly")
    return 0


if __name__ == "__main__":
    sys.exit(run_worker_forever())
