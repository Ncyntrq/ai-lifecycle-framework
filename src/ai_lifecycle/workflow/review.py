"""P0 Human Review workflow coordination across atomic review readiness and decision boundaries."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import UTC, datetime

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.schemas import AuditEventType, RecordAuditEventCommand
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.evaluation.contracts import EvaluationRunStatus, QualityGateDecision
from ai_lifecycle.evaluation.service import EvaluationQueryService
from ai_lifecycle.human_review.contracts import (
    ReviewDecisionType,
    ReviewTaskErrorInfo,
    ReviewTaskFailureCode,
    ReviewTaskStatus,
)
from ai_lifecycle.human_review.errors import HumanReviewError, ReviewTaskNotFoundError
from ai_lifecycle.human_review.schemas import (
    CreateReviewTaskCommand,
    RecordReviewDecisionCommand,
)
from ai_lifecycle.human_review.service import (
    HumanReviewCommandService,
    HumanReviewQueryService,
)
from ai_lifecycle.workflow.errors import (
    ReviewDecisionNotAllowedError,
    ReviewTaskAlreadyCreatedError,
    ReviewTaskCreationNotAllowedError,
    ReviewTaskWorkflowMismatchError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.repository import WorkflowRepository
from ai_lifecycle.workflow.review_contracts import (
    HumanReviewDecisionOutcome,
    ReviewTaskCreationOutcome,
    SubmitWorkflowReviewCommand,
)
from ai_lifecycle.workflow.schemas import WorkflowFailureReason
from ai_lifecycle.workflow.service import _to_snapshot
from ai_lifecycle.workflow.state import WorkflowState, require_transition


def submit_review_decision_in_session(
    session: Session,
    command: SubmitWorkflowReviewCommand,
    actor: ActorContext,
) -> HumanReviewDecisionOutcome:
    """Session-level atomic review decision submission helper.

    Requires Role.REVIEWER before database writes. Locks Workflow FOR UPDATE
    before ReviewTask FOR UPDATE, verifies provenance tracing to QualityGateResult(PASS),
    delegates decision recording to HumanReviewCommandService, transitions Workflow to
    APPROVED or REJECTED, and records the REVIEW_DECISION_RECORDED AuditEvent.
    """
    require_role(actor, Role.REVIEWER)
    command = SubmitWorkflowReviewCommand.model_validate(command)

    workflow = WorkflowRepository(session).get_for_update(command.workflow_id)
    if workflow is None:
        raise WorkflowNotFoundError(command.workflow_id)
    if workflow.state is not WorkflowState.WAITING_FOR_REVIEW:
        raise ReviewDecisionNotAllowedError(
            f"Review decision submission requires WAITING_FOR_REVIEW, got {workflow.state.value}"
        )

    eval_query = EvaluationQueryService(session)
    eval_run = eval_query.find_evaluation_run_by_workflow(workflow.id)
    if eval_run is None or eval_run.status is not EvaluationRunStatus.SUCCEEDED:
        raise ReviewDecisionNotAllowedError("Workflow has no SUCCEEDED EvaluationRun")
    eval_result = eval_query.find_evaluation_result_by_run(eval_run.id)
    if eval_result is None:
        raise ReviewDecisionNotAllowedError("Workflow has no EvaluationResult")
    gate_result = eval_query.find_quality_gate_result_by_evaluation_result(eval_result.id)
    if gate_result is None or gate_result.decision is not QualityGateDecision.PASS:
        raise ReviewDecisionNotAllowedError("Workflow has no PASS QualityGateResult")

    hr_query = HumanReviewQueryService(session)
    task = hr_query.get_review_task(command.review_task_id)
    if task is None:
        raise ReviewTaskNotFoundError(command.review_task_id)
    if task.quality_gate_result_id != gate_result.id:
        raise ReviewTaskWorkflowMismatchError(
            f"ReviewTask {command.review_task_id} does not belong to Workflow {workflow.id}"
        )
    if task.status is not ReviewTaskStatus.PENDING:
        raise ReviewDecisionNotAllowedError(
            f"Review decision submission requires PENDING ReviewTask, got {task.status.value}"
        )

    record_cmd = RecordReviewDecisionCommand(
        review_task_id=command.review_task_id,
        decision=command.decision,
        reviewer_id=actor.actor_id,
        comment=command.comment,
        metadata=command.metadata,
    )
    completion = HumanReviewCommandService(session).record_decision(record_cmd, actor)

    target_state = (
        WorkflowState.APPROVED
        if command.decision is ReviewDecisionType.APPROVE
        else WorkflowState.REJECTED
    )
    require_transition(workflow.state, target_state)
    workflow.state = target_state
    workflow.completed_at = completion.review_decision.decided_at
    workflow.failure_reason = None

    AuditCommandService(session).record_event(
        RecordAuditEventCommand(
            event_type=AuditEventType.REVIEW_DECISION_RECORDED,
            actor_id=actor.actor_id,
            target_type="review_decision",
            target_id=completion.review_decision.id,
            details={
                "workflow_id": str(workflow.id),
                "review_task_id": str(completion.review_task.id),
                "decision": command.decision.value,
            },
        )
    )
    session.flush()

    return HumanReviewDecisionOutcome(
        workflow=_to_snapshot(workflow),
        review_task=completion.review_task,
        review_decision=completion.review_decision,
    )


class HumanReviewCoordinator:
    """Coordinate Phase IX review task creation and atomic review decision workflows."""

    def __init__(self, session_factory: Callable[[], Session]) -> None:
        self._sessions = session_factory

    def create_review_task_after_pass(
        self, workflow_id: uuid.UUID, actor: ActorContext
    ) -> ReviewTaskCreationOutcome:
        """Create a PENDING ReviewTask after Quality Gate PASS and transition to WAITING_FOR_REVIEW.

        Requires Role.ML_ENGINEER and initiating ownership. If task creation fails,
        Tx1 rolls back (WAITING_FOR_REVIEW never commits) and recovery Tx2 locks Workflow
        and commits FAILED (stage='REVIEW_TASK_CREATION') + REVIEW_TASK_CREATION_FAILED audit.
        """
        require_role(actor, Role.ML_ENGINEER)

        prereqs_verified = False
        try:
            with self._sessions() as session, session.begin():
                workflow = WorkflowRepository(session).get_for_update(workflow_id)
                if workflow is None:
                    raise WorkflowNotFoundError(workflow_id)
                if workflow.initiated_by != actor.actor_id:
                    raise WorkflowOwnershipError(workflow_id)
                if workflow.state is not WorkflowState.IN_PROGRESS:
                    raise ReviewTaskCreationNotAllowedError(
                        f"Review task creation requires IN_PROGRESS, got {workflow.state.value}"
                    )

                eval_query = EvaluationQueryService(session)
                eval_run = eval_query.find_evaluation_run_by_workflow(workflow_id)
                if eval_run is None or eval_run.status is not EvaluationRunStatus.SUCCEEDED:
                    raise ReviewTaskCreationNotAllowedError(
                        "Review task creation requires a SUCCEEDED EvaluationRun"
                    )
                eval_result = eval_query.find_evaluation_result_by_run(eval_run.id)
                if eval_result is None:
                    raise ReviewTaskCreationNotAllowedError(
                        "Review task creation requires a committed EvaluationResult"
                    )
                gate_result = eval_query.find_quality_gate_result_by_evaluation_result(
                    eval_result.id
                )
                if gate_result is None:
                    raise ReviewTaskCreationNotAllowedError(
                        "Review task creation requires a committed QualityGateResult"
                    )
                if gate_result.decision is not QualityGateDecision.PASS:
                    raise ReviewTaskCreationNotAllowedError(
                        f"Review task creation requires PASS QualityGateResult, got "
                        f"{gate_result.decision.value}"
                    )

                hr_query = HumanReviewQueryService(session)
                if hr_query.find_review_task_by_quality_gate_result(gate_result.id) is not None:
                    raise ReviewTaskAlreadyCreatedError(
                        f"ReviewTask already created for Workflow: {workflow_id}"
                    )

                prereqs_verified = True

                hr_commands = HumanReviewCommandService(session)
                task = hr_commands.create_review_task(
                    CreateReviewTaskCommand(quality_gate_result_id=gate_result.id)
                )

                require_transition(workflow.state, WorkflowState.WAITING_FOR_REVIEW)
                workflow.state = WorkflowState.WAITING_FOR_REVIEW

                AuditCommandService(session).record_event(
                    RecordAuditEventCommand(
                        event_type=AuditEventType.REVIEW_TASK_CREATED,
                        actor_id=actor.actor_id,
                        target_type="review_task",
                        target_id=task.id,
                        details={
                            "workflow_id": str(workflow.id),
                            "quality_gate_result_id": str(gate_result.id),
                        },
                    )
                )
                session.flush()

                return ReviewTaskCreationOutcome(
                    workflow=_to_snapshot(workflow),
                    review_task=task,
                )
        except (
            WorkflowOwnershipError,
            WorkflowNotFoundError,
            ReviewTaskAlreadyCreatedError,
            ReviewTaskCreationNotAllowedError,
        ):
            raise
        except (HumanReviewError, SQLAlchemyError, Exception):
            if not prereqs_verified:
                raise
            # Recovery Tx2: lock Workflow in IN_PROGRESS and commit FAILED
            return self._record_task_creation_failure(workflow_id, actor)

    def _record_task_creation_failure(
        self, workflow_id: uuid.UUID, actor: ActorContext
    ) -> ReviewTaskCreationOutcome:
        with self._sessions() as session, session.begin():
            workflow = WorkflowRepository(session).get_for_update(workflow_id)
            if workflow is None:
                raise WorkflowNotFoundError(workflow_id)
            if workflow.initiated_by != actor.actor_id:
                raise WorkflowOwnershipError(workflow_id)
            if workflow.state is not WorkflowState.IN_PROGRESS:
                raise ReviewTaskCreationNotAllowedError(
                    "Cannot record review task creation failure: "
                    f"Workflow is {workflow.state.value}"
                )

            eval_query = EvaluationQueryService(session)
            eval_run = eval_query.find_evaluation_run_by_workflow(workflow_id)
            if eval_run is None or eval_run.status is not EvaluationRunStatus.SUCCEEDED:
                raise ReviewTaskCreationNotAllowedError(
                    "Cannot record review task creation failure: "
                    "Workflow requires a SUCCEEDED EvaluationRun"
                )
            eval_result = eval_query.find_evaluation_result_by_run(eval_run.id)
            if eval_result is None:
                raise ReviewTaskCreationNotAllowedError(
                    "Cannot record review task creation failure: "
                    "Workflow requires a committed EvaluationResult"
                )
            gate_result = eval_query.find_quality_gate_result_by_evaluation_result(eval_result.id)
            if gate_result is None or gate_result.decision is not QualityGateDecision.PASS:
                raise ReviewTaskCreationNotAllowedError(
                    "Cannot record review task creation failure: "
                    "Workflow requires a PASS QualityGateResult"
                )

            hr_query = HumanReviewQueryService(session)
            if hr_query.find_review_task_by_quality_gate_result(gate_result.id) is not None:
                raise ReviewTaskAlreadyCreatedError(
                    f"ReviewTask already created for Workflow: {workflow_id}"
                )

            require_transition(workflow.state, WorkflowState.FAILED)
            workflow.state = WorkflowState.FAILED
            workflow.completed_at = datetime.now(UTC)
            info = ReviewTaskErrorInfo.for_code(ReviewTaskFailureCode.CREATION_FAILED)
            reason = WorkflowFailureReason(
                code=ReviewTaskFailureCode.CREATION_FAILED,
                stage="REVIEW_TASK_CREATION",
                message=info.message,
            )
            workflow.failure_reason = reason.model_dump(mode="json")
            session.flush()

            AuditCommandService(session).record_event(
                RecordAuditEventCommand(
                    event_type=AuditEventType.REVIEW_TASK_CREATION_FAILED,
                    actor_id=actor.actor_id,
                    target_type="workflow",
                    target_id=workflow.id,
                    details={
                        "stage": "REVIEW_TASK_CREATION",
                        "failure_code": ReviewTaskFailureCode.CREATION_FAILED.value,
                    },
                )
            )
            session.flush()

            return ReviewTaskCreationOutcome(
                workflow=_to_snapshot(workflow),
                review_task=None,
            )

    def submit_review_decision(
        self, command: SubmitWorkflowReviewCommand, actor: ActorContext
    ) -> HumanReviewDecisionOutcome:
        """Submit a human review decision in a single atomic transaction.

        On any exception, rolls back completely: zero ReviewDecision persisted,
        ReviewTask remains PENDING, and Workflow remains WAITING_FOR_REVIEW.
        """
        require_role(actor, Role.REVIEWER)
        with self._sessions() as session, session.begin():
            return submit_review_decision_in_session(session, command, actor)


__all__ = [
    "HumanReviewCoordinator",
    "submit_review_decision_in_session",
]
