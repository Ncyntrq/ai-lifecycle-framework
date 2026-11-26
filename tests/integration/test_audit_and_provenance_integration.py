"""PostgreSQL integration tests for Phase X AuditEvent and ProvenanceQueryService DAG views."""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from database_target_guard import get_test_engine as get_engine
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.errors import ProvenanceTargetNotFoundError
from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.audit_provenance.provenance import ProvenanceQueryService
from ai_lifecycle.audit_provenance.schemas import (
    AuditEventType,
    RecordAuditEventCommand,
)
from ai_lifecycle.audit_provenance.service import (
    AuditCommandService,
    AuditQueryService,
)
from ai_lifecycle.common.authorization import ActorContext, Role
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
    ReviewTaskStatus,
)
from ai_lifecycle.human_review.models import ReviewDecision, ReviewTask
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
    SourcePreprocessingCoordinator,
    SubmitWorkflowReviewCommand,
    TrainingExecutionOutcome,
    WorkflowCommandService,
    WorkflowSnapshot,
    WorkflowState,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle_plugins.preprocessing_demo import LocalPreprocessingDemoPlugin


@dataclass(frozen=True)
class ProvenanceWorkflowCase:
    actor: ActorContext
    workflow: WorkflowSnapshot
    dataset_id: uuid.UUID
    policy_id: uuid.UUID
    plugin_registration_id: uuid.UUID
    model_version_id: uuid.UUID
    quality_gate_result_id: uuid.UUID
    review_task_id: uuid.UUID
    review_decision_id: uuid.UUID
    store: LocalArtifactStore


def _cleanup_case_by_workflow_id(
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
    payload = b'{"weights":[0.8,0.2],"bias":0.05}'
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_bytes(payload)
    digest = f"sha256:{hashlib.sha256(payload).hexdigest()}"
    return TrainingOutput(
        produced_model_artifact=ArtifactDescriptor(
            artifact_ref=artifact_ref,
            artifact_hash=digest,
            metadata={"bytes": len(payload)},
        ),
        training_summary="Deterministic model trained for provenance test.",
        training_metrics={"loss": 0.01},
        output_metadata={"ready": True},
    )


def _evaluate_pass(inp: EvaluationInput) -> EvaluationOutput:
    return EvaluationOutput(
        metrics={"accuracy": 0.99},
        summary="PASS metrics produced for provenance test.",
        output_metadata={"suite": "provenance_integration"},
    )


def _create_approved_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> ProvenanceWorkflowCase:
    store = LocalArtifactStore(tmp_path / f"artifacts-{uuid.uuid4()}")
    source_desc = store.put(
        b'{"samples": 20, "split": "train"}', f"datasets/{uuid.uuid4()}/train.json"
    )
    eval_desc = store.put(b'{"samples": 10, "split": "eval"}', f"datasets/{uuid.uuid4()}/eval.json")

    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER, Role.ADMIN}))
    reviewer = ActorContext(uuid.uuid4(), frozenset({Role.REVIEWER}))
    artifact_ref = "python://ai_lifecycle_plugins.preprocessing_demo:plugin"
    meta = LocalPreprocessingDemoPlugin().metadata

    with Session(get_engine()) as session, session.begin():
        datasets = DatasetCommandService(session)
        dataset = datasets.register_dataset(
            RegisterDatasetCommand(name=f"prov-int-{uuid.uuid4()}", description=""), actor
        )
        source = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref=source_desc.artifact_ref,
                content_identity="prov-source-v1",
                metadata={"role": "source"},
            ),
            actor,
        )
        evaluation = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref=eval_desc.artifact_ref,
                content_identity="prov-eval-v1",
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
                policy_key=f"prov-policy-{uuid.uuid4()}",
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
        train_outcome = ModelTrainingCoordinator(factory, store).execute_training(started.id, actor)
        assert isinstance(train_outcome, TrainingExecutionOutcome)
        assert train_outcome.model_version is not None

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

        hr_coordinator = HumanReviewCoordinator(factory)
        task_outcome = hr_coordinator.create_review_task_after_pass(started.id, actor)
        assert task_outcome.review_task is not None

        decision_outcome = hr_coordinator.submit_review_decision(
            SubmitWorkflowReviewCommand(
                workflow_id=started.id,
                review_task_id=task_outcome.review_task.id,
                decision=ReviewDecisionType.APPROVE,
                comment="Approved for provenance integration suite.",
            ),
            reviewer,
        )

        return ProvenanceWorkflowCase(
            actor=actor,
            workflow=decision_outcome.workflow,
            dataset_id=dataset.id,
            policy_id=policy.id,
            plugin_registration_id=plugin.id,
            model_version_id=train_outcome.model_version.id,
            quality_gate_result_id=eval_outcome.quality_gate_result.id,
            review_task_id=task_outcome.review_task.id,
            review_decision_id=decision_outcome.review_decision.id,
            store=store,
        )
    except Exception:
        _cleanup_case_by_workflow_id(started.id, dataset.id, policy.id, plugin.id)
        raise


@pytest.fixture
def approved_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[ProvenanceWorkflowCase]:
    case = _create_approved_case(tmp_path, monkeypatch)
    try:
        yield case
    finally:
        _cleanup_case_by_workflow_id(
            case.workflow.id,
            case.dataset_id,
            case.policy_id,
            case.plugin_registration_id,
        )


def test_audit_event_persistence_and_queries() -> None:
    target_id = uuid.uuid4()
    actor_id = uuid.uuid4()

    with Session(get_engine()) as session, session.begin():
        commands = AuditCommandService(session)
        queries = AuditQueryService(session)

        # 1. Record events
        e1 = commands.record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.WORKFLOW_CREATED,
                actor_id=actor_id,
                target_type="workflow",
                target_id=target_id,
                details={"step": 1},
                metadata={"test": "audit_query"},
            )
        )
        e2 = commands.record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.WORKFLOW_STARTED,
                actor_id=actor_id,
                target_type="workflow",
                target_id=target_id,
                details={"step": 2},
                metadata={"test": "audit_query"},
            )
        )

        # 2. get_event & require_event
        fetched = queries.get_event(e1.id)
        assert fetched is not None
        assert fetched.id == e1.id
        assert fetched.event_type == AuditEventType.WORKFLOW_CREATED
        assert fetched.details.get("step") == 1

        required = queries.require_event(e2.id)
        assert required.id == e2.id
        assert required.event_type == AuditEventType.WORKFLOW_STARTED

        # 3. list_events_by_target (chronological asc)
        by_target = queries.list_events_by_target("workflow", target_id)
        assert len(by_target) == 2
        assert by_target[0].id == e1.id
        assert by_target[1].id == e2.id

        # 4. list_events with filters
        filtered = queries.list_events(
            limit=10,
            target_type="workflow",
            event_type=AuditEventType.WORKFLOW_STARTED,
            actor_id=actor_id,
        )
        assert len(filtered) >= 1
        assert filtered[0].id == e2.id

    # Cleanup
    with Session(get_engine()) as cleanup, cleanup.begin():
        cleanup.execute(delete(AuditEvent).where(AuditEvent.target_id == target_id))


def test_provenance_full_dag_approved_views(
    approved_case: ProvenanceWorkflowCase,
) -> None:
    with Session(get_engine()) as session:
        prov_service = ProvenanceQueryService(session)

        # View 1: Workflow Provenance
        wf_view = prov_service.get_workflow_provenance(approved_case.workflow.id)
        assert wf_view.workflow.id == approved_case.workflow.id
        assert wf_view.workflow.state is WorkflowState.APPROVED
        assert wf_view.source_dataset_version is not None
        assert wf_view.evaluation_dataset_version is not None
        assert wf_view.plugin_registration.id == approved_case.plugin_registration_id
        assert wf_view.quality_gate_policy.id == approved_case.policy_id
        assert wf_view.validation_result is not None
        assert wf_view.validation_result.valid is True
        assert wf_view.preprocessing_operation is not None
        assert wf_view.prepared_data_artifact is not None
        assert wf_view.training_run is not None
        assert wf_view.model_version is not None
        assert wf_view.model_version.id == approved_case.model_version_id
        assert wf_view.evaluation_run is not None
        assert wf_view.evaluation_result is not None
        assert wf_view.quality_gate_result is not None
        assert wf_view.quality_gate_result.id == approved_case.quality_gate_result_id
        assert wf_view.quality_gate_result.decision is QualityGateDecision.PASS
        assert wf_view.review_task is not None
        assert wf_view.review_task.id == approved_case.review_task_id
        assert wf_view.review_task.status is ReviewTaskStatus.COMPLETED
        assert wf_view.review_decision is not None
        assert wf_view.review_decision.id == approved_case.review_decision_id
        assert wf_view.review_decision.decision is ReviewDecisionType.APPROVE

        # View 2: Model Provenance
        model_view = prov_service.get_model_provenance(approved_case.model_version_id)
        assert model_view.model_version.id == approved_case.model_version_id
        assert model_view.training_run.id == wf_view.training_run.id
        assert model_view.workflow.id == approved_case.workflow.id
        assert model_view.evaluation_run is not None
        assert model_view.evaluation_result is not None
        assert model_view.quality_gate_result is not None
        assert model_view.review_task is not None
        assert model_view.review_decision is not None
        assert model_view.review_decision.decision is ReviewDecisionType.APPROVE

        # View 3: Review Decision Provenance
        decision_view = prov_service.get_review_decision_provenance(
            approved_case.review_decision_id
        )
        assert decision_view.review_decision.id == approved_case.review_decision_id
        assert decision_view.review_task.id == approved_case.review_task_id
        assert decision_view.quality_gate_result.id == approved_case.quality_gate_result_id
        assert decision_view.evaluation_result.id == wf_view.evaluation_result.id
        assert decision_view.evaluation_run.id == wf_view.evaluation_run.id
        assert decision_view.model_version.id == approved_case.model_version_id
        assert decision_view.training_run.id == wf_view.training_run.id
        assert decision_view.workflow.id == approved_case.workflow.id


def test_provenance_dag_early_termination_views(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify zero downstream fabrication when workflow terminates early."""
    store = LocalArtifactStore(tmp_path / f"artifacts-{uuid.uuid4()}")
    source_desc = store.put(
        b'{"samples": 10, "split": "train"}', f"datasets/{uuid.uuid4()}/train.json"
    )
    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER, Role.ADMIN}))
    artifact_ref = "python://ai_lifecycle_plugins.preprocessing_demo:plugin"
    meta = LocalPreprocessingDemoPlugin().metadata

    with Session(get_engine()) as session, session.begin():
        datasets = DatasetCommandService(session)
        dataset = datasets.register_dataset(
            RegisterDatasetCommand(name=f"early-{uuid.uuid4()}", description=""), actor
        )
        source = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref=source_desc.artifact_ref,
                content_identity="early-source-v1",
                metadata={"role": "source"},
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
                policy_key=f"early-policy-{uuid.uuid4()}",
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
                evaluation_dataset_version_id=source.id,
                plugin_registration_id=plugin.id,
                quality_gate_policy_id=policy.id,
                lifecycle_config=LifecycleConfig(
                    validation_config={"strict": True},
                    training_config={"epochs": 1},
                    evaluation_config={"metric": "accuracy"},
                ),
            ),
            actor,
        )
        started = wf_commands.start_workflow(created.id, actor)

    factory = create_session_factory(get_engine())

    try:
        # Validate workflow (valid=True)
        DomainValidationCoordinator(factory).execute_validation(started.id, actor)

        # Preprocessing & Training NOT executed yet
        with Session(get_engine()) as session:
            prov_service = ProvenanceQueryService(session)
            view = prov_service.get_workflow_provenance(started.id)

            assert view.workflow.id == started.id
            assert view.validation_result is not None
            assert view.validation_result.valid is True
            # Zero downstream fabrication
            assert view.preprocessing_operation is None
            assert view.prepared_data_artifact is None
            assert view.training_run is None
            assert view.model_version is None
            assert view.evaluation_run is None
            assert view.evaluation_result is None
            assert view.quality_gate_result is None
            assert view.review_task is None
            assert view.review_decision is None
    finally:
        _cleanup_case_by_workflow_id(started.id, dataset.id, policy.id, plugin.id)


def test_provenance_target_not_found_errors() -> None:
    with Session(get_engine()) as session:
        prov = ProvenanceQueryService(session)
        random_id = uuid.uuid4()

        with pytest.raises(ProvenanceTargetNotFoundError) as exc_wf:
            prov.get_workflow_provenance(random_id)
        assert "Workflow" in str(exc_wf.value)

        with pytest.raises(ProvenanceTargetNotFoundError) as exc_model:
            prov.get_model_provenance(random_id)
        assert "ModelVersion" in str(exc_model.value)

        with pytest.raises(ProvenanceTargetNotFoundError) as exc_dec:
            prov.get_review_decision_provenance(random_id)
        assert "ReviewDecision" in str(exc_dec.value)
