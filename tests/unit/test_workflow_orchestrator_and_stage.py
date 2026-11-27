"""Unit tests for WorkflowOrchestrator, stage projection, and service wiring.

Verifies:
- All 9 display stages derived purely from snapshots (read-only, side-effect-free).
- WorkflowQueryService.derive_current_stage integration.
- WorkflowCommandService.orchestrate / orchestrate_workflow wiring.
- Sequential orchestrator lifecycle execution across short transaction boundaries.
- Early exit fail-fast at every step (Start, Validation, Preprocessing, Training,
  Evaluation/Gate, Review Task Creation).
- Audit event emissions for each stage outcome.
- Never auto-approves human review decisions.
"""

from __future__ import annotations

import uuid
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.audit_provenance.schemas import RecordAuditEventCommand
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.evaluation.contracts import (
    EvaluationRunStatus,
    QualityGateDecision,
)
from ai_lifecycle.human_review.contracts import (
    ReviewTaskErrorInfo,
    ReviewTaskFailureCode,
    ReviewTaskStatus,
)
from ai_lifecycle.human_review.schemas import ReviewTaskSnapshot
from ai_lifecycle.model_lifecycle.contracts import (
    ModelRegistrationErrorInfo,
    ModelRegistrationFailureCode,
    TrainingErrorInfo,
    TrainingFailureCode,
    TrainingRunStatus,
)
from ai_lifecycle.workflow import (
    DomainValidationCoordinator,
    HumanReviewCoordinator,
    ModelEvaluationCoordinator,
    ModelTrainingCoordinator,
    PreExecutionFailureCode,
    SourcePreprocessingCoordinator,
    ValidationExecutionOutcome,
    ValidationFailureCode,
    ValidationResultSnapshot,
    WorkflowCommandService,
    WorkflowDisplayStage,
    WorkflowFailureReason,
    WorkflowNotFoundError,
    WorkflowOrchestrationOutcome,
    WorkflowOrchestrator,
    WorkflowQueryService,
    WorkflowSnapshot,
    WorkflowStageView,
    WorkflowState,
    derive_stage_from_workflow_snapshots,
)
from ai_lifecycle.workflow.evaluation_contracts import (
    QualityGateExecutionOutcome,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.preprocessing_contracts import PreprocessingExecutionOutcome
from ai_lifecycle.workflow.review_contracts import ReviewTaskCreationOutcome

# ---------------------------------------------------------------------------
# Test Fixtures & In-Memory Storage
# ---------------------------------------------------------------------------


def _dummy_actor(role: Role = Role.ML_ENGINEER) -> ActorContext:
    return ActorContext(actor_id=uuid.uuid4(), roles=frozenset({role}))


def _dummy_lifecycle_config(preprocessing_enabled: bool = False) -> dict[str, Any]:
    cfg: dict[str, Any] = {
        "validation_config": {"tolerance": 0.01},
        "training_config": {"epochs": 10},
        "evaluation_config": {"batch_size": 32},
    }
    if preprocessing_enabled:
        cfg["preprocessing_config"] = {"resize": [16, 16]}
    return cfg


def _dummy_workflow_snapshot(
    *,
    workflow_id: uuid.UUID | None = None,
    state: WorkflowState = WorkflowState.CREATED,
    preprocessing_enabled: bool = False,
    failure_reason: WorkflowFailureReason | None = None,
    initiated_by: uuid.UUID | None = None,
) -> WorkflowSnapshot:
    wid = workflow_id or uuid.uuid4()
    actor_id = initiated_by or uuid.uuid4()
    return WorkflowSnapshot.model_validate(
        {
            "id": wid,
            "source_dataset_version_id": uuid.uuid4(),
            "evaluation_dataset_version_id": uuid.uuid4(),
            "plugin_registration_id": uuid.uuid4(),
            "quality_gate_policy_id": uuid.uuid4(),
            "lifecycle_config": _dummy_lifecycle_config(preprocessing_enabled),
            "initiated_by": actor_id,
            "state": state,
            "created_at": datetime.now(UTC),
            "started_at": datetime.now(UTC) if state != WorkflowState.CREATED else None,
            "completed_at": (
                datetime.now(UTC)
                if state
                in (
                    WorkflowState.FAILED,
                    WorkflowState.VALIDATION_FAILED,
                    WorkflowState.GATE_FAILED,
                    WorkflowState.APPROVED,
                    WorkflowState.REJECTED,
                )
                else None
            ),
            "failure_reason": (
                failure_reason.model_dump(mode="json") if failure_reason is not None else None
            ),
            "metadata": {},
        }
    )


def _dummy_validation_result(
    workflow_id: uuid.UUID, valid: bool = True
) -> ValidationResultSnapshot:
    return ValidationResultSnapshot(
        id=uuid.uuid4(),
        workflow_id=workflow_id,
        valid=valid,
        summary="Validation summary",
        created_at=datetime.now(UTC),
    )


class _InMemoryAuditStore:
    def __init__(self) -> None:
        self.recorded_commands: list[RecordAuditEventCommand] = []

    def record_event(self, command: RecordAuditEventCommand) -> AuditEvent:
        self.recorded_commands.append(command)
        return AuditEvent(
            id=uuid.uuid4(),
            event_type=command.event_type.value,
            actor_id=command.actor_id,
            occurred_at=datetime.now(UTC),
            target_type=command.target_type,
            target_id=command.target_id,
            details=json_object_value(command.details),
            metadata_=json_object_value(command.metadata),
        )


class _FakeSession:
    def __init__(self, audit_store: _InMemoryAuditStore) -> None:
        self._audit_store = audit_store
        self.tx_count = 0
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.validation_results: dict[uuid.UUID, ValidationResult] = {}

    def __enter__(self) -> _FakeSession:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None

    @contextmanager
    def begin(self) -> Any:
        self.tx_count += 1
        yield self

    def flush(self) -> None:
        pass


# ===========================================================================
# 1. Pure Stage Projection Tests (All 9 Display Stages)
# ===========================================================================


class TestStageProjection:
    def test_all_nine_display_stages_represented(self) -> None:
        expected = {
            "PRE_EXECUTION",
            "VALIDATING",
            "PREPROCESSING",
            "TRAINING",
            "MODEL_REGISTRATION",
            "EVALUATING",
            "QUALITY_GATE",
            "WAITING_FOR_REVIEW",
            "TERMINAL",
        }
        assert {stage.value for stage in WorkflowDisplayStage} == expected

    def test_stage_projection_pre_execution(self) -> None:
        wid = uuid.uuid4()
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.CREATED,
        )
        assert stage == WorkflowDisplayStage.PRE_EXECUTION

    def test_stage_projection_validating(self) -> None:
        wid = uuid.uuid4()
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.IN_PROGRESS,
            validation_result=None,
        )
        assert stage == WorkflowDisplayStage.VALIDATING

    def test_stage_projection_preprocessing_active(self) -> None:
        wid = uuid.uuid4()
        mock_val = MagicMock()
        mock_prep_op = MagicMock()
        mock_prep_op.status = "RUNNING"
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.IN_PROGRESS,
            validation_result=mock_val,
            preprocessing_operation=mock_prep_op,
            prepared_data_artifact=None,
        )
        assert stage == WorkflowDisplayStage.PREPROCESSING

    def test_stage_projection_preprocessing_from_config(self) -> None:
        wid = uuid.uuid4()
        mock_val = MagicMock()
        mock_config = MagicMock()
        mock_config.preprocessing_enabled = True
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.IN_PROGRESS,
            lifecycle_config=mock_config,
            validation_result=mock_val,
            preprocessing_operation=None,
            training_run=None,
        )
        assert stage == WorkflowDisplayStage.PREPROCESSING

    def test_stage_projection_training_when_preprocessing_disabled(self) -> None:
        wid = uuid.uuid4()
        mock_val = MagicMock()
        mock_config = MagicMock()
        mock_config.preprocessing_enabled = False
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.IN_PROGRESS,
            lifecycle_config=mock_config,
            validation_result=mock_val,
            preprocessing_operation=None,
            training_run=None,
        )
        assert stage == WorkflowDisplayStage.TRAINING

    def test_stage_projection_training_in_progress(self) -> None:
        wid = uuid.uuid4()
        mock_val = MagicMock()
        mock_train_run = MagicMock()
        mock_train_run.status = "RUNNING"
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.IN_PROGRESS,
            validation_result=mock_val,
            training_run=mock_train_run,
            model_version=None,
        )
        assert stage == WorkflowDisplayStage.TRAINING

    def test_stage_projection_model_registration(self) -> None:
        wid = uuid.uuid4()
        mock_val = MagicMock()
        mock_train_run = MagicMock()
        mock_train_run.status = TrainingRunStatus.SUCCEEDED
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.IN_PROGRESS,
            validation_result=mock_val,
            training_run=mock_train_run,
            model_version=None,
        )
        assert stage == WorkflowDisplayStage.MODEL_REGISTRATION

    def test_stage_projection_evaluating_run_pending(self) -> None:
        wid = uuid.uuid4()
        mock_val = MagicMock()
        mock_train_run = MagicMock(status=TrainingRunStatus.SUCCEEDED)
        mock_model_version = MagicMock()
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.IN_PROGRESS,
            validation_result=mock_val,
            training_run=mock_train_run,
            model_version=mock_model_version,
            evaluation_run=None,
        )
        assert stage == WorkflowDisplayStage.EVALUATING

    def test_stage_projection_evaluating_run_active(self) -> None:
        wid = uuid.uuid4()
        mock_val = MagicMock()
        mock_train_run = MagicMock(status=TrainingRunStatus.SUCCEEDED)
        mock_model_version = MagicMock()
        mock_eval_run = MagicMock(status=EvaluationRunStatus.RUNNING)
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.IN_PROGRESS,
            validation_result=mock_val,
            training_run=mock_train_run,
            model_version=mock_model_version,
            evaluation_run=mock_eval_run,
            evaluation_result=None,
        )
        assert stage == WorkflowDisplayStage.EVALUATING

    def test_stage_projection_quality_gate(self) -> None:
        wid = uuid.uuid4()
        mock_val = MagicMock()
        mock_train_run = MagicMock(status=TrainingRunStatus.SUCCEEDED)
        mock_model_version = MagicMock()
        mock_eval_run = MagicMock(status=EvaluationRunStatus.SUCCEEDED)
        mock_eval_result = MagicMock()
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.IN_PROGRESS,
            validation_result=mock_val,
            training_run=mock_train_run,
            model_version=mock_model_version,
            evaluation_run=mock_eval_run,
            evaluation_result=mock_eval_result,
            quality_gate_result=None,
        )
        assert stage == WorkflowDisplayStage.QUALITY_GATE

    def test_stage_projection_waiting_for_review(self) -> None:
        wid = uuid.uuid4()
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=WorkflowState.WAITING_FOR_REVIEW,
        )
        assert stage == WorkflowDisplayStage.WAITING_FOR_REVIEW

    @pytest.mark.parametrize(
        "terminal_state",
        [
            WorkflowState.VALIDATION_FAILED,
            WorkflowState.GATE_FAILED,
            WorkflowState.APPROVED,
            WorkflowState.REJECTED,
            WorkflowState.FAILED,
        ],
    )
    def test_stage_projection_all_terminal_states(self, terminal_state: WorkflowState) -> None:
        wid = uuid.uuid4()
        stage = derive_stage_from_workflow_snapshots(
            workflow_id=wid,
            state=terminal_state,
        )
        assert stage == WorkflowDisplayStage.TERMINAL

    def test_stage_view_dto_immutability(self) -> None:
        wid = uuid.uuid4()
        view = WorkflowStageView(
            workflow_id=wid,
            state=WorkflowState.IN_PROGRESS,
            display_stage=WorkflowDisplayStage.VALIDATING,
        )
        with pytest.raises((TypeError, ValueError)):
            view.display_stage = WorkflowDisplayStage.TRAINING


# ===========================================================================
# 2. WorkflowCommandService & QueryService Wiring Tests
# ===========================================================================


class TestServiceWiring:
    def test_command_service_orchestrate_wiring(self) -> None:
        mock_orchestrator = MagicMock(spec=WorkflowOrchestrator)
        expected_outcome = WorkflowOrchestrationOutcome(
            workflow_id=uuid.uuid4(),
            final_state=WorkflowState.WAITING_FOR_REVIEW,
            stage_reached="WAITING_FOR_REVIEW",
            error_info=None,
        )
        mock_orchestrator.run_until_review_or_terminal.return_value = expected_outcome

        session = MagicMock()
        cmd_service = WorkflowCommandService(session, orchestrator=mock_orchestrator)
        actor = _dummy_actor()
        outcome = cmd_service.orchestrate(expected_outcome.workflow_id, actor)

        assert outcome == expected_outcome
        mock_orchestrator.run_until_review_or_terminal.assert_called_once_with(
            expected_outcome.workflow_id, actor
        )

    def test_command_service_orchestrate_workflow_alias(self) -> None:
        mock_orchestrator = MagicMock(spec=WorkflowOrchestrator)
        expected_outcome = WorkflowOrchestrationOutcome(
            workflow_id=uuid.uuid4(),
            final_state=WorkflowState.WAITING_FOR_REVIEW,
            stage_reached="WAITING_FOR_REVIEW",
            error_info=None,
        )
        mock_orchestrator.run_until_review_or_terminal.return_value = expected_outcome

        session = MagicMock()
        cmd_service = WorkflowCommandService(session)
        actor = _dummy_actor()
        outcome = cmd_service.orchestrate_workflow(
            expected_outcome.workflow_id, actor, orchestrator=mock_orchestrator
        )

        assert outcome == expected_outcome

    def test_command_service_orchestrate_without_orchestrator_raises(self) -> None:
        session = MagicMock()
        cmd_service = WorkflowCommandService(session)
        actor = _dummy_actor()
        with pytest.raises(RuntimeError, match="WorkflowOrchestrator must be provided"):
            cmd_service.orchestrate(uuid.uuid4(), actor)

    def test_query_service_derive_current_stage_not_found(self) -> None:
        session = MagicMock()
        query_service = WorkflowQueryService(session)
        query_service.get_workflow = MagicMock(return_value=None)  # type: ignore[method-assign]
        with pytest.raises(WorkflowNotFoundError):
            query_service.derive_current_stage(uuid.uuid4())

    def test_query_service_derive_current_stage_created(self) -> None:
        session = MagicMock()
        query_service = WorkflowQueryService(session)
        wf_id = uuid.uuid4()
        snapshot = _dummy_workflow_snapshot(workflow_id=wf_id, state=WorkflowState.CREATED)
        query_service.require_workflow = MagicMock(return_value=snapshot)  # type: ignore[method-assign]

        stage_view = query_service.derive_current_stage(wf_id)
        assert stage_view.workflow_id == wf_id
        assert stage_view.state == WorkflowState.CREATED
        assert stage_view.display_stage == WorkflowDisplayStage.PRE_EXECUTION

    def test_query_service_derive_current_stage_in_progress_validating(self) -> None:
        session = MagicMock()
        session.scalar.return_value = None
        session.scalars.return_value.first.return_value = None
        session.execute.return_value.first.return_value = None
        session.execute.return_value.one_or_none.return_value = None
        session.execute.return_value.scalar_one_or_none.return_value = None
        query_service = WorkflowQueryService(session)
        wf_id = uuid.uuid4()
        snapshot = _dummy_workflow_snapshot(workflow_id=wf_id, state=WorkflowState.IN_PROGRESS)
        query_service.require_workflow = MagicMock(return_value=snapshot)  # type: ignore[method-assign]
        query_service.find_validation_result_by_workflow = MagicMock(return_value=None)  # type: ignore[method-assign]

        stage_view = query_service.derive_current_stage(wf_id)
        assert stage_view.workflow_id == wf_id
        assert stage_view.state == WorkflowState.IN_PROGRESS
        assert stage_view.display_stage == WorkflowDisplayStage.VALIDATING

    def test_query_service_derive_current_stage_waiting_for_review(self) -> None:
        session = MagicMock()
        query_service = WorkflowQueryService(session)
        wf_id = uuid.uuid4()
        snapshot = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.WAITING_FOR_REVIEW
        )
        query_service.require_workflow = MagicMock(return_value=snapshot)  # type: ignore[method-assign]

        stage_view = query_service.derive_current_stage(wf_id)
        assert stage_view.workflow_id == wf_id
        assert stage_view.state == WorkflowState.WAITING_FOR_REVIEW
        assert stage_view.display_stage == WorkflowDisplayStage.WAITING_FOR_REVIEW

    def test_query_service_derive_current_stage_terminal(self) -> None:
        session = MagicMock()
        query_service = WorkflowQueryService(session)
        wf_id = uuid.uuid4()
        snapshot = _dummy_workflow_snapshot(workflow_id=wf_id, state=WorkflowState.FAILED)
        query_service.require_workflow = MagicMock(return_value=snapshot)  # type: ignore[method-assign]

        stage_view = query_service.derive_current_stage(wf_id)
        assert stage_view.workflow_id == wf_id
        assert stage_view.state == WorkflowState.FAILED
        assert stage_view.display_stage == WorkflowDisplayStage.TERMINAL


# ===========================================================================
# 3. WorkflowOrchestrator Lifecycle & Early Exit Tests
# ===========================================================================


class TestWorkflowOrchestrator:
    def _create_orchestrator(
        self,
        audit_store: _InMemoryAuditStore,
        *,
        validation_coord: Any = None,
        preprocessing_coord: Any = None,
        training_coord: Any = None,
        evaluation_coord: Any = None,
        review_coord: Any = None,
    ) -> tuple[WorkflowOrchestrator, _FakeSession]:
        session = _FakeSession(audit_store)

        def session_factory() -> Session:
            return cast(Session, session)

        def audit_factory(sess: Any) -> Any:
            mock = MagicMock(spec=AuditCommandService)
            mock.record_event.side_effect = audit_store.record_event
            return mock

        orch = WorkflowOrchestrator(
            session_factory=session_factory,
            validation_coordinator=validation_coord or MagicMock(spec=DomainValidationCoordinator),
            preprocessing_coordinator=preprocessing_coord
            or MagicMock(spec=SourcePreprocessingCoordinator),
            training_coordinator=training_coord or MagicMock(spec=ModelTrainingCoordinator),
            evaluation_coordinator=evaluation_coord or MagicMock(spec=ModelEvaluationCoordinator),
            human_review_coordinator=review_coord or MagicMock(spec=HumanReviewCoordinator),
            audit_service=audit_factory,
        )
        return orch, session

    def test_orchestrator_step1_start_failure_stops_immediately(self) -> None:
        audit_store = _InMemoryAuditStore()
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        orch, _ = self._create_orchestrator(audit_store, validation_coord=val_mock)

        actor = _dummy_actor()
        wf_id = uuid.uuid4()

        # Mock _step_start directly to simulate start_workflow failing
        reason = WorkflowFailureReason(
            code=PreExecutionFailureCode.SOURCE_DATASET_UNAVAILABLE,
            message="Source unavailable",
        )
        failed_snapshot = _dummy_workflow_snapshot(
            workflow_id=wf_id,
            state=WorkflowState.FAILED,
            failure_reason=reason,
        )
        orch._step_start = MagicMock(return_value=failed_snapshot)  # type: ignore[method-assign]

        outcome = orch.run_until_review_or_terminal(wf_id, actor)

        assert outcome.final_state == WorkflowState.FAILED
        assert outcome.stage_reached == "START"
        assert outcome.error_info is not None
        assert (
            outcome.error_info["code"] == PreExecutionFailureCode.SOURCE_DATASET_UNAVAILABLE.value
        )

        # Crucial check: downstream coordinators were NOT called!
        val_mock.execute_validation.assert_not_called()

    def test_orchestrator_step2_validation_rejected_stops_immediately(self) -> None:
        audit_store = _InMemoryAuditStore()
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        prep_mock = MagicMock(spec=SourcePreprocessingCoordinator)
        orch, _ = self._create_orchestrator(
            audit_store, validation_coord=val_mock, preprocessing_coord=prep_mock
        )

        actor = _dummy_actor()
        wf_id = uuid.uuid4()

        # Step 1 succeeds
        orch._step_start = MagicMock(  # type: ignore[method-assign]
            return_value=_dummy_workflow_snapshot(
                workflow_id=wf_id, state=WorkflowState.IN_PROGRESS
            )
        )

        # Validation returns VALIDATION_FAILED
        val_snapshot = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.VALIDATION_FAILED
        )
        mock_val_result = _dummy_validation_result(workflow_id=wf_id, valid=False)
        val_mock.execute_validation.return_value = ValidationExecutionOutcome(
            workflow=val_snapshot,
            validation_result=mock_val_result,
        )

        outcome = orch.run_until_review_or_terminal(wf_id, actor)

        assert outcome.final_state == WorkflowState.VALIDATION_FAILED
        assert outcome.stage_reached == "VALIDATION"
        prep_mock.execute_preprocessing_if_required.assert_not_called()
        # W2D-D3: Orchestrator emits zero detached post-commit audit events.
        assert audit_store.recorded_commands == []

    def test_orchestrator_step2_validation_failed_stops_immediately(self) -> None:
        audit_store = _InMemoryAuditStore()
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        prep_mock = MagicMock(spec=SourcePreprocessingCoordinator)
        orch, _ = self._create_orchestrator(
            audit_store, validation_coord=val_mock, preprocessing_coord=prep_mock
        )

        actor = _dummy_actor()
        wf_id = uuid.uuid4()
        orch._step_start = MagicMock(  # type: ignore[method-assign]
            return_value=_dummy_workflow_snapshot(
                workflow_id=wf_id, state=WorkflowState.IN_PROGRESS
            )
        )

        val_reason = WorkflowFailureReason(
            code=ValidationFailureCode.EXECUTION_FAILED,
            stage="VALIDATION",
            message="Plugin crashed",
        )
        val_snapshot = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.FAILED, failure_reason=val_reason
        )
        val_mock.execute_validation.return_value = ValidationExecutionOutcome(
            workflow=val_snapshot,
            validation_result=None,
        )

        outcome = orch.run_until_review_or_terminal(wf_id, actor)

        assert outcome.final_state == WorkflowState.FAILED
        assert outcome.stage_reached == "VALIDATION"
        prep_mock.execute_preprocessing_if_required.assert_not_called()
        assert audit_store.recorded_commands == []

    def test_orchestrator_step3_preprocessing_failure_stops_immediately(self) -> None:
        audit_store = _InMemoryAuditStore()
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        prep_mock = MagicMock(spec=SourcePreprocessingCoordinator)
        train_mock = MagicMock(spec=ModelTrainingCoordinator)
        orch, _ = self._create_orchestrator(
            audit_store,
            validation_coord=val_mock,
            preprocessing_coord=prep_mock,
            training_coord=train_mock,
        )

        actor = _dummy_actor()
        wf_id = uuid.uuid4()
        orch._step_start = MagicMock(  # type: ignore[method-assign]
            return_value=_dummy_workflow_snapshot(
                workflow_id=wf_id, state=WorkflowState.IN_PROGRESS, preprocessing_enabled=True
            )
        )

        # Validation succeeds
        val_mock.execute_validation.return_value = ValidationExecutionOutcome(
            workflow=_dummy_workflow_snapshot(
                workflow_id=wf_id, state=WorkflowState.IN_PROGRESS, preprocessing_enabled=True
            ),
            validation_result=_dummy_validation_result(workflow_id=wf_id, valid=True),
        )

        # Preprocessing fails
        prep_outcome = MagicMock(spec=PreprocessingExecutionOutcome)
        prep_outcome.preprocessing_required = True
        prep_outcome.operation = MagicMock(id=uuid.uuid4())
        prep_outcome.artifact = None
        prep_outcome.workflow = _dummy_workflow_snapshot(
            workflow_id=wf_id,
            state=WorkflowState.FAILED,
            preprocessing_enabled=True,
        )
        prep_mock.execute_preprocessing_if_required.return_value = prep_outcome

        outcome = orch.run_until_review_or_terminal(wf_id, actor)

        assert outcome.final_state == WorkflowState.FAILED
        assert outcome.stage_reached == "PREPROCESSING"
        train_mock.execute_training.assert_not_called()
        assert audit_store.recorded_commands == []

    def test_orchestrator_step4_training_failure_stops_immediately(self) -> None:
        audit_store = _InMemoryAuditStore()
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        prep_mock = MagicMock(spec=SourcePreprocessingCoordinator)
        train_mock = MagicMock(spec=ModelTrainingCoordinator)
        eval_mock = MagicMock(spec=ModelEvaluationCoordinator)
        orch, _ = self._create_orchestrator(
            audit_store,
            validation_coord=val_mock,
            preprocessing_coord=prep_mock,
            training_coord=train_mock,
            evaluation_coord=eval_mock,
        )

        actor = _dummy_actor()
        wf_id = uuid.uuid4()
        orch._step_start = MagicMock(  # type: ignore[method-assign]
            return_value=_dummy_workflow_snapshot(
                workflow_id=wf_id, state=WorkflowState.IN_PROGRESS
            )
        )

        # Validation succeeds
        val_mock.execute_validation.return_value = ValidationExecutionOutcome(
            workflow=_dummy_workflow_snapshot(workflow_id=wf_id, state=WorkflowState.IN_PROGRESS),
            validation_result=_dummy_validation_result(workflow_id=wf_id, valid=True),
        )

        # Preprocessing disabled
        prep_mock.execute_preprocessing_if_required.return_value = MagicMock(
            preprocessing_required=False,
            workflow=_dummy_workflow_snapshot(workflow_id=wf_id, state=WorkflowState.IN_PROGRESS),
        )

        # Training fails
        train_reason = WorkflowFailureReason(
            code=TrainingFailureCode.EXECUTION_FAILED,
            stage="TRAINING",
            message=TrainingErrorInfo.for_code(TrainingFailureCode.EXECUTION_FAILED).message,
        )
        failed_wf = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.FAILED, failure_reason=train_reason
        )
        train_mock.execute_training.return_value = MagicMock(
            workflow=failed_wf,
            training_run=MagicMock(id=uuid.uuid4()),
            model_version=None,
        )

        outcome = orch.run_until_review_or_terminal(wf_id, actor)

        assert outcome.final_state == WorkflowState.FAILED
        assert outcome.stage_reached == "TRAINING"
        eval_mock.execute_evaluation_and_gate.assert_not_called()
        assert audit_store.recorded_commands == []

    def test_orchestrator_step4_model_registration_failure(self) -> None:
        audit_store = _InMemoryAuditStore()
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        prep_mock = MagicMock(spec=SourcePreprocessingCoordinator)
        train_mock = MagicMock(spec=ModelTrainingCoordinator)
        orch, _ = self._create_orchestrator(
            audit_store,
            validation_coord=val_mock,
            preprocessing_coord=prep_mock,
            training_coord=train_mock,
        )

        actor = _dummy_actor()
        wf_id = uuid.uuid4()
        orch._step_start = MagicMock(  # type: ignore[method-assign]
            return_value=_dummy_workflow_snapshot(
                workflow_id=wf_id, state=WorkflowState.IN_PROGRESS
            )
        )
        val_mock.execute_validation.return_value = ValidationExecutionOutcome(
            workflow=_dummy_workflow_snapshot(workflow_id=wf_id, state=WorkflowState.IN_PROGRESS),
            validation_result=_dummy_validation_result(workflow_id=wf_id, valid=True),
        )
        prep_mock.execute_preprocessing_if_required.return_value = MagicMock(
            preprocessing_required=False,
            workflow=_dummy_workflow_snapshot(workflow_id=wf_id, state=WorkflowState.IN_PROGRESS),
        )

        reg_reason = WorkflowFailureReason(
            code=ModelRegistrationFailureCode.PUBLICATION_FAILED,
            stage="MODEL_REGISTRATION",
            message=ModelRegistrationErrorInfo.for_code(
                ModelRegistrationFailureCode.PUBLICATION_FAILED
            ).message,
        )
        failed_wf = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.FAILED, failure_reason=reg_reason
        )
        train_mock.execute_training.return_value = MagicMock(
            workflow=failed_wf,
            training_run=MagicMock(id=uuid.uuid4()),
            model_version=None,
        )

        outcome = orch.run_until_review_or_terminal(wf_id, actor)

        assert outcome.final_state == WorkflowState.FAILED
        assert outcome.stage_reached == "MODEL_REGISTRATION"
        assert audit_store.recorded_commands == []

    def test_orchestrator_step5_quality_gate_failed_stops_immediately(self) -> None:
        audit_store = _InMemoryAuditStore()
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        prep_mock = MagicMock(spec=SourcePreprocessingCoordinator)
        train_mock = MagicMock(spec=ModelTrainingCoordinator)
        eval_mock = MagicMock(spec=ModelEvaluationCoordinator)
        review_mock = MagicMock(spec=HumanReviewCoordinator)
        orch, _ = self._create_orchestrator(
            audit_store,
            validation_coord=val_mock,
            preprocessing_coord=prep_mock,
            training_coord=train_mock,
            evaluation_coord=eval_mock,
            review_coord=review_mock,
        )

        actor = _dummy_actor()
        wf_id = uuid.uuid4()
        in_progress_wf = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.IN_PROGRESS
        )
        orch._step_start = MagicMock(return_value=in_progress_wf)  # type: ignore[method-assign]
        val_mock.execute_validation.return_value = ValidationExecutionOutcome(
            workflow=in_progress_wf,
            validation_result=_dummy_validation_result(workflow_id=wf_id, valid=True),
        )
        prep_mock.execute_preprocessing_if_required.return_value = MagicMock(
            preprocessing_required=False,
            workflow=in_progress_wf,
        )
        train_mock.execute_training.return_value = MagicMock(
            workflow=in_progress_wf,
            training_run=MagicMock(id=uuid.uuid4()),
            model_version=MagicMock(id=uuid.uuid4()),
        )

        # Quality gate returns GATE_FAILED
        gate_failed_wf = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.GATE_FAILED
        )
        mock_gate_outcome = MagicMock(spec=QualityGateExecutionOutcome)
        mock_gate_outcome.workflow = gate_failed_wf
        mock_gate_outcome.evaluation_run = MagicMock(id=uuid.uuid4())
        mock_gate_outcome.evaluation_result = MagicMock(id=uuid.uuid4())
        mock_gate_outcome.quality_gate_result = MagicMock(
            id=uuid.uuid4(), decision=QualityGateDecision.FAIL
        )
        eval_mock.execute_evaluation_and_gate.return_value = mock_gate_outcome

        outcome = orch.run_until_review_or_terminal(wf_id, actor)

        assert outcome.final_state == WorkflowState.GATE_FAILED
        assert outcome.stage_reached == "QUALITY_GATE"
        review_mock.create_review_task_after_pass.assert_not_called()
        assert audit_store.recorded_commands == []

    def test_orchestrator_step6_happy_path_stops_at_waiting_for_review(self) -> None:
        audit_store = _InMemoryAuditStore()
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        prep_mock = MagicMock(spec=SourcePreprocessingCoordinator)
        train_mock = MagicMock(spec=ModelTrainingCoordinator)
        eval_mock = MagicMock(spec=ModelEvaluationCoordinator)
        review_mock = MagicMock(spec=HumanReviewCoordinator)
        orch, _ = self._create_orchestrator(
            audit_store,
            validation_coord=val_mock,
            preprocessing_coord=prep_mock,
            training_coord=train_mock,
            evaluation_coord=eval_mock,
            review_coord=review_mock,
        )

        actor = _dummy_actor()
        wf_id = uuid.uuid4()
        in_progress_wf = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.IN_PROGRESS
        )
        orch._step_start = MagicMock(return_value=in_progress_wf)  # type: ignore[method-assign]
        val_mock.execute_validation.return_value = ValidationExecutionOutcome(
            workflow=in_progress_wf,
            validation_result=_dummy_validation_result(workflow_id=wf_id, valid=True),
        )
        prep_mock.execute_preprocessing_if_required.return_value = MagicMock(
            preprocessing_required=False,
            workflow=in_progress_wf,
        )
        train_mock.execute_training.return_value = MagicMock(
            workflow=in_progress_wf,
            training_run=MagicMock(id=uuid.uuid4()),
            model_version=MagicMock(id=uuid.uuid4()),
        )

        mock_gate_outcome = MagicMock(spec=QualityGateExecutionOutcome)
        mock_gate_outcome.workflow = in_progress_wf
        mock_gate_outcome.evaluation_run = MagicMock(id=uuid.uuid4())
        mock_gate_outcome.evaluation_result = MagicMock(id=uuid.uuid4())
        mock_gate_outcome.quality_gate_result = MagicMock(
            id=uuid.uuid4(), decision=QualityGateDecision.PASS
        )
        eval_mock.execute_evaluation_and_gate.return_value = mock_gate_outcome

        waiting_wf = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.WAITING_FOR_REVIEW
        )
        task_snapshot = ReviewTaskSnapshot(
            id=uuid.uuid4(),
            quality_gate_result_id=uuid.uuid4(),
            status=ReviewTaskStatus.PENDING,
            created_at=datetime.now(UTC),
        )
        review_mock.create_review_task_after_pass.return_value = ReviewTaskCreationOutcome(
            workflow=waiting_wf,
            review_task=task_snapshot,
        )

        outcome = orch.run_until_review_or_terminal(wf_id, actor)

        # Strict assertion: stops at WAITING_FOR_REVIEW and NEVER auto-approves!
        assert outcome.final_state == WorkflowState.WAITING_FOR_REVIEW
        assert outcome.stage_reached == "WAITING_FOR_REVIEW"
        assert outcome.error_info is None
        assert audit_store.recorded_commands == []

    def test_orchestrator_step6_review_task_creation_failure(self) -> None:
        audit_store = _InMemoryAuditStore()
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        prep_mock = MagicMock(spec=SourcePreprocessingCoordinator)
        train_mock = MagicMock(spec=ModelTrainingCoordinator)
        eval_mock = MagicMock(spec=ModelEvaluationCoordinator)
        review_mock = MagicMock(spec=HumanReviewCoordinator)
        orch, _ = self._create_orchestrator(
            audit_store,
            validation_coord=val_mock,
            preprocessing_coord=prep_mock,
            training_coord=train_mock,
            evaluation_coord=eval_mock,
            review_coord=review_mock,
        )

        actor = _dummy_actor()
        wf_id = uuid.uuid4()
        in_progress_wf = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.IN_PROGRESS
        )
        orch._step_start = MagicMock(return_value=in_progress_wf)  # type: ignore[method-assign]
        val_mock.execute_validation.return_value = ValidationExecutionOutcome(
            workflow=in_progress_wf,
            validation_result=_dummy_validation_result(workflow_id=wf_id, valid=True),
        )
        prep_mock.execute_preprocessing_if_required.return_value = MagicMock(
            preprocessing_required=False,
            workflow=in_progress_wf,
        )
        train_mock.execute_training.return_value = MagicMock(
            workflow=in_progress_wf,
            training_run=MagicMock(id=uuid.uuid4()),
            model_version=MagicMock(id=uuid.uuid4()),
        )
        mock_gate_outcome = MagicMock(spec=QualityGateExecutionOutcome)
        mock_gate_outcome.workflow = in_progress_wf
        mock_gate_outcome.evaluation_run = MagicMock(id=uuid.uuid4())
        mock_gate_outcome.evaluation_result = MagicMock(id=uuid.uuid4())
        mock_gate_outcome.quality_gate_result = MagicMock(
            id=uuid.uuid4(), decision=QualityGateDecision.PASS
        )
        eval_mock.execute_evaluation_and_gate.return_value = mock_gate_outcome

        failed_reason = WorkflowFailureReason(
            code=ReviewTaskFailureCode.CREATION_FAILED,
            stage="REVIEW_TASK_CREATION",
            message=ReviewTaskErrorInfo.for_code(ReviewTaskFailureCode.CREATION_FAILED).message,
        )
        failed_wf = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.FAILED, failure_reason=failed_reason
        )
        review_mock.create_review_task_after_pass.return_value = ReviewTaskCreationOutcome(
            workflow=failed_wf,
            review_task=None,
        )

        outcome = orch.run_until_review_or_terminal(wf_id, actor)

        assert outcome.final_state == WorkflowState.FAILED
        assert outcome.stage_reached == "REVIEW_TASK_CREATION_FAILED"
        assert outcome.error_info is not None
        assert outcome.error_info["code"] == ReviewTaskFailureCode.CREATION_FAILED.value

    def test_orchestrator_accepts_in_progress_workflow_skips_start_and_enforces_auth(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from ai_lifecycle.common.authorization import AuthorizationError
        from ai_lifecycle.workflow import service as wf_service_module
        from ai_lifecycle.workflow.errors import WorkflowOwnershipError
        from ai_lifecycle.workflow.state import InvalidWorkflowTransitionError

        audit_store = _InMemoryAuditStore()
        actor = _dummy_actor()
        wf_id = uuid.uuid4()
        in_progress_snap = _dummy_workflow_snapshot(
            workflow_id=wf_id,
            state=WorkflowState.IN_PROGRESS,
            initiated_by=actor.actor_id,
        )
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        val_mock.execute_validation.return_value = ValidationExecutionOutcome(
            workflow=_dummy_workflow_snapshot(
                workflow_id=wf_id,
                state=WorkflowState.VALIDATION_FAILED,
                initiated_by=actor.actor_id,
            ),
            validation_result=_dummy_validation_result(workflow_id=wf_id, valid=False),
        )
        start_mock = MagicMock()
        monkeypatch.setattr(
            wf_service_module,
            "WorkflowQueryService",
            lambda _s: MagicMock(get_workflow=MagicMock(return_value=in_progress_snap)),
        )
        monkeypatch.setattr(
            wf_service_module, "WorkflowStartCoordinator", lambda *a, **kw: start_mock
        )
        orch, _ = self._create_orchestrator(audit_store, validation_coord=val_mock)

        # Wrong role fails before touching workflow.
        with pytest.raises(AuthorizationError):
            orch.run_until_review_or_terminal(wf_id, _dummy_actor(Role.REVIEWER))

        # Wrong owner fails before invoking validation.
        with pytest.raises(WorkflowOwnershipError):
            orch.run_until_review_or_terminal(wf_id, _dummy_actor(Role.ML_ENGINEER))
        val_mock.execute_validation.assert_not_called()

        # Matching owner skips start_workflow and runs Step 2 validation.
        outcome = orch.run_until_review_or_terminal(wf_id, actor)
        start_mock.start_workflow.assert_not_called()
        val_mock.execute_validation.assert_called_once_with(wf_id, actor)
        assert outcome.final_state is WorkflowState.VALIDATION_FAILED
        assert outcome.stage_reached == "VALIDATION"

        # WAITING_FOR_REVIEW / terminal states rejected cleanly.
        for bad_state in (WorkflowState.WAITING_FOR_REVIEW, WorkflowState.APPROVED):
            bad_snap = _dummy_workflow_snapshot(
                workflow_id=wf_id, state=bad_state, initiated_by=actor.actor_id
            )
            monkeypatch.setattr(
                wf_service_module,
                "WorkflowQueryService",
                lambda _s, snap=bad_snap: MagicMock(get_workflow=MagicMock(return_value=snap)),
            )
            with pytest.raises(InvalidWorkflowTransitionError):
                orch.run_until_review_or_terminal(wf_id, actor)

    def test_orchestrator_forwards_di_and_reports_quality_gate_technical_failure(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from ai_lifecycle.evaluation.contracts import (
            QualityGateErrorInfo,
            QualityGateFailureCode,
        )
        from ai_lifecycle.workflow import service as wf_service_module

        verifier = MagicMock()
        resolver_factory = MagicMock()
        actor = _dummy_actor()
        wf_id = uuid.uuid4()
        created_snap = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.CREATED, initiated_by=actor.actor_id
        )
        failed_start_snap = _dummy_workflow_snapshot(
            workflow_id=wf_id,
            state=WorkflowState.FAILED,
            initiated_by=actor.actor_id,
            failure_reason=WorkflowFailureReason(
                code=PreExecutionFailureCode.PLUGIN_UNAVAILABLE, message="Pinned plugin unavailable"
            ),
        )
        captured_start_kwargs: dict[str, Any] = {}

        class _SpyStartCoordinator:
            def __init__(self, session_factory: Any, **kwargs: Any) -> None:
                captured_start_kwargs.update(kwargs)

            def start_workflow(
                self, target_id: uuid.UUID, caller: ActorContext
            ) -> WorkflowSnapshot:
                assert target_id == wf_id and caller == actor
                return failed_start_snap

        monkeypatch.setattr(
            wf_service_module,
            "WorkflowQueryService",
            lambda _s: MagicMock(get_workflow=MagicMock(return_value=created_snap)),
        )
        monkeypatch.setattr(wf_service_module, "WorkflowStartCoordinator", _SpyStartCoordinator)

        orch = WorkflowOrchestrator(
            session_factory=lambda: cast(Session, _FakeSession(_InMemoryAuditStore())),
            validation_coordinator=MagicMock(spec=DomainValidationCoordinator),
            preprocessing_coordinator=MagicMock(spec=SourcePreprocessingCoordinator),
            training_coordinator=MagicMock(spec=ModelTrainingCoordinator),
            evaluation_coordinator=MagicMock(spec=ModelEvaluationCoordinator),
            human_review_coordinator=MagicMock(spec=HumanReviewCoordinator),
            capability_verifier=verifier,
            resolver_factory=resolver_factory,
        )
        start_outcome = orch.run_until_review_or_terminal(wf_id, actor)
        assert start_outcome.final_state is WorkflowState.FAILED
        assert start_outcome.stage_reached == "START"
        assert captured_start_kwargs["capability_verifier"] is verifier
        assert captured_start_kwargs["resolver_factory"] is resolver_factory

        # Technical failure at QUALITY_GATE reports stage_reached == "QUALITY_GATE".
        audit_store = _InMemoryAuditStore()
        val_mock = MagicMock(spec=DomainValidationCoordinator)
        prep_mock = MagicMock(spec=SourcePreprocessingCoordinator)
        train_mock = MagicMock(spec=ModelTrainingCoordinator)
        eval_mock = MagicMock(spec=ModelEvaluationCoordinator)
        orch2, _ = self._create_orchestrator(
            audit_store,
            validation_coord=val_mock,
            preprocessing_coord=prep_mock,
            training_coord=train_mock,
            evaluation_coord=eval_mock,
        )
        in_progress_wf = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.IN_PROGRESS
        )
        orch2._step_start = MagicMock(return_value=in_progress_wf)  # type: ignore[method-assign]
        val_mock.execute_validation.return_value = ValidationExecutionOutcome(
            workflow=in_progress_wf,
            validation_result=_dummy_validation_result(workflow_id=wf_id, valid=True),
        )
        prep_mock.execute_preprocessing_if_required.return_value = MagicMock(
            preprocessing_required=False, workflow=in_progress_wf
        )
        train_mock.execute_training.return_value = MagicMock(
            workflow=in_progress_wf,
            training_run=MagicMock(id=uuid.uuid4()),
            model_version=MagicMock(id=uuid.uuid4()),
        )
        gate_reason = WorkflowFailureReason(
            code=QualityGateFailureCode.POLICY_UNAVAILABLE,
            stage="QUALITY_GATE",
            message=QualityGateErrorInfo.for_code(
                QualityGateFailureCode.POLICY_UNAVAILABLE
            ).message,
        )
        failed_wf = _dummy_workflow_snapshot(
            workflow_id=wf_id, state=WorkflowState.FAILED, failure_reason=gate_reason
        )
        eval_mock.execute_evaluation_and_gate.return_value = MagicMock(workflow=failed_wf)
        outcome = orch2.run_until_review_or_terminal(wf_id, actor)
        assert outcome.final_state is WorkflowState.FAILED
        assert outcome.stage_reached == "QUALITY_GATE"


def test_core15_derive_current_stage_skips_unused_gate_query_and_propagates_db_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sqlalchemy.exc import SQLAlchemyError

    from ai_lifecycle.workflow import service as wf_service_module

    # Optional workflow_id on pure stage projection helper.
    assert (
        derive_stage_from_workflow_snapshots(state=WorkflowState.CREATED)
        is WorkflowDisplayStage.PRE_EXECUTION
    )

    session = MagicMock()
    wf_id = uuid.uuid4()
    snapshot = _dummy_workflow_snapshot(workflow_id=wf_id, state=WorkflowState.IN_PROGRESS)
    query_service = WorkflowQueryService(session)
    query_service.require_workflow = MagicMock(return_value=snapshot)  # type: ignore[method-assign]
    query_service.find_validation_result_by_workflow = MagicMock(  # type: ignore[method-assign]
        return_value=_dummy_validation_result(wf_id, valid=True)
    )

    eval_query_mock = MagicMock()
    eval_query_mock.find_evaluation_run_by_workflow.return_value = MagicMock(
        id=uuid.uuid4(), status=EvaluationRunStatus.SUCCEEDED
    )
    eval_query_mock.find_evaluation_result_by_run.return_value = MagicMock(id=uuid.uuid4())
    eval_query_mock.find_quality_gate_result_by_evaluation_result.side_effect = AssertionError(
        "unused quality_gate_result query must not be executed"
    )
    monkeypatch.setattr(wf_service_module, "EvaluationQueryService", lambda _s: eval_query_mock)

    ds_mock = MagicMock()
    ds_mock.find_preprocessing_operation_by_workflow.return_value = None
    monkeypatch.setattr(wf_service_module, "DatasetQueryService", lambda _s: ds_mock)

    model_mock = MagicMock()
    model_mock.find_training_run_by_workflow.return_value = MagicMock(
        id=uuid.uuid4(), status=TrainingRunStatus.SUCCEEDED
    )
    model_mock.find_model_version_by_training_run.return_value = MagicMock(id=uuid.uuid4())
    monkeypatch.setattr(wf_service_module, "ModelLifecycleQueryService", lambda _s: model_mock)

    stage_view = query_service.derive_current_stage(wf_id)
    assert stage_view.display_stage is WorkflowDisplayStage.QUALITY_GATE

    # SQLAlchemyError from downstream query propagates instead of being swallowed.
    ds_mock.find_preprocessing_operation_by_workflow.side_effect = SQLAlchemyError("db down")
    with pytest.raises(SQLAlchemyError, match="db down"):
        query_service.derive_current_stage(wf_id)


def test_w2e_orchestrator_real_step_start_not_found_and_bounded_query_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """W2-E2 QA-08 additive tests: real _step_start not-found and bounded list_* guards."""
    from ai_lifecycle.dataset.service import DatasetQueryService
    from ai_lifecycle.evaluation.service import QualityGatePolicyQueryService
    from ai_lifecycle.plugin_management.service import PluginRegistryQueryService
    from ai_lifecycle.workflow import service as wf_service_module

    session = _FakeSession(_InMemoryAuditStore())
    monkeypatch.setattr(
        wf_service_module,
        "WorkflowQueryService",
        lambda _s: MagicMock(get_workflow=MagicMock(return_value=None)),
    )
    orch = WorkflowOrchestrator(
        session_factory=lambda: cast(Session, session),
        validation_coordinator=MagicMock(spec=DomainValidationCoordinator),
        preprocessing_coordinator=MagicMock(spec=SourcePreprocessingCoordinator),
        training_coordinator=MagicMock(spec=ModelTrainingCoordinator),
        evaluation_coordinator=MagicMock(spec=ModelEvaluationCoordinator),
        human_review_coordinator=MagicMock(spec=HumanReviewCoordinator),
    )
    with pytest.raises(WorkflowNotFoundError):
        orch._step_start(uuid.uuid4(), _dummy_actor())

    # Real unpatched _step_start -> WorkflowStartCoordinator -> WORKFLOW_STARTED & START_FAILED!
    from ai_lifecycle.audit_provenance.events import AuditEventType
    from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
    from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
    from ai_lifecycle.domain_contract import (
        CombinationRule,
        ComparisonOperator,
        QualityGateCondition,
    )
    from ai_lifecycle.evaluation import QualityGatePolicySnapshot, QualityGatePolicyStatus
    from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
    from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
    from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot
    from ai_lifecycle_plugins.fake_demo import FakeDemoPlugin

    def _run_real_step_start(
        *, missing_source: bool
    ) -> tuple[WorkflowOrchestrationOutcome, list[Any]]:
        now = datetime.now(UTC)
        actor = _dummy_actor()
        wf_id = uuid.uuid4()
        src_id = uuid.uuid4()
        eval_id = uuid.uuid4()
        reg_id = uuid.uuid4()
        pol_id = uuid.uuid4()
        art_ref = "python://ai_lifecycle_plugins.fake_demo:plugin"
        meta = FakeDemoPlugin().metadata
        art_hash = LocalPluginArtifactHasher().hash_reference(art_ref)

        wf_row = Workflow(
            id=wf_id,
            source_dataset_version_id=src_id,
            evaluation_dataset_version_id=eval_id,
            plugin_registration_id=reg_id,
            quality_gate_policy_id=pol_id,
            lifecycle_config={
                "validation_config": {},
                "training_config": {},
                "evaluation_config": {},
                "preprocessing_config": None,
            },
            initiated_by=actor.actor_id,
            state=WorkflowState.CREATED,
            created_at=now,
            started_at=None,
            completed_at=None,
            failure_reason=None,
            metadata_={},
        )
        dvs: dict[uuid.UUID, DatasetVersionSnapshot] = {
            eval_id: DatasetVersionSnapshot(
                id=eval_id,
                dataset_id=uuid.uuid4(),
                version=1,
                manifest_ref="fake://eval",
                content_identity="eval-id",
                created_at=now,
                created_by=actor.actor_id,
                metadata={},
            )
        }
        if not missing_source:
            dvs[src_id] = DatasetVersionSnapshot(
                id=src_id,
                dataset_id=uuid.uuid4(),
                version=1,
                manifest_ref="fake://src",
                content_identity="src-id",
                created_at=now,
                created_by=actor.actor_id,
                metadata={},
            )
        reg = PluginRegistrationSnapshot(
            id=reg_id,
            plugin_id=meta.plugin_id,
            version=meta.version,
            name=meta.name,
            domain_type=meta.domain_type,
            capabilities=meta.capabilities,
            artifact_ref=art_ref,
            artifact_hash=art_hash,
            registration_metadata={},
            validation_status=PluginValidationStatus.VALID,
            status=PluginStatus.ACTIVE,
            registered_at=now,
            registered_by=actor.actor_id,
        )
        pol = QualityGatePolicySnapshot(
            id=pol_id,
            policy_key="start-test-pol",
            version="1.0",
            source_plugin_registration_id=reg_id,
            conditions=(
                QualityGateCondition(
                    metric="accuracy",
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=0.8,
                ),
            ),
            combination_rule=CombinationRule.ALL,
            status=QualityGatePolicyStatus.ACTIVE,
            created_at=now,
            created_by=actor.actor_id,
            metadata={},
        )
        audit_log: list[Any] = []

        class _StartWorkflowRepo:
            def __init__(self, _s: Any) -> None:
                pass

            def get(self, wid: uuid.UUID) -> Workflow | None:
                return wf_row if wid == wf_id else None

            def get_for_update(self, wid: uuid.UUID) -> Workflow | None:
                return wf_row if wid == wf_id else None

        class _StartDatasetQuery:
            def __init__(self, _s: Any) -> None:
                pass

            def require_dataset_version(self, dvid: uuid.UUID) -> DatasetVersionSnapshot:
                if dvid not in dvs:
                    raise DatasetVersionNotFoundError(dvid)
                return dvs[dvid]

        class _StartPluginQuery:
            def __init__(self, _s: Any) -> None:
                pass

            def require_registration(self, rid: uuid.UUID) -> PluginRegistrationSnapshot:
                assert rid == reg_id
                return reg

        class _StartPolicyQuery:
            def __init__(self, _s: Any) -> None:
                pass

            def require_active_policy(self, pid: uuid.UUID) -> QualityGatePolicySnapshot:
                assert pid == pol_id
                return pol

        class _StartAuditCommand:
            def __init__(self, _s: Any) -> None:
                pass

            def record_event(self, command: Any) -> Any:
                audit_log.append(command)
                return command

        with monkeypatch.context() as mp:
            mp.setattr(wf_service_module, "WorkflowRepository", _StartWorkflowRepo)
            mp.setattr(wf_service_module, "DatasetQueryService", _StartDatasetQuery)
            mp.setattr(wf_service_module, "PluginRegistryQueryService", _StartPluginQuery)
            mp.setattr(wf_service_module, "QualityGatePolicyQueryService", _StartPolicyQuery)
            mp.setattr(wf_service_module, "AuditCommandService", _StartAuditCommand)

            val_coord = MagicMock(spec=DomainValidationCoordinator)
            val_coord.execute_validation.return_value = ValidationExecutionOutcome(
                workflow=_dummy_workflow_snapshot(
                    workflow_id=wf_id, state=WorkflowState.VALIDATION_FAILED
                ),
                validation_result=_dummy_validation_result(workflow_id=wf_id, valid=False),
            )
            real_orch = WorkflowOrchestrator(
                session_factory=lambda: cast(Session, _FakeSession(_InMemoryAuditStore())),
                validation_coordinator=val_coord,
                preprocessing_coordinator=MagicMock(spec=SourcePreprocessingCoordinator),
                training_coordinator=MagicMock(spec=ModelTrainingCoordinator),
                evaluation_coordinator=MagicMock(spec=ModelEvaluationCoordinator),
                human_review_coordinator=MagicMock(spec=HumanReviewCoordinator),
            )
            outcome = real_orch.run_until_review_or_terminal(wf_id, actor)
            if missing_source:
                val_coord.execute_validation.assert_not_called()
            else:
                val_coord.execute_validation.assert_called_once_with(wf_id, actor)
            return outcome, audit_log

    # Reset WorkflowQueryService patch from earlier in this test so real WorkflowQueryService runs.
    monkeypatch.undo()
    ok_outcome, ok_audits = _run_real_step_start(missing_source=False)
    assert ok_outcome.final_state is WorkflowState.VALIDATION_FAILED
    assert ok_outcome.stage_reached == "VALIDATION"
    assert [e.event_type for e in ok_audits] == [AuditEventType.WORKFLOW_STARTED]

    fail_outcome, fail_audits = _run_real_step_start(missing_source=True)
    assert fail_outcome.final_state is WorkflowState.FAILED
    assert fail_outcome.stage_reached == "START"
    assert [e.event_type for e in fail_audits] == [AuditEventType.WORKFLOW_START_FAILED]

    # Bounded single-query list_* services reject invalid limit/offset/bool values cleanly.
    mock_sess = MagicMock()
    ds_qs = DatasetQueryService(mock_sess)
    pm_qs = PluginRegistryQueryService(mock_sess)
    qg_qs = QualityGatePolicyQueryService(mock_sess)
    wf_qs = WorkflowQueryService(mock_sess)

    for bad_limit in (0, -1, 1001, True, False):
        with pytest.raises(ValueError, match="limit"):
            ds_qs.list_datasets(limit=bad_limit)
        with pytest.raises(ValueError, match="limit"):
            pm_qs.list_registrations(limit=bad_limit)
        with pytest.raises(ValueError, match="limit"):
            qg_qs.list_policies(limit=bad_limit)
        with pytest.raises(ValueError, match="limit"):
            wf_qs.list_workflows(limit=bad_limit)

    for bad_offset in (-1, 2_147_483_648, True, False):
        with pytest.raises(ValueError, match="offset"):
            ds_qs.list_datasets(offset=bad_offset)
        with pytest.raises(ValueError, match="offset"):
            pm_qs.list_registrations(offset=bad_offset)
        with pytest.raises(ValueError, match="offset"):
            qg_qs.list_policies(offset=bad_offset)
        with pytest.raises(ValueError, match="offset"):
            wf_qs.list_workflows(offset=bad_offset)

    with pytest.raises(ValueError, match="state"):
        wf_qs.list_workflows(state=cast(Any, "NOT_A_STATE"))
    with pytest.raises(ValueError, match="dataset name"):
        ds_qs.find_dataset_by_name("   ")
    with pytest.raises(ValueError, match="manifest_ref"):
        ds_qs.find_dataset_version_by_content(uuid.uuid4(), "  ", "cid")
    with pytest.raises(ValueError, match="content_identity"):
        ds_qs.find_dataset_version_by_content(uuid.uuid4(), "local://m", "  ")
