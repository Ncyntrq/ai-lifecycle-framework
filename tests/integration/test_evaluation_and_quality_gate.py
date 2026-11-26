"""PostgreSQL integration tests for Evaluation services and ModelEvaluationCoordinator."""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Barrier
from typing import Any

import pytest
from database_target_guard import get_test_engine as get_engine
from sqlalchemy import delete, select, text
from sqlalchemy.exc import IntegrityError, ProgrammingError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from ai_lifecycle.audit_provenance.models import AuditEvent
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
    DuplicateQualityGateResultError,
    EvaluateQualityGateCommand,
    EvaluationCommandService,
    EvaluationConflictError,
    EvaluationFailureCode,
    EvaluationQueryService,
    EvaluationRunStatus,
    QualityGateDecision,
    QualityGateFailureCode,
    QualityGatePolicyCommandService,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.models import (
    EvaluationResult,
    EvaluationRun,
    QualityGatePolicy,
    QualityGateResult,
)
from ai_lifecycle.infrastructure import AssignedEvaluationStaging, LocalArtifactStore
from ai_lifecycle.infrastructure.database import create_session_factory
from ai_lifecycle.model_lifecycle.models import ModelVersion, TrainingRun
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    RegisterPluginCommand,
    ResolvedCapability,
    verify_capability_snapshot,
)
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.models import PluginRegistration
from ai_lifecycle.plugin_management.service import PluginRegistryCommandService
from ai_lifecycle.workflow import (
    CreateWorkflowCommand,
    DomainValidationCoordinator,
    EvaluationAlreadyRecordedError,
    EvaluationExecutionOutcome,
    EvaluationInProgressError,
    LifecycleConfig,
    ModelEvaluationCoordinator,
    ModelTrainingCoordinator,
    PreprocessingExecutionOutcome,
    QualityGateExecutionOutcome,
    SourcePreprocessingCoordinator,
    TrainingExecutionOutcome,
    WorkflowCommandService,
    WorkflowSnapshot,
    WorkflowState,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle_plugins.preprocessing_demo import LocalPreprocessingDemoPlugin


@dataclass(frozen=True)
class TrainedWorkflowCase:
    actor: ActorContext
    workflow: WorkflowSnapshot
    dataset_id: uuid.UUID
    store: LocalArtifactStore
    prepared_artifact_id: uuid.UUID | None
    model_version_id: uuid.UUID


def _cleanup_eval_case(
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
                cleanup.execute(
                    delete(QualityGateResult).where(
                        QualityGateResult.evaluation_result_id.in_(eval_result_ids)
                    )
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
        training_summary="Deterministic model trained for evaluation suite.",
        training_metrics={"loss": 0.03},
        output_metadata={"ready": True},
    )


def _create_trained_workflow_case(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    *,
    same_dataset: bool,
    preprocessing_config: dict[str, Any] | None,
    conditions: tuple[QualityGateCondition, ...],
) -> TrainedWorkflowCase:
    store = LocalArtifactStore(tmp_path / f"artifacts-{uuid.uuid4()}")
    source_desc = store.put(
        b'{"samples": 12, "split": "train"}', f"datasets/{uuid.uuid4()}/train.json"
    )
    eval_desc = (
        source_desc
        if same_dataset
        else store.put(b'{"samples": 6, "split": "eval"}', f"datasets/{uuid.uuid4()}/eval.json")
    )

    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER, Role.ADMIN}))
    artifact_ref = "python://ai_lifecycle_plugins.preprocessing_demo:plugin"
    meta = LocalPreprocessingDemoPlugin().metadata

    with Session(get_engine()) as session, session.begin():
        datasets = DatasetCommandService(session)
        dataset = datasets.register_dataset(
            RegisterDatasetCommand(name=f"eval-int-{uuid.uuid4()}", description=""), actor
        )
        source = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref=source_desc.artifact_ref,
                content_identity="eval-source-v1",
                metadata={"role": "source"},
            ),
            actor,
        )
        evaluation = (
            source
            if same_dataset
            else datasets.create_dataset_version(
                CreateDatasetVersionCommand(
                    dataset_id=dataset.id,
                    manifest_ref=eval_desc.artifact_ref,
                    content_identity="eval-holdout-v1",
                    metadata={"role": "evaluation"},
                ),
                actor,
            )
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
                policy_key=f"eval-policy-{uuid.uuid4()}",
                version="1.0",
                conditions=conditions,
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
                    training_config={"epochs": 2},
                    evaluation_config={"iou_threshold": 0.5},
                    preprocessing_config=preprocessing_config,
                ),
            ),
            actor,
        )
        started = wf_commands.start_workflow(created.id, actor)

    factory = create_session_factory(get_engine())
    val_outcome = DomainValidationCoordinator(factory).execute_validation(started.id, actor)
    assert val_outcome.validation_result is not None and val_outcome.validation_result.valid is True

    prep_outcome = SourcePreprocessingCoordinator(factory, store).execute_preprocessing_if_required(
        started.id, actor
    )
    assert isinstance(prep_outcome, PreprocessingExecutionOutcome)
    prepared_id = prep_outcome.artifact.id if prep_outcome.artifact is not None else None

    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "train",
        lambda self, inp: _write_staged_model(inp),
    )
    train_outcome = ModelTrainingCoordinator(factory, store).execute_training(started.id, actor)
    assert isinstance(train_outcome, TrainingExecutionOutcome)
    assert train_outcome.model_version is not None

    return TrainedWorkflowCase(
        actor=actor,
        workflow=train_outcome.workflow,
        dataset_id=dataset.id,
        store=store,
        prepared_artifact_id=prepared_id,
        model_version_id=train_outcome.model_version.id,
    )


ALL_FIVE_OPERATOR_CONDITIONS: tuple[QualityGateCondition, ...] = (
    QualityGateCondition(
        metric="accuracy",
        operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
        threshold=0.90,
    ),
    QualityGateCondition(
        metric="macro_f1",
        operator=ComparisonOperator.GREATER_THAN,
        threshold=0.85,
    ),
    QualityGateCondition(
        metric="false_positive_rate",
        operator=ComparisonOperator.LESS_THAN_OR_EQUAL,
        threshold=0.05,
    ),
    QualityGateCondition(
        metric="latency_ms",
        operator=ComparisonOperator.LESS_THAN,
        threshold=50.0,
    ),
    QualityGateCondition(
        metric="calibration_bucket",
        operator=ComparisonOperator.EQUAL,
        threshold=1.0,
    ),
)


@pytest.fixture
def split_preprocessed_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TrainedWorkflowCase]:
    case = _create_trained_workflow_case(
        tmp_path,
        monkeypatch,
        same_dataset=False,
        preprocessing_config={"normalize": True},
        conditions=ALL_FIVE_OPERATOR_CONDITIONS,
    )
    try:
        yield case
    finally:
        _cleanup_eval_case(
            case.workflow.id,
            case.dataset_id,
            case.workflow.quality_gate_policy_id,
            case.workflow.plugin_registration_id,
        )


@pytest.fixture
def same_dataset_preprocessed_case(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TrainedWorkflowCase]:
    case = _create_trained_workflow_case(
        tmp_path,
        monkeypatch,
        same_dataset=True,
        preprocessing_config={"normalize": True},
        conditions=(
            QualityGateCondition(
                metric="accuracy",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.90,
            ),
        ),
    )
    try:
        yield case
    finally:
        _cleanup_eval_case(
            case.workflow.id,
            case.dataset_id,
            case.workflow.quality_gate_policy_id,
            case.workflow.plugin_registration_id,
        )


def test_split_dataset_enforces_none_prepared_artifact_all_five_operators_pass_and_zero_locks(
    split_preprocessed_case: TrainedWorkflowCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert split_preprocessed_case.prepared_artifact_id is not None
    sessions: list[Session] = []
    captured_eval_inputs: list[EvaluationInput] = []

    class TrackedSession(Session):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            sessions.append(self)

    def assert_no_db_locks() -> None:
        assert sessions and all(not s.in_transaction() for s in sessions)
        with Session(get_engine()) as observer, observer.begin():
            observer.execute(
                select(Workflow)
                .where(Workflow.id == split_preprocessed_case.workflow.id)
                .with_for_update(nowait=True)
            )
            observer.execute(
                select(EvaluationRun)
                .where(EvaluationRun.workflow_id == split_preprocessed_case.workflow.id)
                .with_for_update(nowait=True)
            )

    def wrapped_verifier(cmd: PluginCapabilityVerificationInput) -> ResolvedCapability:
        assert_no_db_locks()
        return verify_capability_snapshot(cmd)

    def wrapped_evaluate(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        assert_no_db_locks()
        captured_eval_inputs.append(inp)
        staging_dir = Path(str(inp.evaluation_context["staging_dir"]))
        staging_prefix = str(inp.evaluation_context["staging_prefix"])
        report_bytes = json.dumps({"confusion_matrix": [[10, 0], [0, 10]]}).encode("utf-8")
        (staging_dir / "report.json").write_bytes(report_bytes)
        report_hash = f"sha256:{hashlib.sha256(report_bytes).hexdigest()}"
        return EvaluationOutput(
            metrics={
                "accuracy": 0.94,
                "macro_f1": 0.91,
                "false_positive_rate": 0.05,
                "latency_ms": 12.5,
                "calibration_bucket": 1.0,
            },
            summary="Split evaluation across all 5 operators.",
            artifacts=(
                ArtifactDescriptor(
                    artifact_ref=f"{staging_prefix}/report.json",
                    artifact_hash=report_hash,
                    metadata={"kind": "confusion-matrix"},
                ),
            ),
            output_metadata={"evaluated_samples": 6},
        )

    real_put = LocalArtifactStore.put
    real_allocate_eval_staging = LocalArtifactStore.allocate_evaluation_staging
    real_publish_eval = LocalArtifactStore.publish_evaluation_artifacts

    def wrapped_put(
        self: LocalArtifactStore,
        source: Any,
        logical_key: str,
        *,
        metadata: Any = None,
    ) -> ArtifactDescriptor:
        if logical_key.startswith("evaluations/"):
            assert_no_db_locks()
        return real_put(self, source, logical_key, metadata=metadata)

    def wrapped_allocate_eval_staging(
        self: LocalArtifactStore,
        workflow_id: uuid.UUID,
        evaluation_run_id: uuid.UUID,
        *,
        candidate_id: uuid.UUID | None = None,
    ) -> AssignedEvaluationStaging:
        assert_no_db_locks()
        return real_allocate_eval_staging(
            self,
            workflow_id,
            evaluation_run_id,
            candidate_id=candidate_id,
        )

    def wrapped_publish_eval(
        self: LocalArtifactStore,
        staging: Any,
        descriptors: Any,
    ) -> tuple[ArtifactDescriptor, ...]:
        assert_no_db_locks()
        return real_publish_eval(self, staging, descriptors)

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", wrapped_evaluate)
    monkeypatch.setattr(LocalArtifactStore, "put", wrapped_put)
    monkeypatch.setattr(
        LocalArtifactStore, "allocate_evaluation_staging", wrapped_allocate_eval_staging
    )
    monkeypatch.setattr(LocalArtifactStore, "publish_evaluation_artifacts", wrapped_publish_eval)

    factory = sessionmaker(get_engine(), class_=TrackedSession, expire_on_commit=False)
    coord = ModelEvaluationCoordinator(
        factory, split_preprocessed_case.store, capability_verifier=wrapped_verifier
    )
    outcome = coord.execute_evaluation_and_gate(
        split_preprocessed_case.workflow.id, split_preprocessed_case.actor
    )

    assert isinstance(outcome, QualityGateExecutionOutcome)
    # Valid PASS keeps Workflow in IN_PROGRESS ready for WP-03 Human Review!
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS
    assert outcome.workflow.completed_at is None
    assert outcome.workflow.failure_reason is None
    assert outcome.evaluation_run is not None
    assert outcome.evaluation_run.status is EvaluationRunStatus.SUCCEEDED
    assert (
        outcome.evaluation_run.evaluation_dataset_version_id
        == split_preprocessed_case.workflow.evaluation_dataset_version_id
    )
    assert outcome.evaluation_run.prepared_data_artifact_id is None
    assert outcome.evaluation_result is not None
    assert len(outcome.evaluation_result.artifact_refs) == 1
    sealed_ref = outcome.evaluation_result.artifact_refs[0]
    assert sealed_ref.artifact_ref.startswith(
        f"local://evaluations/{split_preprocessed_case.workflow.id}/{outcome.evaluation_run.id}/"
    )
    assert sealed_ref.artifact_hash is not None
    assert split_preprocessed_case.store.verify(sealed_ref.artifact_ref, sealed_ref.artifact_hash)
    assert outcome.quality_gate_result is not None
    assert outcome.quality_gate_result.decision is QualityGateDecision.PASS
    assert len(outcome.quality_gate_result.evaluated_conditions) == 5
    assert all(c.passed for c in outcome.quality_gate_result.evaluated_conditions)
    assert len(captured_eval_inputs) == 1
    assert captured_eval_inputs[0].evaluation_context["prepared_data_artifact_id"] is None


def test_same_dataset_with_preprocessing_reuses_prepared_data_artifact(
    same_dataset_preprocessed_case: TrainedWorkflowCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert same_dataset_preprocessed_case.prepared_artifact_id is not None
    captured_inputs: list[EvaluationInput] = []

    def wrapped_evaluate(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        captured_inputs.append(inp)
        return EvaluationOutput(
            metrics={"accuracy": 0.95},
            summary="Same-dataset prepared evaluation.",
            artifacts=(),
            output_metadata={},
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", wrapped_evaluate)
    coord = ModelEvaluationCoordinator(
        create_session_factory(get_engine()), same_dataset_preprocessed_case.store
    )
    outcome = coord.execute_evaluation_and_gate(
        same_dataset_preprocessed_case.workflow.id, same_dataset_preprocessed_case.actor
    )

    assert isinstance(outcome, QualityGateExecutionOutcome)
    assert outcome.evaluation_run is not None
    assert (
        outcome.evaluation_run.prepared_data_artifact_id
        == same_dataset_preprocessed_case.prepared_artifact_id
    )
    assert len(captured_inputs) == 1
    assert captured_inputs[0].evaluation_data_ref.artifact_ref.startswith("local://prepared/")
    assert outcome.quality_gate_result is not None
    assert outcome.quality_gate_result.decision is QualityGateDecision.PASS
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS


def test_valid_quality_gate_fail_commits_result_and_transitions_to_gate_failed(
    split_preprocessed_case: TrainedWorkflowCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    def below_threshold_eval(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        return EvaluationOutput(
            metrics={
                "accuracy": 0.72,  # fails >= 0.90
                "macro_f1": 0.91,
                "false_positive_rate": 0.03,
                "latency_ms": 15.0,
                "calibration_bucket": 1.0,
            },
            summary="Below accuracy threshold.",
            artifacts=(),
            output_metadata={},
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", below_threshold_eval)
    coord = ModelEvaluationCoordinator(
        create_session_factory(get_engine()), split_preprocessed_case.store
    )
    outcome = coord.execute_evaluation_and_gate(
        split_preprocessed_case.workflow.id, split_preprocessed_case.actor
    )

    assert isinstance(outcome, QualityGateExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.GATE_FAILED
    assert outcome.workflow.completed_at is not None
    assert outcome.workflow.failure_reason is None
    assert outcome.quality_gate_result is not None
    assert outcome.quality_gate_result.decision is QualityGateDecision.FAIL
    assert outcome.quality_gate_result.evaluated_conditions[0].passed is False


def test_missing_metric_creates_zero_quality_gate_results_and_fails_workflow_technically(
    split_preprocessed_case: TrainedWorkflowCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing_metric_eval(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        # Deliberately omit macro_f1, false_positive_rate, latency_ms, calibration_bucket.
        return EvaluationOutput(
            metrics={"accuracy": 0.99},
            summary="Missing required policy metrics.",
            artifacts=(),
            output_metadata={},
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", missing_metric_eval)
    coord = ModelEvaluationCoordinator(
        create_session_factory(get_engine()), split_preprocessed_case.store
    )
    outcome = coord.execute_evaluation_and_gate(
        split_preprocessed_case.workflow.id, split_preprocessed_case.actor
    )

    assert isinstance(outcome, QualityGateExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.stage == "QUALITY_GATE"
    assert outcome.workflow.failure_reason.code is QualityGateFailureCode.METRIC_MISSING
    assert outcome.evaluation_result is not None
    assert outcome.quality_gate_result is None

    with Session(get_engine()) as observer:
        assert (
            EvaluationQueryService(observer).find_quality_gate_result_by_evaluation_result(
                outcome.evaluation_result.id
            )
            is None
        )


def test_disabled_policy_mid_workflow_fails_quality_gate_technically(
    same_dataset_preprocessed_case: TrainedWorkflowCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "evaluate",
        lambda self, inp: EvaluationOutput(
            metrics={"accuracy": 0.96}, summary="ok", artifacts=(), output_metadata={}
        ),
    )
    factory = create_session_factory(get_engine())
    coord = ModelEvaluationCoordinator(factory, same_dataset_preprocessed_case.store)
    eval_outcome = coord.execute_evaluation(
        same_dataset_preprocessed_case.workflow.id, same_dataset_preprocessed_case.actor
    )
    assert isinstance(eval_outcome, EvaluationExecutionOutcome)
    assert eval_outcome.evaluation_result is not None

    admin = ActorContext(uuid.uuid4(), frozenset({Role.ADMIN}))
    with Session(get_engine()) as session, session.begin():
        QualityGatePolicyCommandService(session).disable_policy(
            same_dataset_preprocessed_case.workflow.quality_gate_policy_id, admin
        )

    gate_outcome = coord.execute_quality_gate(
        same_dataset_preprocessed_case.workflow.id, same_dataset_preprocessed_case.actor
    )
    assert gate_outcome.workflow.state is WorkflowState.FAILED
    assert gate_outcome.workflow.failure_reason is not None
    assert gate_outcome.workflow.failure_reason.stage == "QUALITY_GATE"
    assert gate_outcome.workflow.failure_reason.code is QualityGateFailureCode.POLICY_UNAVAILABLE
    assert gate_outcome.quality_gate_result is None


def test_pre_tx2_plugin_disable_blocks_evaluation_atomically(
    same_dataset_preprocessed_case: TrainedWorkflowCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = ActorContext(uuid.uuid4(), frozenset({Role.ADMIN}))

    def disable_before_tx2(cmd: PluginCapabilityVerificationInput) -> ResolvedCapability:
        with Session(get_engine()) as session, session.begin():
            PluginRegistryCommandService(session).disable_plugin(
                same_dataset_preprocessed_case.workflow.plugin_registration_id, admin
            )
        return verify_capability_snapshot(cmd)

    def forbidden_eval(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        raise AssertionError("Disabled plugin must never execute evaluate()")

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", forbidden_eval)
    coord = ModelEvaluationCoordinator(
        create_session_factory(get_engine()),
        same_dataset_preprocessed_case.store,
        capability_verifier=disable_before_tx2,
    )
    outcome = coord.execute_evaluation(
        same_dataset_preprocessed_case.workflow.id, same_dataset_preprocessed_case.actor
    )

    assert isinstance(outcome, EvaluationExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.evaluation_run is not None
    assert outcome.evaluation_run.status is EvaluationRunStatus.FAILED
    assert outcome.evaluation_run.started_at is None
    assert outcome.evaluation_run.error_info is not None
    assert outcome.evaluation_run.error_info.code is EvaluationFailureCode.PLUGIN_UNAVAILABLE
    assert outcome.evaluation_result is None


def test_concurrent_evaluation_race_and_db_constraints(
    same_dataset_preprocessed_case: TrainedWorkflowCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "evaluate",
        lambda self, inp: EvaluationOutput(
            metrics={"accuracy": 0.96}, summary="ok", artifacts=(), output_metadata={}
        ),
    )
    factory = create_session_factory(get_engine())
    barrier = Barrier(2)

    def run_once() -> QualityGateExecutionOutcome:
        barrier.wait(timeout=10)
        coord = ModelEvaluationCoordinator(factory, same_dataset_preprocessed_case.store)
        res = coord.execute_evaluation_and_gate(
            same_dataset_preprocessed_case.workflow.id, same_dataset_preprocessed_case.actor
        )
        assert isinstance(res, QualityGateExecutionOutcome)
        return res

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run_once), pool.submit(run_once)]
        outcomes: list[QualityGateExecutionOutcome] = []
        errors: list[Exception] = []
        for fut in futures:
            try:
                outcomes.append(fut.result())
            except Exception as exc:
                errors.append(exc)

    assert len(outcomes) == 1
    assert outcomes[0].evaluation_result is not None
    assert outcomes[0].quality_gate_result is not None
    assert len(errors) == 1
    assert isinstance(
        errors[0],
        (
            EvaluationAlreadyRecordedError,
            EvaluationInProgressError,
            EvaluationConflictError,
            SQLAlchemyError,
        ),
    )

    eval_result_id = outcomes[0].evaluation_result.id
    # Service-level duplicate QualityGateResult rejection.
    with pytest.raises(DuplicateQualityGateResultError):
        with Session(get_engine()) as dup_session, dup_session.begin():
            EvaluationCommandService(dup_session).evaluate_quality_gate(
                EvaluateQualityGateCommand(
                    evaluation_result_id=eval_result_id,
                    quality_gate_policy_id=same_dataset_preprocessed_case.workflow.quality_gate_policy_id,
                )
            )

    # DB-level RESTRICT FK prevents deleting EvaluationResult while QualityGateResult exists.
    with pytest.raises((IntegrityError, ProgrammingError)) as fk_exc:
        with Session(get_engine()) as fk_session, fk_session.begin():
            fk_session.execute(
                text("DELETE FROM evaluation_results WHERE id = :id"),
                {"id": eval_result_id},
            )
    assert "23503" in str(fk_exc.value)
