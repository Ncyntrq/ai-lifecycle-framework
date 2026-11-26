"""PostgreSQL integration tests for ModelLifecycle services and ModelTrainingCoordinator."""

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
    QualityGateCondition,
    TrainingInput,
    TrainingOutput,
)
from ai_lifecycle.evaluation import (
    QualityGatePolicyCommandService,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.models import QualityGatePolicy
from ai_lifecycle.infrastructure import LocalArtifactStore
from ai_lifecycle.infrastructure.database import create_session_factory
from ai_lifecycle.model_lifecycle import (
    DuplicateModelVersionError,
    ModelLifecycleCommandService,
    ModelLifecycleQueryService,
    ModelRegistrationFailureCode,
    RegisterModelVersionCommand,
    TrainingConflictError,
    TrainingFailureCode,
    TrainingRunStatus,
)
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
    LifecycleConfig,
    PreprocessingExecutionOutcome,
    SourcePreprocessingCoordinator,
    WorkflowCommandService,
    WorkflowQueryService,
    WorkflowSnapshot,
    WorkflowState,
)
from ai_lifecycle.workflow.errors import (
    TrainingAlreadyRecordedError,
    TrainingInProgressError,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.training import ModelTrainingCoordinator
from ai_lifecycle.workflow.training_contracts import (
    TrainingExecutionOutcome,
    TrainingInvalidConfigurationOutcome,
)
from ai_lifecycle_plugins.preprocessing_demo import LocalPreprocessingDemoPlugin


@dataclass(frozen=True)
class TrainingCase:
    actor: ActorContext
    workflow: WorkflowSnapshot
    dataset_id: uuid.UUID
    store: LocalArtifactStore


def _cleanup_training_case(
    workflow_id: uuid.UUID,
    dataset_id: uuid.UUID,
    policy_id: uuid.UUID,
    reg_id: uuid.UUID,
) -> None:
    with Session(get_engine()) as cleanup, cleanup.begin():
        run_ids = cleanup.scalars(
            select(TrainingRun.id).where(TrainingRun.workflow_id == workflow_id)
        ).all()
        if run_ids:
            cleanup.execute(delete(ModelVersion).where(ModelVersion.training_run_id.in_(run_ids)))
            cleanup.execute(delete(TrainingRun).where(TrainingRun.id.in_(run_ids)))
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


def _create_training_case(
    tmp_path: Path,
    *,
    preprocessing_config: dict[str, Any] | None,
) -> TrainingCase:
    store = LocalArtifactStore(tmp_path / "artifacts")
    source_key = f"datasets/{uuid.uuid4()}/v1/manifest.json"
    eval_key = f"datasets/{uuid.uuid4()}/v1/eval.json"
    source_desc = store.put(b'{"samples": 8, "split": "train"}', source_key)
    eval_desc = store.put(b'{"samples": 4, "split": "eval"}', eval_key)

    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER, Role.ADMIN}))
    artifact_ref = "python://ai_lifecycle_plugins.preprocessing_demo:plugin"
    meta = LocalPreprocessingDemoPlugin().metadata
    with Session(get_engine()) as session, session.begin():
        datasets = DatasetCommandService(session)
        dataset = datasets.register_dataset(
            RegisterDatasetCommand(name=f"train-int-{uuid.uuid4()}", description=""), actor
        )
        source = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref=source_desc.artifact_ref,
                content_identity="train-source-v1",
                metadata={"split": "train"},
            ),
            actor,
        )
        evaluation = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref=eval_desc.artifact_ref,
                content_identity="train-eval-v1",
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
                policy_key=f"train-policy-{uuid.uuid4()}",
                version="1.0",
                conditions=(
                    QualityGateCondition(
                        metric="accuracy",
                        operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                        threshold=0.9,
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
                    training_config={"epochs": 3, "lr": 0.05},
                    evaluation_config={"batch_size": 4},
                    preprocessing_config=preprocessing_config,
                ),
            ),
            actor,
        )
        started = wf_commands.start_workflow(created.id, actor)

    factory = create_session_factory(get_engine())
    validation = DomainValidationCoordinator(factory).execute_validation(started.id, actor)
    assert validation.validation_result is not None and validation.validation_result.valid is True
    return TrainingCase(
        actor=actor,
        workflow=validation.workflow,
        dataset_id=dataset.id,
        store=store,
    )


def _write_staged_model(inp: TrainingInput) -> TrainingOutput:
    target = inp.run_context["output_target"]
    assert isinstance(target, dict)
    local_path = Path(str(target["local_path"]))
    artifact_ref = str(target["artifact_ref"])
    payload = json.dumps(
        {
            "config": dict(inp.training_config),
            "effective_ref": (
                inp.prepared_data_ref.artifact_ref
                if inp.prepared_data_ref is not None
                else inp.dataset_ref.artifact_ref
                if inp.dataset_ref is not None
                else None
            ),
            "weights": [0.25, 0.75],
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_bytes(payload)
    digest = f"sha256:{hashlib.sha256(payload).hexdigest()}"
    return TrainingOutput(
        produced_model_artifact=ArtifactDescriptor(
            artifact_ref=artifact_ref,
            artifact_hash=digest,
            metadata={"byte_length": len(payload)},
        ),
        training_summary="Deterministic staged model trained.",
        training_metrics={"loss": 0.04, "train_accuracy": 0.97},
        output_metadata={"format": "weights-json-v1"},
    )


@pytest.fixture
def direct_training_case(tmp_path: Path) -> Iterator[TrainingCase]:
    case = _create_training_case(tmp_path, preprocessing_config=None)
    try:
        yield case
    finally:
        _cleanup_training_case(
            case.workflow.id,
            case.dataset_id,
            case.workflow.quality_gate_policy_id,
            case.workflow.plugin_registration_id,
        )


@pytest.fixture
def preprocessed_training_case(tmp_path: Path) -> Iterator[TrainingCase]:
    case = _create_training_case(tmp_path, preprocessing_config={"resize": [32, 32]})
    try:
        yield case
    finally:
        _cleanup_training_case(
            case.workflow.id,
            case.dataset_id,
            case.workflow.quality_gate_policy_id,
            case.workflow.plugin_registration_id,
        )


def test_training_without_preprocessing_seals_model_and_proves_zero_locks(
    direct_training_case: TrainingCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    sessions: list[Session] = []
    captured_inputs: list[TrainingInput] = []

    class TrackedSession(Session):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            sessions.append(self)

    def assert_no_db_locks() -> None:
        assert sessions and all(not s.in_transaction() for s in sessions)
        with Session(get_engine()) as observer, observer.begin():
            observer.execute(
                select(Workflow)
                .where(Workflow.id == direct_training_case.workflow.id)
                .with_for_update(nowait=True)
            )
            observer.execute(
                select(TrainingRun)
                .where(TrainingRun.workflow_id == direct_training_case.workflow.id)
                .with_for_update(nowait=True)
            )

    def wrapped_verifier(cmd: PluginCapabilityVerificationInput) -> ResolvedCapability:
        assert_no_db_locks()
        return verify_capability_snapshot(cmd)

    def wrapped_train(self: LocalPreprocessingDemoPlugin, inp: TrainingInput) -> TrainingOutput:
        assert_no_db_locks()
        captured_inputs.append(inp)
        return _write_staged_model(inp)

    real_put = LocalArtifactStore.put

    def wrapped_put(
        self: LocalArtifactStore,
        source: Any,
        logical_key: str,
        *,
        metadata: Any = None,
    ) -> ArtifactDescriptor:
        if logical_key.startswith("models/"):
            assert_no_db_locks()
        return real_put(self, source, logical_key, metadata=metadata)

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "train", wrapped_train)
    monkeypatch.setattr(LocalArtifactStore, "put", wrapped_put)

    factory = sessionmaker(get_engine(), class_=TrackedSession, expire_on_commit=False)
    coord = ModelTrainingCoordinator(
        factory, direct_training_case.store, capability_verifier=wrapped_verifier
    )
    outcome = coord.execute_training(direct_training_case.workflow.id, direct_training_case.actor)

    assert isinstance(outcome, TrainingExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS
    assert outcome.workflow.failure_reason is None
    assert outcome.training_run is not None
    assert outcome.training_run.status is TrainingRunStatus.SUCCEEDED
    assert outcome.training_run.prepared_data_artifact_id is None
    assert outcome.model_version is not None
    assert outcome.model_version.training_run_id == outcome.training_run.id
    assert outcome.model_version.model_artifact_ref.startswith(
        f"local://models/{direct_training_case.workflow.id}/{outcome.training_run.id}/"
    )
    assert direct_training_case.store.verify(
        outcome.model_version.model_artifact_ref,
        outcome.model_version.model_artifact_hash,
    )
    assert len(captured_inputs) == 1
    assert captured_inputs[0].dataset_ref is not None
    assert captured_inputs[0].prepared_data_ref is None


def test_training_with_succeeded_preprocessing_uses_prepared_data_artifact(
    preprocessed_training_case: TrainingCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    factory = create_session_factory(get_engine())
    prep_outcome = SourcePreprocessingCoordinator(
        factory, preprocessed_training_case.store
    ).execute_preprocessing_if_required(
        preprocessed_training_case.workflow.id, preprocessed_training_case.actor
    )
    assert isinstance(prep_outcome, PreprocessingExecutionOutcome)
    assert prep_outcome.artifact is not None

    captured_inputs: list[TrainingInput] = []

    def wrapped_train(self: LocalPreprocessingDemoPlugin, inp: TrainingInput) -> TrainingOutput:
        captured_inputs.append(inp)
        return _write_staged_model(inp)

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "train", wrapped_train)
    outcome = ModelTrainingCoordinator(factory, preprocessed_training_case.store).execute_training(
        preprocessed_training_case.workflow.id, preprocessed_training_case.actor
    )

    assert isinstance(outcome, TrainingExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS
    assert outcome.training_run is not None
    assert outcome.training_run.status is TrainingRunStatus.SUCCEEDED
    assert outcome.training_run.prepared_data_artifact_id == prep_outcome.artifact.id
    assert outcome.model_version is not None
    assert len(captured_inputs) == 1
    assert captured_inputs[0].dataset_ref is None
    assert captured_inputs[0].prepared_data_ref is not None
    assert captured_inputs[0].prepared_data_ref.artifact_ref == prep_outcome.artifact.artifact_ref


def test_failed_training_creates_zero_model_versions_and_fails_workflow(
    direct_training_case: TrainingCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failing_train(self: LocalPreprocessingDemoPlugin, inp: TrainingInput) -> TrainingOutput:
        raise RuntimeError("deterministic training failure")

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "train", failing_train)
    coord = ModelTrainingCoordinator(
        create_session_factory(get_engine()), direct_training_case.store
    )
    outcome = coord.execute_training(direct_training_case.workflow.id, direct_training_case.actor)

    assert isinstance(outcome, TrainingExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.stage == "TRAINING"
    assert outcome.workflow.failure_reason.code is TrainingFailureCode.EXECUTION_FAILED
    assert outcome.training_run is not None
    assert outcome.training_run.status is TrainingRunStatus.FAILED
    assert outcome.model_version is None

    with Session(get_engine()) as observer:
        queries = ModelLifecycleQueryService(observer)
        persisted_run = queries.find_training_run_by_workflow(direct_training_case.workflow.id)
        assert persisted_run is not None and persisted_run.status is TrainingRunStatus.FAILED
        assert queries.find_model_version_by_training_run(persisted_run.id) is None


def test_post_training_publication_failure_preserves_succeeded_run_with_zero_model_versions(
    direct_training_case: TrainingCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing_file_train(
        self: LocalPreprocessingDemoPlugin, inp: TrainingInput
    ) -> TrainingOutput:
        target = inp.run_context["output_target"]
        assert isinstance(target, dict)
        # Deliberately omit writing local_path so post-Tx3 model sealing fails closed.
        return TrainingOutput(
            produced_model_artifact=ArtifactDescriptor(
                artifact_ref=str(target["artifact_ref"]),
                artifact_hash="sha256:" + "9" * 64,
                metadata={"missing": True},
            ),
            training_summary="Training succeeded before model sealing failed.",
            training_metrics={"loss": 0.1},
            output_metadata={"missing_file": True},
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "train", missing_file_train)
    coord = ModelTrainingCoordinator(
        create_session_factory(get_engine()), direct_training_case.store
    )
    outcome = coord.execute_training(direct_training_case.workflow.id, direct_training_case.actor)

    assert isinstance(outcome, TrainingExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.stage == "MODEL_REGISTRATION"
    assert outcome.workflow.failure_reason.code is ModelRegistrationFailureCode.ARTIFACT_INVALID
    assert outcome.training_run is not None
    assert outcome.training_run.status is TrainingRunStatus.SUCCEEDED
    assert outcome.model_version is None

    with Session(get_engine()) as observer:
        queries = ModelLifecycleQueryService(observer)
        persisted_run = queries.find_training_run_by_workflow(direct_training_case.workflow.id)
        assert persisted_run is not None and persisted_run.status is TrainingRunStatus.SUCCEEDED
        assert queries.find_model_version_by_training_run(persisted_run.id) is None


def test_pre_tx2_plugin_disable_blocks_training_atomically(
    direct_training_case: TrainingCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    admin = ActorContext(uuid.uuid4(), frozenset({Role.ADMIN}))

    def disable_before_tx2(cmd: PluginCapabilityVerificationInput) -> ResolvedCapability:
        with Session(get_engine()) as session, session.begin():
            PluginRegistryCommandService(session).disable_plugin(
                direct_training_case.workflow.plugin_registration_id, admin
            )
        return verify_capability_snapshot(cmd)

    def forbidden_train(self: LocalPreprocessingDemoPlugin, inp: TrainingInput) -> TrainingOutput:
        raise AssertionError("Disabled plugin must never execute train()")

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "train", forbidden_train)
    coord = ModelTrainingCoordinator(
        create_session_factory(get_engine()),
        direct_training_case.store,
        capability_verifier=disable_before_tx2,
    )
    outcome = coord.execute_training(direct_training_case.workflow.id, direct_training_case.actor)

    assert isinstance(outcome, TrainingExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.training_run is not None
    assert outcome.training_run.status is TrainingRunStatus.FAILED
    assert outcome.training_run.started_at is None
    assert outcome.training_run.error_info is not None
    assert outcome.training_run.error_info.code is TrainingFailureCode.PLUGIN_UNAVAILABLE
    assert outcome.model_version is None


def test_concurrent_training_race_and_db_constraints(
    direct_training_case: TrainingCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "train",
        lambda self, inp: _write_staged_model(inp),
    )
    factory = create_session_factory(get_engine())
    barrier = Barrier(2)

    def run_once() -> TrainingExecutionOutcome:
        barrier.wait(timeout=10)
        coord = ModelTrainingCoordinator(factory, direct_training_case.store)
        res = coord.execute_training(direct_training_case.workflow.id, direct_training_case.actor)
        assert isinstance(res, TrainingExecutionOutcome)
        return res

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run_once), pool.submit(run_once)]
        outcomes: list[TrainingExecutionOutcome] = []
        errors: list[Exception] = []
        for fut in futures:
            try:
                outcomes.append(fut.result())
            except Exception as exc:
                errors.append(exc)

    assert len(outcomes) == 1
    assert outcomes[0].training_run is not None
    assert outcomes[0].model_version is not None
    assert len(errors) == 1
    assert isinstance(
        errors[0],
        (
            TrainingAlreadyRecordedError,
            TrainingInProgressError,
            TrainingConflictError,
            SQLAlchemyError,
        ),
    )

    run_id = outcomes[0].training_run.id
    # Service-level duplicate ModelVersion rejection.
    with pytest.raises(DuplicateModelVersionError):
        with Session(get_engine()) as dup_session, dup_session.begin():
            ModelLifecycleCommandService(dup_session).register_model_version(
                RegisterModelVersionCommand(
                    training_run_id=run_id,
                    model_artifact_ref=(
                        f"local://models/{direct_training_case.workflow.id}/"
                        f"{run_id}/{uuid.uuid4()}/model.bin"
                    ),
                    model_artifact_hash="sha256:" + "d" * 64,
                )
            )

    # DB-level RESTRICT FK prevents deleting TrainingRun while ModelVersion references it.
    with pytest.raises((IntegrityError, ProgrammingError)) as fk_exc:
        with Session(get_engine()) as fk_session, fk_session.begin():
            fk_session.execute(
                text("DELETE FROM training_runs WHERE id = :id"),
                {"id": run_id},
            )
    assert "23503" in str(fk_exc.value)


def test_malformed_historical_config_returns_r1_option2_training_outcome(
    direct_training_case: TrainingCase,
) -> None:
    with Session(get_engine()) as session, session.begin():
        session.execute(
            text(
                "UPDATE workflows SET lifecycle_config = '{\"legacy\": true}'::jsonb WHERE id = :id"
            ),
            {"id": direct_training_case.workflow.id},
        )

    coord = ModelTrainingCoordinator(
        create_session_factory(get_engine()), direct_training_case.store
    )
    outcome = coord.execute_training(direct_training_case.workflow.id, direct_training_case.actor)
    assert isinstance(outcome, TrainingInvalidConfigurationOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.stage == "TRAINING"
    assert outcome.workflow.failure_reason.code is TrainingFailureCode.CONTEXT_INVALID

    with Session(get_engine()) as observer:
        assert (
            ModelLifecycleQueryService(observer).find_training_run_by_workflow(
                direct_training_case.workflow.id
            )
            is None
        )
        assert (
            WorkflowQueryService(observer).require_workflow(direct_training_case.workflow.id).state
            is WorkflowState.FAILED
        )
