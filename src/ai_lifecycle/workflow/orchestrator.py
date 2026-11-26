"""Sequential WorkflowOrchestrator for P0 lifecycle execution.

Executes all lifecycle stages in-process in a fixed sequential order, with each
stage owning its own short independent transaction(s) and atomic AuditEvent
emissions. No database transaction or row lock is ever held across stage or
coordinator invocations.

Fail-fast policy: execution stops immediately on any non-continuable business
outcome (``VALIDATION_FAILED``, ``GATE_FAILED``, ``WAITING_FOR_REVIEW``, ``FAILED``).
The orchestrator never auto-approves a human review decision.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    PluginResolver,
    ResolvedCapability,
)
from ai_lifecycle.workflow.errors import WorkflowNotFoundError, WorkflowOwnershipError
from ai_lifecycle.workflow.schemas import WorkflowFailureReason, WorkflowSnapshot
from ai_lifecycle.workflow.state import InvalidWorkflowTransitionError, WorkflowState

if TYPE_CHECKING:
    from ai_lifecycle.workflow.evaluation import ModelEvaluationCoordinator
    from ai_lifecycle.workflow.preprocessing import SourcePreprocessingCoordinator
    from ai_lifecycle.workflow.review import HumanReviewCoordinator
    from ai_lifecycle.workflow.training import ModelTrainingCoordinator
    from ai_lifecycle.workflow.validation import DomainValidationCoordinator


def _to_error_dict(failure_reason: WorkflowFailureReason | None) -> dict[str, Any] | None:
    """Serialize a WorkflowFailureReason to a plain dict for WorkflowOrchestrationOutcome."""
    if failure_reason is None:
        return None
    return failure_reason.model_dump(mode="json")


class WorkflowOrchestrationOutcome(BaseModel):
    """Frozen DTO carrying the final state after orchestration completes or stops."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        validate_default=True,
        revalidate_instances="always",
    )

    workflow_id: uuid.UUID
    final_state: WorkflowState
    stage_reached: str
    error_info: dict[str, Any] | None = None


class WorkflowOrchestrator:
    """Execute the full P0 lifecycle pipeline up to human review or terminal stop.

    Each stage delegates to the matching coordinator, which owns its own short
    independent session(s), transaction(s), and atomic ``AuditEvent`` emissions.

    Constructor parameters
    ----------------------
    session_factory:
        Zero-argument callable returning a new ``sqlalchemy.orm.Session`` context
        manager (the same factory accepted by all coordinator classes).
    validation_coordinator:
        ``DomainValidationCoordinator`` instance.
    preprocessing_coordinator:
        ``SourcePreprocessingCoordinator`` instance.
    training_coordinator:
        ``ModelTrainingCoordinator`` instance.
    evaluation_coordinator:
        ``ModelEvaluationCoordinator`` instance.
    human_review_coordinator:
        ``HumanReviewCoordinator`` instance.
    audit_service:
        Optional factory retained for backward caller compatibility. All stage
        audit events are emitted atomically inside owning command services and
        coordinators; the orchestrator performs zero detached audit writes.
    resolver_factory:
        Optional DI override forwarded to ``WorkflowStartCoordinator`` in Step 1.
    capability_verifier:
        Optional detached verifier forwarded to ``WorkflowStartCoordinator`` in Step 1.
    """

    def __init__(
        self,
        session_factory: Callable[[], Session],
        validation_coordinator: DomainValidationCoordinator,
        preprocessing_coordinator: SourcePreprocessingCoordinator,
        training_coordinator: ModelTrainingCoordinator,
        evaluation_coordinator: ModelEvaluationCoordinator,
        human_review_coordinator: HumanReviewCoordinator,
        audit_service: Callable[[Session], AuditCommandService] = AuditCommandService,
        *,
        resolver_factory: Callable[[Session], PluginResolver] | None = None,
        capability_verifier: Callable[[PluginCapabilityVerificationInput], ResolvedCapability]
        | None = None,
    ) -> None:
        self._sessions = session_factory
        self._validation = validation_coordinator
        self._preprocessing = preprocessing_coordinator
        self._training = training_coordinator
        self._evaluation = evaluation_coordinator
        self._review = human_review_coordinator
        self._audit_factory = audit_service
        self._resolver_factory = resolver_factory
        self._capability_verifier = capability_verifier

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run_until_review_or_terminal(
        self, workflow_id: uuid.UUID, actor: ActorContext
    ) -> WorkflowOrchestrationOutcome:
        """Execute stages sequentially until review or terminal, then return.

        Stops at the first non-continuable outcome and always returns a
        ``WorkflowOrchestrationOutcome`` — it never raises on business failures.
        Infrastructure exceptions (e.g. ``SQLAlchemyError``) propagate.
        """
        # ----------------------------------------------------------------
        # Step 1 — Start workflow (when CREATED) or accept already-IN_PROGRESS.
        # ----------------------------------------------------------------
        snapshot = self._step_start(workflow_id, actor)
        if snapshot.state is WorkflowState.FAILED:
            return WorkflowOrchestrationOutcome(
                workflow_id=workflow_id,
                final_state=WorkflowState.FAILED,
                stage_reached="START",
                error_info=_to_error_dict(snapshot.failure_reason),
            )

        # ----------------------------------------------------------------
        # Step 2 — Domain validation.
        # ----------------------------------------------------------------
        validation_outcome = self._validation.execute_validation(workflow_id, actor)
        wf_after_validation = validation_outcome.workflow
        if wf_after_validation.state in (WorkflowState.VALIDATION_FAILED, WorkflowState.FAILED):
            return WorkflowOrchestrationOutcome(
                workflow_id=workflow_id,
                final_state=wf_after_validation.state,
                stage_reached="VALIDATION",
                error_info=_to_error_dict(wf_after_validation.failure_reason),
            )

        # ----------------------------------------------------------------
        # Step 3 — Source preprocessing (when enabled).
        # ----------------------------------------------------------------
        preprocessing_outcome = self._preprocessing.execute_preprocessing_if_required(
            workflow_id, actor
        )
        wf_after_prep = preprocessing_outcome.workflow
        if wf_after_prep.state is WorkflowState.FAILED:
            return WorkflowOrchestrationOutcome(
                workflow_id=workflow_id,
                final_state=WorkflowState.FAILED,
                stage_reached="PREPROCESSING",
                error_info=_to_error_dict(wf_after_prep.failure_reason),
            )

        # ----------------------------------------------------------------
        # Step 4 — Model training and registration.
        # ----------------------------------------------------------------
        training_outcome = self._training.execute_training(workflow_id, actor)
        wf_after_training = training_outcome.workflow
        if wf_after_training.state is WorkflowState.FAILED:
            training_stage = (
                "MODEL_REGISTRATION"
                if wf_after_training.failure_reason is not None
                and wf_after_training.failure_reason.stage == "MODEL_REGISTRATION"
                else "TRAINING"
            )
            return WorkflowOrchestrationOutcome(
                workflow_id=workflow_id,
                final_state=WorkflowState.FAILED,
                stage_reached=training_stage,
                error_info=_to_error_dict(wf_after_training.failure_reason),
            )

        # ----------------------------------------------------------------
        # Step 5 — Evaluation and Quality Gate.
        # ----------------------------------------------------------------
        eval_gate_outcome = self._evaluation.execute_evaluation_and_gate(workflow_id, actor)
        wf_after_eval = eval_gate_outcome.workflow
        if wf_after_eval.state in (WorkflowState.GATE_FAILED, WorkflowState.FAILED):
            eval_stage = (
                "QUALITY_GATE"
                if wf_after_eval.state is WorkflowState.GATE_FAILED
                or (
                    wf_after_eval.failure_reason is not None
                    and wf_after_eval.failure_reason.stage == "QUALITY_GATE"
                )
                else "EVALUATION"
            )
            return WorkflowOrchestrationOutcome(
                workflow_id=workflow_id,
                final_state=wf_after_eval.state,
                stage_reached=eval_stage,
                error_info=_to_error_dict(wf_after_eval.failure_reason),
            )

        # ----------------------------------------------------------------
        # Step 6 — Human review task creation.
        # ----------------------------------------------------------------
        review_outcome = self._review.create_review_task_after_pass(workflow_id, actor)
        wf_after_review = review_outcome.workflow
        return WorkflowOrchestrationOutcome(
            workflow_id=workflow_id,
            final_state=wf_after_review.state,
            stage_reached=(
                "WAITING_FOR_REVIEW"
                if wf_after_review.state is WorkflowState.WAITING_FOR_REVIEW
                else "REVIEW_TASK_CREATION_FAILED"
            ),
            error_info=_to_error_dict(wf_after_review.failure_reason),
        )

    # ------------------------------------------------------------------
    # Private helpers — Step 1 (start)
    # ------------------------------------------------------------------

    def _step_start(self, workflow_id: uuid.UUID, actor: ActorContext) -> WorkflowSnapshot:
        """Start a CREATED workflow via lock-free coordinator or accept already-IN_PROGRESS."""
        from ai_lifecycle.workflow.service import WorkflowQueryService, WorkflowStartCoordinator

        require_role(actor, Role.ML_ENGINEER)

        with self._sessions() as session, session.begin():
            workflow = WorkflowQueryService(session).get_workflow(workflow_id)
            if workflow is None:
                raise WorkflowNotFoundError(workflow_id)
            if workflow.initiated_by != actor.actor_id:
                raise WorkflowOwnershipError(workflow_id)
            if workflow.state is WorkflowState.IN_PROGRESS:
                return workflow
            if workflow.state is not WorkflowState.CREATED:
                raise InvalidWorkflowTransitionError(workflow.state, WorkflowState.IN_PROGRESS)

        start_coordinator = WorkflowStartCoordinator(
            self._sessions,
            capability_verifier=self._capability_verifier,
            resolver_factory=self._resolver_factory,
        )
        return start_coordinator.start_workflow(workflow_id, actor)


__all__ = [
    "WorkflowOrchestrationOutcome",
    "WorkflowOrchestrator",
]
