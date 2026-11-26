"""PostgreSQL integration tests for Phase IX Human Review services and workflows."""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
from database_target_guard import get_test_engine as get_engine
from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.audit_provenance.schemas import AuditEventType
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, AuthorizationError, Role
from ai_lifecycle.dataset.models import (
    Dataset,
    DatasetVersion,
    PreparedDataArtifact,
    PreprocessingOperation,
)
from ai_lifecycle.dataset.schemas import CreateDatasetVersionCommand, RegisterDatasetCommand
from ai_lifecycle.dataset.service import DatasetCommandService
from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    ComparisonOperator,
    EvaluationInput,
    EvaluationOutput,
    QualityGateCondition,
    TrainingInput,
    TrainingOutput,
)
from ai_lifecycle.evaluation import (
    QualityGateDecision,
    QualityGatePolicyCommandService,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.models import (
    EvaluationResult,
    EvaluationRun,
    QualityGatePolicy,
    QualityGateResult,
)
from ai_lifecycle.human_review.contracts import (
    ReviewDecisionType,
    ReviewTaskFailureCode,
    ReviewTaskStatus,
)
from ai_lifecycle.human_review.errors import HumanReviewError
from ai_lifecycle.human_review.models import ReviewDecision, ReviewTask
from ai_lifecycle.human_review.service import (
    HumanReviewCommandService,
    HumanReviewQueryService,
)
from ai_lifecycle.infrastructure import LocalArtifactStore
from ai_lifecycle.infrastructure.database import create_session_factory
from ai_lifecycle.model_lifecycle.models import ModelVersion, TrainingRun
from ai_lifecycle.plugin_management import RegisterPluginCommand
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.models import PluginRegistration
from ai_lifecycle.plugin_management.service import PluginRegistryCommandService
from ai_lifecycle.workflow import (
    CreateWorkflowCommand,
    DomainValidationCoordinator,
    HumanReviewCoordinator,
    LifecycleConfig,
    ModelEvaluationCoordinator,
    ModelTrainingCoordinator,
    QualityGateExecutionOutcome,
    ReviewDecisionNotAllowedError,
    ReviewTaskAlreadyCreatedError,
    ReviewTaskCreationNotAllowedError,
    SourcePreprocessingCoordinator,
    SubmitWorkflowReviewCommand,
    WorkflowCommandService,
    WorkflowOwnershipError,
    WorkflowSnapshot,
    WorkflowState,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle_plugins.preprocessing_demo import LocalPreprocessingDemoPlugin


@dataclass(frozen=True)
class PassedWorkflowCase:
    actor: ActorContext
    workflow: WorkflowSnapshot
    dataset_id: uuid.UUID
    policy_id: uuid.UUID
    plugin_registration_id: uuid.UUID
    quality_gate_result_id: uuid.UUID
    store: LocalArtifactStore


def _cleanup_review_case(
    workflow_id: uuid.UUID,
    dataset_id: uuid.UUID,
    policy_id: uuid.UUID,
    reg_id: uuid.UUID,
) -> None:
    with Session(get_engine()) as cleanup, cleanup.begin():
        eval_run_ids = cleanup.scalars(
            select(EvaluationRun.id).where(EvaluationRun.workflow_id == workflow_id)
        ).all()
        if eval_run_ids:
            eval_result_ids = cleanup.scalars(
                select(EvaluationResult.id).where(
                    EvaluationResult.evaluation_run_id.in_(eval_run_ids)
                )
            ).all()
            if eval_result_ids:
                qg_result_ids = cleanup.scalars(
                    select(QualityGateResult.id).where(
                        QualityGateResult.evaluation_result_id.in_(eval_result_ids)
                    )
                ).all()
                if qg_result_ids:
                    task_ids = cleanup.scalars(
                        select(ReviewTask.id).where(
                            ReviewTask.quality_gate_result_id.in_(qg_result_ids)
                        )
                    ).all()
                    if task_ids:
                        cleanup.execute(
                            delete(ReviewDecision).where(
                                ReviewDecision.review_task_id.in_(task_ids)
                            )
                        )
                        cleanup.execute(delete(ReviewTask).where(ReviewTask.id.in_(task_ids)))
                    cleanup.execute(
                        delete(QualityGateResult).where(QualityGateResult.id.in_(qg_result_ids))
                    )
                cleanup.execute(
                    delete(EvaluationResult).where(EvaluationResult.id.in_(eval_result_ids))
                )
            cleanup.execute(delete(EvaluationRun).where(EvaluationRun.id.in_(eval_run_ids)))

        train_run_ids = cleanup.scalars(
            select(TrainingRun.id).where(TrainingRun.workflow_id == workflow_id)
        ).all()
        if train_run_ids:
            cleanup.execute(
                delete(ModelVersion).where(ModelVersion.training_run_id.in_(train_run_ids))
            )
            cleanup.execute(delete(TrainingRun).where(TrainingRun.id.in_(train_run_ids)))

        op_ids = cleanup.scalars(
            select(PreprocessingOperation.id).where(
                PreprocessingOperation.workflow_id == workflow_id
            )
        ).all()
        if op_ids:
            cleanup.execute(
                delete(PreparedDataArtifact).where(
                    PreparedDataArtifact.preprocessing_operation_id.in_(op_ids)
                )
            )
            cleanup.execute(
                delete(PreprocessingOperation).where(PreprocessingOperation.id.in_(op_ids))
            )

        cleanup.execute(
            delete(AuditEvent).where(
                AuditEvent.target_id.in_([workflow_id, dataset_id, policy_id, reg_id])
                | (AuditEvent.details.op("->>")("workflow_id") == str(workflow_id))
                | (AuditEvent.details.op("->>")("dataset_id") == str(dataset_id))
            )
        )
        cleanup.execute(delete(ValidationResult).where(ValidationResult.workflow_id == workflow_id))
        cleanup.execute(delete(Workflow).where(Workflow.id == workflow_id))
        cleanup.execute(delete(QualityGatePolicy).where(QualityGatePolicy.id == policy_id))
        cleanup.execute(delete(PluginRegistration).where(PluginRegistration.id == reg_id))
        cleanup.execute(delete(DatasetVersion).where(DatasetVersion.dataset_id == dataset_id))
        cleanup.execute(delete(Dataset).where(Dataset.id == dataset_id))


def _write_staged_model(inp: TrainingInput) -> TrainingOutput:
    target = inp.run_context["output_target"]
    assert isinstance(target, dict)
    local_path = Path(str(target["local_path"]))
    artifact_ref = str(target["artifact_ref"])
    payload = b'{"weights":[0.5,0.5],"bias":0.1}'
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_bytes(payload)
    digest = f"sha256:{hashlib.sha256(payload).hexdigest()}"
    return TrainingOutput(
        produced_model_artifact=ArtifactDescriptor(
            artifact_ref=artifact_ref,
            artifact_hash=digest,
            metadata={"bytes": len(payload)},
        ),
        training_summary="Deterministic model trained for human review test.",
        training_metrics={"loss": 0.02},
        output_metadata={"ready": True},
    )


def _evaluate_pass(inp: EvaluationInput) -> EvaluationOutput:
    return EvaluationOutput(
        metrics={"accuracy": 0.98},
        summary="PASS metrics produced for review suite.",
        output_metadata={"suite": "human_review_integration"},
    )


def _create_passed_workflow_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> PassedWorkflowCase:
    store = LocalArtifactStore(tmp_path / f"artifacts-{uuid.uuid4()}")
    source_desc = store.put(
        b'{"samples": 10, "split": "train"}', f"datasets/{uuid.uuid4()}/train.json"
    )
    eval_desc = store.put(b'{"samples": 5, "split": "eval"}', f"datasets/{uuid.uuid4()}/eval.json")

    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER, Role.ADMIN}))
    artifact_ref = "python://ai_lifecycle_plugins.preprocessing_demo:plugin"
    meta = LocalPreprocessingDemoPlugin().metadata

    with Session(get_engine()) as session, session.begin():
        datasets = DatasetCommandService(session)
        dataset = datasets.register_dataset(
            RegisterDatasetCommand(name=f"review-int-{uuid.uuid4()}", description=""), actor
        )
        source = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref=source_desc.artifact_ref,
                content_identity="review-source-v1",
                metadata={"role": "source"},
            ),
            actor,
        )
        evaluation = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref=eval_desc.artifact_ref,
                content_identity="review-eval-v1",
                metadata={"role": "evaluation"},
            ),
            actor,
        )
        plugin = PluginRegistryCommandService(session).register_plugin(
            RegisterPluginCommand(
                plugin_id=meta.plugin_id,
                version=meta.version,
                name=meta.name,
                domain_type=meta.domain_type,
                capabilities=meta.capabilities,
                artifact_ref=artifact_ref,
                artifact_hash=LocalPluginArtifactHasher().hash_reference(artifact_ref),
            ),
            actor,
        )
        policy = QualityGatePolicyCommandService(session).register_policy(
            RegisterQualityGatePolicyCommand(
                policy_key=f"review-policy-{uuid.uuid4()}",
                version="1.0",
                conditions=(
                    QualityGateCondition(
                        metric="accuracy",
                        operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                        threshold=0.90,
                    ),
                ),
            ),
            actor,
        )
        wf_commands = WorkflowCommandService(session)
        created = wf_commands.create_workflow(
            CreateWorkflowCommand(
                source_dataset_version_id=source.id,
                evaluation_dataset_version_id=evaluation.id,
                plugin_registration_id=plugin.id,
                quality_gate_policy_id=policy.id,
                lifecycle_config=LifecycleConfig(
                    validation_config={"strict": True},
                    training_config={"epochs": 1},
                    evaluation_config={"metric": "accuracy"},
                    preprocessing_config={"normalize": True},
                ),
            ),
            actor,
        )
        started = wf_commands.start_workflow(created.id, actor)

    factory = create_session_factory(get_engine())
    try:
        DomainValidationCoordinator(factory).execute_validation(started.id, actor)
        SourcePreprocessingCoordinator(factory, store).execute_preprocessing_if_required(
            started.id, actor
        )

        monkeypatch.setattr(
            LocalPreprocessingDemoPlugin,
            "train",
            lambda self, inp: _write_staged_model(inp),
        )
        ModelTrainingCoordinator(factory, store).execute_training(started.id, actor)

        monkeypatch.setattr(
            LocalPreprocessingDemoPlugin,
            "evaluate",
            lambda self, inp: _evaluate_pass(inp),
        )
        eval_outcome = ModelEvaluationCoordinator(factory, store).execute_evaluation_and_gate(
            started.id, actor
        )
        assert isinstance(eval_outcome, QualityGateExecutionOutcome)
        assert eval_outcome.quality_gate_result is not None
        assert eval_outcome.quality_gate_result.decision is QualityGateDecision.PASS

        return PassedWorkflowCase(
            actor=actor,
            workflow=eval_outcome.workflow,
            dataset_id=dataset.id,
            policy_id=policy.id,
            plugin_registration_id=plugin.id,
            quality_gate_result_id=eval_outcome.quality_gate_result.id,
            store=store,
        )
    except Exception:
        _cleanup_review_case(started.id, dataset.id, policy.id, plugin.id)
        raise


@pytest.fixture
def passed_case(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[PassedWorkflowCase]:
    case = _create_passed_workflow_case(tmp_path, monkeypatch)
    try:
        yield case
    finally:
        _cleanup_review_case(
            case.workflow.id,
            case.dataset_id,
            case.policy_id,
            case.plugin_registration_id,
        )


def test_atomic_review_task_creation_and_waiting_for_review(
    passed_case: PassedWorkflowCase,
) -> None:
    factory = create_session_factory(get_engine())
    coordinator = HumanReviewCoordinator(factory)

    outcome = coordinator.create_review_task_after_pass(passed_case.workflow.id, passed_case.actor)

    assert outcome.workflow.state is WorkflowState.WAITING_FOR_REVIEW
    assert outcome.review_task is not None
    assert outcome.review_task.status is ReviewTaskStatus.PENDING
    assert outcome.review_task.quality_gate_result_id == passed_case.quality_gate_result_id

    # Verify PostgreSQL persistence
    with Session(get_engine()) as session:
        wf = session.get(Workflow, passed_case.workflow.id)
        assert wf is not None
        assert wf.state is WorkflowState.WAITING_FOR_REVIEW

        task = session.get(ReviewTask, outcome.review_task.id)
        assert task is not None
        assert task.status is ReviewTaskStatus.PENDING
        assert task.quality_gate_result_id == passed_case.quality_gate_result_id

        event = session.scalars(
            select(AuditEvent).where(
                AuditEvent.target_id == task.id,
                AuditEvent.event_type == AuditEventType.REVIEW_TASK_CREATED.value,
            )
        ).one_or_none()
        assert event is not None
        assert event.details.get("workflow_id") == str(passed_case.workflow.id)


def test_review_task_creation_failure_transitions_to_failed(
    passed_case: PassedWorkflowCase,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    factory = create_session_factory(get_engine())
    coordinator = HumanReviewCoordinator(factory)

    def _failing_create_task(self: Any, command: Any) -> Any:
        raise HumanReviewError("Injected review task creation failure")

    monkeypatch.setattr(HumanReviewCommandService, "create_review_task", _failing_create_task)

    outcome = coordinator.create_review_task_after_pass(passed_case.workflow.id, passed_case.actor)

    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.review_task is None

    # Verify PostgreSQL state: Workflow is FAILED, no ReviewTask exists
    with Session(get_engine()) as session:
        wf = session.get(Workflow, passed_case.workflow.id)
        assert wf is not None
        assert wf.state is WorkflowState.FAILED
        assert wf.failure_reason is not None
        assert wf.failure_reason.get("stage") == "REVIEW_TASK_CREATION"
        assert wf.failure_reason.get("code") == ReviewTaskFailureCode.CREATION_FAILED.value

        tasks = session.scalars(
            select(ReviewTask).where(
                ReviewTask.quality_gate_result_id == passed_case.quality_gate_result_id
            )
        ).all()
        assert len(tasks) == 0

        event = session.scalars(
            select(AuditEvent).where(
                AuditEvent.target_id == passed_case.workflow.id,
                AuditEvent.event_type == AuditEventType.REVIEW_TASK_CREATION_FAILED.value,
            )
        ).one_or_none()
        assert event is not None
        assert event.details.get("stage") == "REVIEW_TASK_CREATION"


def test_review_task_creation_guards_and_duplicate_prevention(
    passed_case: PassedWorkflowCase,
) -> None:
    factory = create_session_factory(get_engine())
    coordinator = HumanReviewCoordinator(factory)

    # 1. Unauthorized role raises AuthorizationError (requires Role.ML_ENGINEER)
    unauthorized = ActorContext(uuid.uuid4(), frozenset({Role.REVIEWER}))
    with pytest.raises(AuthorizationError):
        coordinator.create_review_task_after_pass(passed_case.workflow.id, unauthorized)

    # 2. Ownership mismatch raises WorkflowOwnershipError
    other_ml_eng = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER}))
    with pytest.raises(WorkflowOwnershipError):
        coordinator.create_review_task_after_pass(passed_case.workflow.id, other_ml_eng)

    # 3. First creation succeeds
    coordinator.create_review_task_after_pass(passed_case.workflow.id, passed_case.actor)

    # 4. Duplicate creation raises error
    with pytest.raises((ReviewTaskAlreadyCreatedError, ReviewTaskCreationNotAllowedError)):
        coordinator.create_review_task_after_pass(passed_case.workflow.id, passed_case.actor)


def test_submit_review_decision_role_enforcement(
    passed_case: PassedWorkflowCase,
) -> None:
    factory = create_session_factory(get_engine())
    coordinator = HumanReviewCoordinator(factory)
    task_outcome = coordinator.create_review_task_after_pass(
        passed_case.workflow.id, passed_case.actor
    )
    assert task_outcome.review_task is not None

    non_reviewer = ActorContext(passed_case.actor.actor_id, frozenset({Role.ML_ENGINEER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=passed_case.workflow.id,
        review_task_id=task_outcome.review_task.id,
        decision=ReviewDecisionType.APPROVE,
        comment="Review by ML Engineer without Reviewer role",
    )

    with pytest.raises(AuthorizationError):
        coordinator.submit_review_decision(cmd, non_reviewer)

    # Database untouched
    with Session(get_engine()) as session:
        wf = session.get(Workflow, passed_case.workflow.id)
        assert wf is not None
        assert wf.state is WorkflowState.WAITING_FOR_REVIEW

        task = session.get(ReviewTask, task_outcome.review_task.id)
        assert task is not None
        assert task.status is ReviewTaskStatus.PENDING

        decisions = session.scalars(
            select(ReviewDecision).where(ReviewDecision.review_task_id == task.id)
        ).all()
        assert len(decisions) == 0


def test_submit_review_decision_approve_atomic(
    passed_case: PassedWorkflowCase,
) -> None:
    factory = create_session_factory(get_engine())
    coordinator = HumanReviewCoordinator(factory)
    task_outcome = coordinator.create_review_task_after_pass(
        passed_case.workflow.id, passed_case.actor
    )
    assert task_outcome.review_task is not None

    reviewer = ActorContext(uuid.uuid4(), frozenset({Role.REVIEWER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=passed_case.workflow.id,
        review_task_id=task_outcome.review_task.id,
        decision=ReviewDecisionType.APPROVE,
        comment="Production ready model approved.",
    )

    decision_outcome = coordinator.submit_review_decision(cmd, reviewer)

    assert decision_outcome.workflow.state is WorkflowState.APPROVED
    assert decision_outcome.workflow.completed_at == decision_outcome.review_decision.decided_at
    assert decision_outcome.review_task.status is ReviewTaskStatus.COMPLETED
    assert decision_outcome.review_decision.decision is ReviewDecisionType.APPROVE
    assert decision_outcome.review_decision.reviewer_id == reviewer.actor_id

    # Verify PostgreSQL state
    with Session(get_engine()) as session:
        wf = session.get(Workflow, passed_case.workflow.id)
        assert wf is not None
        assert wf.state is WorkflowState.APPROVED
        assert wf.completed_at is not None

        task = session.get(ReviewTask, task_outcome.review_task.id)
        assert task is not None
        assert task.status is ReviewTaskStatus.COMPLETED
        assert task.completed_at is not None

        decision = session.get(ReviewDecision, decision_outcome.review_decision.id)
        assert decision is not None
        assert decision.decision is ReviewDecisionType.APPROVE
        assert decision.comment == "Production ready model approved."

        event = session.scalars(
            select(AuditEvent).where(
                AuditEvent.target_id == decision.id,
                AuditEvent.event_type == AuditEventType.REVIEW_DECISION_RECORDED.value,
            )
        ).one_or_none()
        assert event is not None
        assert event.details.get("decision") == "APPROVE"


def test_submit_review_decision_reject_atomic(
    passed_case: PassedWorkflowCase,
) -> None:
    factory = create_session_factory(get_engine())
    coordinator = HumanReviewCoordinator(factory)
    task_outcome = coordinator.create_review_task_after_pass(
        passed_case.workflow.id, passed_case.actor
    )
    assert task_outcome.review_task is not None

    reviewer = ActorContext(uuid.uuid4(), frozenset({Role.REVIEWER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=passed_case.workflow.id,
        review_task_id=task_outcome.review_task.id,
        decision=ReviewDecisionType.REJECT,
        comment="Rejected due to governance policy requirement.",
    )

    decision_outcome = coordinator.submit_review_decision(cmd, reviewer)

    assert decision_outcome.workflow.state is WorkflowState.REJECTED
    assert decision_outcome.review_task.status is ReviewTaskStatus.COMPLETED
    assert decision_outcome.review_decision.decision is ReviewDecisionType.REJECT

    # Verify PostgreSQL state
    with Session(get_engine()) as session:
        wf = session.get(Workflow, passed_case.workflow.id)
        assert wf is not None
        assert wf.state is WorkflowState.REJECTED

        task = session.get(ReviewTask, task_outcome.review_task.id)
        assert task is not None
        assert task.status is ReviewTaskStatus.COMPLETED

        decision = session.get(ReviewDecision, decision_outcome.review_decision.id)
        assert decision is not None
        assert decision.decision is ReviewDecisionType.REJECT

        event = session.scalars(
            select(AuditEvent).where(
                AuditEvent.target_id == decision.id,
                AuditEvent.event_type == AuditEventType.REVIEW_DECISION_RECORDED.value,
            )
        ).one_or_none()
        assert event is not None
        assert event.details.get("decision") == "REJECT"


def test_concurrent_duplicate_decision_rejection(
    passed_case: PassedWorkflowCase,
) -> None:
    factory = create_session_factory(get_engine())
    coordinator = HumanReviewCoordinator(factory)
    task_outcome = coordinator.create_review_task_after_pass(
        passed_case.workflow.id, passed_case.actor
    )
    assert task_outcome.review_task is not None

    reviewer = ActorContext(uuid.uuid4(), frozenset({Role.REVIEWER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=passed_case.workflow.id,
        review_task_id=task_outcome.review_task.id,
        decision=ReviewDecisionType.APPROVE,
        comment="First approval",
    )

    coordinator.submit_review_decision(cmd, reviewer)

    # Second submission on completed review task / non-WAITING workflow fails
    with pytest.raises(ReviewDecisionNotAllowedError):
        coordinator.submit_review_decision(cmd, reviewer)

    # PostgreSQL retains exactly 1 decision
    with Session(get_engine()) as session:
        decisions = session.scalars(
            select(ReviewDecision).where(
                ReviewDecision.review_task_id == task_outcome.review_task.id
            )
        ).all()
        assert len(decisions) == 1


def test_decision_write_failure_preserves_waiting_and_retries_to_approved(
    passed_case: PassedWorkflowCase,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    factory = create_session_factory(get_engine())
    coordinator = HumanReviewCoordinator(factory)
    task_outcome = coordinator.create_review_task_after_pass(
        passed_case.workflow.id, passed_case.actor
    )
    assert task_outcome.review_task is not None

    reviewer = ActorContext(uuid.uuid4(), frozenset({Role.REVIEWER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=passed_case.workflow.id,
        review_task_id=task_outcome.review_task.id,
        decision=ReviewDecisionType.APPROVE,
        comment="Retryable approval",
    )

    # Inject failure during audit recording within the transaction
    def _failing_audit(self: Any, command: Any) -> Any:
        raise SQLAlchemyError("Simulated write failure during audit recording")

    monkeypatch.setattr(AuditCommandService, "record_event", _failing_audit)

    with pytest.raises(SQLAlchemyError):
        coordinator.submit_review_decision(cmd, reviewer)

    # Verify rollback: Workflow STILL WAITING_FOR_REVIEW, Task STILL PENDING, zero decisions
    with Session(get_engine()) as session:
        wf = session.get(Workflow, passed_case.workflow.id)
        assert wf is not None
        assert wf.state is WorkflowState.WAITING_FOR_REVIEW

        task = session.get(ReviewTask, task_outcome.review_task.id)
        assert task is not None
        assert task.status is ReviewTaskStatus.PENDING

        decisions = session.scalars(
            select(ReviewDecision).where(
                ReviewDecision.review_task_id == task_outcome.review_task.id
            )
        ).all()
        assert len(decisions) == 0

    # Remove fault injection and retry
    monkeypatch.undo()

    outcome = coordinator.submit_review_decision(cmd, reviewer)
    assert outcome.workflow.state is WorkflowState.APPROVED
    assert outcome.review_task.status is ReviewTaskStatus.COMPLETED

    with Session(get_engine()) as session:
        wf = session.get(Workflow, passed_case.workflow.id)
        assert wf is not None
        assert wf.state is WorkflowState.APPROVED

        task = session.get(ReviewTask, task_outcome.review_task.id)
        assert task is not None
        assert task.status is ReviewTaskStatus.COMPLETED


def test_human_review_query_service_pending_and_detail(
    passed_case: PassedWorkflowCase,
) -> None:
    factory = create_session_factory(get_engine())
    coordinator = HumanReviewCoordinator(factory)
    task_outcome = coordinator.create_review_task_after_pass(
        passed_case.workflow.id, passed_case.actor
    )
    assert task_outcome.review_task is not None

    with Session(get_engine()) as session:
        hr_query = HumanReviewQueryService(session)

        # 1. list_pending_review_tasks includes the new task
        pending = hr_query.list_pending_review_tasks()
        assert any(t.id == task_outcome.review_task.id for t in pending)

        # 2. get_review_task_detail returns full view with None decision
        detail = hr_query.get_review_task_detail(task_outcome.review_task.id)
        assert detail.review_task.id == task_outcome.review_task.id
        assert detail.review_decision is None
        assert detail.workflow_id == passed_case.workflow.id
        assert detail.quality_gate_result.id == passed_case.quality_gate_result_id
        assert detail.quality_gate_policy.id == passed_case.policy_id
        assert detail.plugin_registration.id == passed_case.plugin_registration_id

    # Submit decision
    reviewer = ActorContext(uuid.uuid4(), frozenset({Role.REVIEWER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=passed_case.workflow.id,
        review_task_id=task_outcome.review_task.id,
        decision=ReviewDecisionType.APPROVE,
        comment="Detail view verification",
    )
    decision_outcome = coordinator.submit_review_decision(cmd, reviewer)

    with Session(get_engine()) as session:
        hr_query = HumanReviewQueryService(session)

        # 3. list_pending_review_tasks no longer includes this task
        pending_after = hr_query.list_pending_review_tasks()
        assert not any(t.id == task_outcome.review_task.id for t in pending_after)

        # 4. get_review_task_detail now includes the populated decision
        detail_after = hr_query.get_review_task_detail(task_outcome.review_task.id)
        assert detail_after.review_decision is not None
        assert detail_after.review_decision.id == decision_outcome.review_decision.id
        assert detail_after.review_decision.decision is ReviewDecisionType.APPROVE


def test_concurrent_list_pending_review_tasks_no_split_read_crash(
    passed_case: PassedWorkflowCase,
) -> None:
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    factory = create_session_factory(get_engine())
    coordinator = HumanReviewCoordinator(factory)
    task_outcome = coordinator.create_review_task_after_pass(
        passed_case.workflow.id, passed_case.actor
    )
    assert task_outcome.review_task is not None
    stop_reading = Event()
    reads = 0

    def reader_loop() -> int:
        nonlocal reads
        while not stop_reading.is_set():
            with Session(get_engine()) as session:
                HumanReviewQueryService(session).list_pending_review_tasks()
                reads += 1
        return reads

    reviewer = ActorContext(uuid.uuid4(), frozenset({Role.REVIEWER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=passed_case.workflow.id,
        review_task_id=task_outcome.review_task.id,
        decision=ReviewDecisionType.APPROVE,
        comment="Concurrent snapshot read check",
    )
    with ThreadPoolExecutor(max_workers=1) as pool:
        reader = pool.submit(reader_loop)
        try:
            coordinator.submit_review_decision(cmd, reviewer)
        finally:
            stop_reading.set()
        assert reader.result(timeout=10) >= 0
