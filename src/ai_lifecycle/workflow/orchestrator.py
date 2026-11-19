"""Sequential WorkflowOrchestrator for P0 lifecycle execution.

Executes all lifecycle stages in-process in a fixed sequential order, with each
stage owning its own short independent transaction(s).  No database transaction
or row lock is ever held across stage or coordinator invocations.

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

from ai_lifecycle.audit_provenance.schemas import AuditEventType, RecordAuditEventCommand
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext
from ai_lifecycle.workflow.schemas import WorkflowFailureReason, WorkflowSnapshot
from ai_lifecycle.workflow.state import WorkflowState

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
    independent session(s) and transaction(s).  After each stage the orchestrator
    opens a new short session to emit the corresponding audit event and to read the
    current workflow state before deciding whether to continue.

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
        Callable ``(session) -> AuditCommandService`` — in practice, callers pass
        ``AuditCommandService`` (the class itself is callable with this signature).
    """

    def __init__(
        self,
        session_factory: Callable[[], Session],
        validation_coordinator: DomainValidationCoordinator,
        preprocessing_coordinator: SourcePreprocessingCoordinator,
        training_coordinator: ModelTrainingCoordinator,
        evaluation_coordinator: ModelEvaluationCoordinator,
        human_review_coordinator: HumanReviewCoordinator,
        audit_service: Callable[[Session], AuditCommandService],
    ) -> None:
        self._sessions = session_factory
        self._validation = validation_coordinator
        self._preprocessing = preprocessing_coordinator
        self._training = training_coordinator
        self._evaluation = evaluation_coordinator
        self._review = human_review_coordinator
        self._audit_factory = audit_service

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
        # Step 1 — Start workflow (only when CREATED).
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
        self._emit_audit_for_validation(validation_outcome, actor)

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
        if getattr(preprocessing_outcome, "preprocessing_required", True):
            self._emit_audit_for_preprocessing(preprocessing_outcome, actor)

        wf_after_prep = preprocessing_outcome.workflow
        if wf_after_prep.state is WorkflowState.FAILED:
            return WorkflowOrchestrationOutcome(
                workflow_id=workflow_id,
                final_state=WorkflowState.FAILED,
                stage_reached="PREPROCESSING",
                error_info=_to_error_dict(wf_after_prep.failure_reason),
            )

        # ----------------------------------------------------------------
        # Step 4 — Model training.
        # ----------------------------------------------------------------
        training_outcome = self._training.execute_training(workflow_id, actor)
        self._emit_audit_for_training(training_outcome, actor)

        wf_after_training = training_outcome.workflow
        if wf_after_training.state is WorkflowState.FAILED:
            return WorkflowOrchestrationOutcome(
                workflow_id=workflow_id,
                final_state=WorkflowState.FAILED,
                stage_reached="TRAINING",
                error_info=_to_error_dict(wf_after_training.failure_reason),
            )

        # ----------------------------------------------------------------
        # Step 5 — Evaluation and Quality Gate.
        # ----------------------------------------------------------------
        eval_gate_outcome = self._evaluation.execute_evaluation_and_gate(workflow_id, actor)
        self._emit_audit_for_evaluation_and_gate(eval_gate_outcome, actor)

        wf_after_eval = eval_gate_outcome.workflow
        if wf_after_eval.state in (WorkflowState.GATE_FAILED, WorkflowState.FAILED):
            return WorkflowOrchestrationOutcome(
                workflow_id=workflow_id,
                final_state=wf_after_eval.state,
                stage_reached="EVALUATION",
                error_info=_to_error_dict(wf_after_eval.failure_reason),
            )

        # ----------------------------------------------------------------
        # Step 6 — Human review task creation.
        # ----------------------------------------------------------------
        review_outcome = self._review.create_review_task_after_pass(workflow_id, actor)
        # Note: HumanReviewCoordinator already emits REVIEW_TASK_CREATED /
        # REVIEW_TASK_CREATION_FAILED internally (within its own short Tx).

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
        """Call start_workflow in a short Tx, then emit the matching audit event."""
        from ai_lifecycle.workflow.service import WorkflowCommandService

        with self._sessions() as session, session.begin():
            svc = WorkflowCommandService(session)
            snapshot = svc.start_workflow(workflow_id, actor)
            event_type = (
                AuditEventType.WORKFLOW_STARTED
                if snapshot.state is WorkflowState.IN_PROGRESS
                else AuditEventType.WORKFLOW_START_FAILED
            )
            details: dict[str, Any] = {"state": snapshot.state.value}
            if snapshot.failure_reason is not None:
                details["failure_reason"] = _to_error_dict(snapshot.failure_reason)
            self._audit_factory(session).record_event(
                RecordAuditEventCommand(
                    event_type=event_type,
                    actor_id=actor.actor_id,
                    target_type="workflow",
                    target_id=workflow_id,
                    details=details,
                )
            )
        return snapshot

    # ------------------------------------------------------------------
    # Private helpers — audit event emission (steps 2-5)
    # ------------------------------------------------------------------

    def _emit_audit(
        self,
        event_type: AuditEventType,
        actor: ActorContext,
        target_type: str,
        target_id: uuid.UUID,
        details: dict[str, Any],
    ) -> None:
        """Open a fresh short Tx, emit one audit event, and commit."""
        with self._sessions() as session, session.begin():
            self._audit_factory(session).record_event(
                RecordAuditEventCommand(
                    event_type=event_type,
                    actor_id=actor.actor_id,
                    target_type=target_type,
                    target_id=target_id,
                    details=details,
                )
            )

    def _emit_audit_for_validation(
        self,
        outcome: object,
        actor: ActorContext,
    ) -> None:
        """Emit the domain validation audit event based on the outcome."""
        wf = getattr(outcome, "workflow", None)
        if not isinstance(wf, WorkflowSnapshot):
            return
        validation_result = getattr(outcome, "validation_result", None)

        if wf.state is WorkflowState.FAILED:
            event_type = AuditEventType.DOMAIN_VALIDATION_EXECUTION_FAILED
        elif wf.state is WorkflowState.VALIDATION_FAILED:
            event_type = AuditEventType.DOMAIN_VALIDATION_REJECTED
        else:
            event_type = AuditEventType.DOMAIN_VALIDATION_COMPLETED

        details: dict[str, Any] = {"workflow_state": wf.state.value}
        if validation_result is not None:
            details["validation_result_id"] = str(validation_result.id)
            details["valid"] = validation_result.valid
        if wf.failure_reason is not None:
            details["failure_reason"] = _to_error_dict(wf.failure_reason)

        self._emit_audit(
            event_type=event_type,
            actor=actor,
            target_type="workflow",
            target_id=wf.id,
            details=details,
        )

    def _emit_audit_for_preprocessing(
        self,
        outcome: object,
        actor: ActorContext,
    ) -> None:
        """Emit the preprocessing audit event (only when preprocessing was required)."""
        wf = getattr(outcome, "workflow", None)
        if not isinstance(wf, WorkflowSnapshot):
            return
        operation = getattr(outcome, "operation", None)

        if wf.state is WorkflowState.FAILED:
            event_type = AuditEventType.PREPROCESSING_FAILED
        else:
            event_type = AuditEventType.PREPROCESSING_COMPLETED

        details: dict[str, Any] = {"workflow_state": wf.state.value}
        if operation is not None:
            details["preprocessing_operation_id"] = str(operation.id)
        artifact = getattr(outcome, "artifact", None)
        if artifact is not None:
            details["prepared_data_artifact_id"] = str(artifact.id)
        if wf.failure_reason is not None:
            details["failure_reason"] = _to_error_dict(wf.failure_reason)

        self._emit_audit(
            event_type=event_type,
            actor=actor,
            target_type="workflow",
            target_id=wf.id,
            details=details,
        )

    def _emit_audit_for_training(
        self,
        outcome: object,
        actor: ActorContext,
    ) -> None:
        """Emit training and optional model registration audit events."""
        wf = getattr(outcome, "workflow", None)
        if not isinstance(wf, WorkflowSnapshot):
            return
        training_run = getattr(outcome, "training_run", None)
        model_version = getattr(outcome, "model_version", None)

        if wf.state is WorkflowState.FAILED:
            reason = wf.failure_reason
            if reason is not None and reason.stage == "MODEL_REGISTRATION":
                # Training succeeded, model registration failed → two events.
                tc_details: dict[str, Any] = {}
                if training_run is not None:
                    tc_details["training_run_id"] = str(training_run.id)
                self._emit_audit(
                    event_type=AuditEventType.TRAINING_COMPLETED,
                    actor=actor,
                    target_type="workflow",
                    target_id=wf.id,
                    details=tc_details,
                )
                reg_details: dict[str, Any] = {"workflow_state": wf.state.value}
                reg_details["failure_reason"] = _to_error_dict(reason)
                self._emit_audit(
                    event_type=AuditEventType.MODEL_REGISTRATION_FAILED,
                    actor=actor,
                    target_type="workflow",
                    target_id=wf.id,
                    details=reg_details,
                )
            else:
                # Training itself failed.
                fail_details: dict[str, Any] = {"workflow_state": wf.state.value}
                if training_run is not None:
                    fail_details["training_run_id"] = str(training_run.id)
                if wf.failure_reason is not None:
                    fail_details["failure_reason"] = _to_error_dict(wf.failure_reason)
                self._emit_audit(
                    event_type=AuditEventType.TRAINING_FAILED,
                    actor=actor,
                    target_type="workflow",
                    target_id=wf.id,
                    details=fail_details,
                )
        else:
            # Training completed successfully + model version registered.
            ok_tc_details: dict[str, Any] = {}
            if training_run is not None:
                ok_tc_details["training_run_id"] = str(training_run.id)
            self._emit_audit(
                event_type=AuditEventType.TRAINING_COMPLETED,
                actor=actor,
                target_type="workflow",
                target_id=wf.id,
                details=ok_tc_details,
            )
            if model_version is not None:
                mv_details: dict[str, Any] = {
                    "model_version_id": str(model_version.id),
                    "training_run_id": str(training_run.id) if training_run is not None else "",
                }
                self._emit_audit(
                    event_type=AuditEventType.MODEL_VERSION_REGISTERED,
                    actor=actor,
                    target_type="model_version",
                    target_id=model_version.id,
                    details=mv_details,
                )

    def _emit_audit_for_evaluation_and_gate(
        self,
        outcome: object,
        actor: ActorContext,
    ) -> None:
        """Emit evaluation and quality gate audit events based on combined outcome."""
        wf = getattr(outcome, "workflow", None)
        if not isinstance(wf, WorkflowSnapshot):
            return

        evaluation_run = getattr(outcome, "evaluation_run", None)
        evaluation_result = getattr(outcome, "evaluation_result", None)

        if hasattr(outcome, "quality_gate_result"):
            # Evaluation succeeded; this is a gate outcome.
            gate_result = getattr(outcome, "quality_gate_result", None)

            # Always emit EVALUATION_COMPLETED first (evaluation succeeded to get here).
            eval_details: dict[str, Any] = {}
            if evaluation_run is not None:
                eval_details["evaluation_run_id"] = str(evaluation_run.id)
            if evaluation_result is not None:
                eval_details["evaluation_result_id"] = str(evaluation_result.id)
            self._emit_audit(
                event_type=AuditEventType.EVALUATION_COMPLETED,
                actor=actor,
                target_type="workflow",
                target_id=wf.id,
                details=eval_details,
            )

            if gate_result is not None:
                gate_details: dict[str, Any] = {"workflow_state": wf.state.value}
                gate_details["quality_gate_result_id"] = str(gate_result.id)
                gate_details["decision"] = str(getattr(gate_result, "decision", ""))
                self._emit_audit(
                    event_type=AuditEventType.QUALITY_GATE_EVALUATED,
                    actor=actor,
                    target_type="workflow",
                    target_id=wf.id,
                    details=gate_details,
                )
            else:
                # Gate execution failed — no QualityGateResult.
                fail_details: dict[str, Any] = {"workflow_state": wf.state.value}
                if wf.failure_reason is not None:
                    fail_details["failure_reason"] = _to_error_dict(wf.failure_reason)
                self._emit_audit(
                    event_type=AuditEventType.QUALITY_GATE_EXECUTION_FAILED,
                    actor=actor,
                    target_type="workflow",
                    target_id=wf.id,
                    details=fail_details,
                )
        else:
            # Evaluation failed or succeeded without gate.
            if wf.state is WorkflowState.FAILED:
                fail_ev_details: dict[str, Any] = {"workflow_state": wf.state.value}
                if evaluation_run is not None:
                    fail_ev_details["evaluation_run_id"] = str(evaluation_run.id)
                if wf.failure_reason is not None:
                    fail_ev_details["failure_reason"] = _to_error_dict(wf.failure_reason)
                self._emit_audit(
                    event_type=AuditEventType.EVALUATION_FAILED,
                    actor=actor,
                    target_type="workflow",
                    target_id=wf.id,
                    details=fail_ev_details,
                )
            else:
                ok_details: dict[str, Any] = {}
                if evaluation_run is not None:
                    ok_details["evaluation_run_id"] = str(evaluation_run.id)
                if evaluation_result is not None:
                    ok_details["evaluation_result_id"] = str(evaluation_result.id)
                self._emit_audit(
                    event_type=AuditEventType.EVALUATION_COMPLETED,
                    actor=actor,
                    target_type="workflow",
                    target_id=wf.id,
                    details=ok_details,
                )


__all__ = [
    "WorkflowOrchestrationOutcome",
    "WorkflowOrchestrator",
]
