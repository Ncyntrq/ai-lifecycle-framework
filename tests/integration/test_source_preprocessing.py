"""PostgreSQL integration tests for SourcePreprocessingCoordinator and LocalArtifactStore."""

import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Barrier
from typing import Any

import pytest
from database_target_guard import get_test_engine as get_engine
from sqlalchemy import delete, event, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.dataset import PreprocessingFailureCode, PreprocessingStatus
from ai_lifecycle.dataset.errors import PreprocessingConflictError
from ai_lifecycle.dataset.models import (
    Dataset,
    DatasetVersion,
    PreparedDataArtifact,
    PreprocessingOperation,
)
from ai_lifecycle.dataset.schemas import CreateDatasetVersionCommand, RegisterDatasetCommand
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService
from ai_lifecycle.domain_contract import (
    ComparisonOperator,
    QualityGateCondition,
)
from ai_lifecycle.evaluation import (
    QualityGatePolicyCommandService,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.models import QualityGatePolicy
from ai_lifecycle.infrastructure import LocalArtifactStore
from ai_lifecycle.infrastructure.database import create_session_factory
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
    PreprocessingAlreadyRecordedError,
    PreprocessingExecutionOutcome,
    PreprocessingInvalidConfigurationOutcome,
    SourcePreprocessingCoordinator,
    WorkflowCommandService,
    WorkflowQueryService,
    WorkflowSnapshot,
    WorkflowState,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle_plugins.preprocessing_demo import LocalPreprocessingDemoPlugin


@dataclass(frozen=True)
class PreprocessingCase:
    actor: ActorContext
    workflow: WorkflowSnapshot
    dataset_id: uuid.UUID


def _cleanup_case(
    workflow_id: uuid.UUID, dataset_id: uuid.UUID, policy_id: uuid.UUID, reg_id: uuid.UUID
) -> None:
    with Session(get_engine()) as cleanup, cleanup.begin():
        operation_ids = cleanup.scalars(
            select(PreprocessingOperation.id).where(
                PreprocessingOperation.workflow_id == workflow_id
            )
        ).all()
        if operation_ids:
            cleanup.execute(
                delete(PreparedDataArtifact).where(
                    PreparedDataArtifact.preprocessing_operation_id.in_(operation_ids)
                )
            )
            cleanup.execute(
                delete(PreprocessingOperation).where(PreprocessingOperation.id.in_(operation_ids))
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


def _create_started_validated_workflow(
    *, preprocessing_config: dict[str, Any] | None
) -> PreprocessingCase:
    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER, Role.ADMIN}))
    artifact_ref = "python://ai_lifecycle_plugins.preprocessing_demo:plugin"
    meta = LocalPreprocessingDemoPlugin().metadata
    with Session(get_engine()) as session, session.begin():
        datasets = DatasetCommandService(session)
        dataset = datasets.register_dataset(
            RegisterDatasetCommand(name=f"prep-int-{uuid.uuid4()}", description=""), actor
        )
        source = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref="local://datasets/demo/v1/manifest.json",
                content_identity="source-identity-v1",
                metadata={"split": "train"},
            ),
            actor,
        )
        evaluation = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref="local://datasets/demo/v1/eval.json",
                content_identity="eval-identity-v1",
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
                policy_key=f"prep-policy-{uuid.uuid4()}",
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
                    validation_config={},
                    training_config={},
                    evaluation_config={},
                    preprocessing_config=preprocessing_config,
                ),
            ),
            actor,
        )
        started = wf_commands.start_workflow(created.id, actor)
    validation = DomainValidationCoordinator(
        create_session_factory(get_engine())
    ).execute_validation(started.id, actor)
    assert validation.validation_result is not None and validation.validation_result.valid is True
    return PreprocessingCase(actor=actor, workflow=validation.workflow, dataset_id=dataset.id)


@pytest.fixture
def enabled_case() -> Iterator[PreprocessingCase]:
    case = _create_started_validated_workflow(preprocessing_config={"resize": [64, 64]})
    try:
        yield case
    finally:
        _cleanup_case(
            case.workflow.id,
            case.dataset_id,
            case.workflow.quality_gate_policy_id,
            case.workflow.plugin_registration_id,
        )


@pytest.fixture
def disabled_case() -> Iterator[PreprocessingCase]:
    case = _create_started_validated_workflow(preprocessing_config=None)
    try:
        yield case
    finally:
        _cleanup_case(
            case.workflow.id,
            case.dataset_id,
            case.workflow.quality_gate_policy_id,
            case.workflow.plugin_registration_id,
        )


def test_disabled_preprocessing_noop_in_postgres(
    disabled_case: PreprocessingCase, tmp_path: Path
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    coord = SourcePreprocessingCoordinator(create_session_factory(get_engine()), store)
    outcome = coord.execute_preprocessing_if_required(
        disabled_case.workflow.id, disabled_case.actor
    )
    assert isinstance(outcome, PreprocessingExecutionOutcome)
    assert outcome.preprocessing_required is False
    assert outcome.operation is None
    assert outcome.artifact is None
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS

    with Session(get_engine()) as observer:
        assert (
            DatasetQueryService(observer).find_preprocessing_operation_by_workflow(
                disabled_case.workflow.id
            )
            is None
        )


def test_enabled_preprocessing_happy_path_with_nowait_lock_proof(
    enabled_case: PreprocessingCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    sessions: list[Session] = []

    class TrackedSession(Session):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            sessions.append(self)

    def assert_no_locks(stage_label: str) -> None:
        assert sessions and all(not s.in_transaction() for s in sessions)
        with Session(get_engine()) as observer, observer.begin():
            observer.execute(
                select(Workflow)
                .where(Workflow.id == enabled_case.workflow.id)
                .with_for_update(nowait=True)
            )
            observer.execute(
                select(PreprocessingOperation)
                .where(PreprocessingOperation.workflow_id == enabled_case.workflow.id)
                .with_for_update(nowait=True)
            )

    def wrapped_verifier(cmd: PluginCapabilityVerificationInput) -> ResolvedCapability:
        assert_no_locks("verify")
        return verify_capability_snapshot(cmd)

    real_preprocess = LocalPreprocessingDemoPlugin.preprocess

    def wrapped_preprocess(self: LocalPreprocessingDemoPlugin, inp: Any) -> Any:
        assert_no_locks("preprocess")
        return real_preprocess(self, inp)

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "preprocess", wrapped_preprocess)
    factory = sessionmaker(get_engine(), class_=TrackedSession, expire_on_commit=False)
    coord = SourcePreprocessingCoordinator(factory, store, capability_verifier=wrapped_verifier)

    outcome = coord.execute_preprocessing_if_required(enabled_case.workflow.id, enabled_case.actor)
    assert isinstance(outcome, PreprocessingExecutionOutcome)
    assert outcome.preprocessing_required is True
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS
    assert outcome.operation is not None
    assert outcome.operation.status is PreprocessingStatus.SUCCEEDED
    assert outcome.artifact is not None
    assert store.verify(outcome.artifact.artifact_ref, outcome.artifact.artifact_hash) is True


def test_malformed_historical_config_returns_r1_option2_in_postgres(
    enabled_case: PreprocessingCase, tmp_path: Path
) -> None:
    # Simulate legacy malformed JSON persisted before strict config validation.
    with Session(get_engine()) as session, session.begin():
        session.execute(
            text(
                "UPDATE workflows SET lifecycle_config = '{\"legacy\": true}'::jsonb WHERE id = :id"
            ),
            {"id": enabled_case.workflow.id},
        )

    store = LocalArtifactStore(tmp_path / "artifacts")
    coord = SourcePreprocessingCoordinator(create_session_factory(get_engine()), store)
    outcome = coord.execute_preprocessing_if_required(enabled_case.workflow.id, enabled_case.actor)
    assert isinstance(outcome, PreprocessingInvalidConfigurationOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.stage == "PREPROCESSING"
    assert outcome.workflow.failure_reason.code is PreprocessingFailureCode.CONTEXT_INVALID

    with Session(get_engine()) as observer:
        assert (
            DatasetQueryService(observer).find_preprocessing_operation_by_workflow(
                enabled_case.workflow.id
            )
            is None
        )
        assert (
            WorkflowQueryService(observer).require_workflow(enabled_case.workflow.id).state
            is WorkflowState.FAILED
        )


def test_concurrent_invocation_race_admits_single_runner(
    enabled_case: PreprocessingCase, tmp_path: Path
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    factory = create_session_factory(get_engine())
    barrier = Barrier(2)

    def run_once() -> PreprocessingExecutionOutcome:
        barrier.wait(timeout=10)
        coord = SourcePreprocessingCoordinator(factory, store)
        result = coord.execute_preprocessing_if_required(
            enabled_case.workflow.id, enabled_case.actor
        )
        assert isinstance(result, PreprocessingExecutionOutcome)
        return result

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run_once), pool.submit(run_once)]
        outcomes: list[PreprocessingExecutionOutcome] = []
        errors: list[Exception] = []
        for fut in futures:
            try:
                outcomes.append(fut.result())
            except Exception as exc:
                errors.append(exc)

    assert len(outcomes) == 1
    assert outcomes[0].operation is not None
    assert outcomes[0].operation.status is PreprocessingStatus.SUCCEEDED
    assert len(errors) == 1
    assert isinstance(
        errors[0],
        (PreprocessingAlreadyRecordedError, PreprocessingConflictError, SQLAlchemyError),
    )


def test_pre_admission_disable_blocks_execution_atomically(
    enabled_case: PreprocessingCase, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    admin = ActorContext(uuid.uuid4(), frozenset({Role.ADMIN}))

    def disable_before_tx2(cmd: PluginCapabilityVerificationInput) -> ResolvedCapability:
        with Session(get_engine()) as session, session.begin():
            PluginRegistryCommandService(session).disable_plugin(
                enabled_case.workflow.plugin_registration_id, admin
            )
        return verify_capability_snapshot(cmd)

    def forbidden_preprocess(self: LocalPreprocessingDemoPlugin, inp: Any) -> Any:
        raise AssertionError("Disabled plugin must never execute preprocess()")

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "preprocess", forbidden_preprocess)
    coord = SourcePreprocessingCoordinator(
        create_session_factory(get_engine()), store, capability_verifier=disable_before_tx2
    )
    outcome = coord.execute_preprocessing_if_required(enabled_case.workflow.id, enabled_case.actor)
    assert isinstance(outcome, PreprocessingExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.operation is not None
    assert outcome.operation.status is PreprocessingStatus.FAILED
    assert outcome.operation.started_at is None
    assert outcome.operation.error_info is not None
    assert outcome.operation.error_info.code is PreprocessingFailureCode.PLUGIN_UNAVAILABLE


def test_tx3_rollback_retains_published_orphan_without_official_artifact(
    enabled_case: PreprocessingCase, tmp_path: Path
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    base_factory = create_session_factory(get_engine())
    commit_counter = 0

    class FailingCommitSession(Session):
        pass

    def fail_third_commit(session: Session) -> None:
        nonlocal commit_counter
        commit_counter += 1
        if commit_counter == 3:
            raise SQLAlchemyError("simulated tx3 commit failure")

    event.listen(FailingCommitSession, "before_commit", fail_third_commit)
    try:
        failing_factory = sessionmaker(
            get_engine(), class_=FailingCommitSession, expire_on_commit=False
        )
        coord = SourcePreprocessingCoordinator(failing_factory, store)
        with pytest.raises(SQLAlchemyError, match="simulated tx3 commit failure"):
            coord.execute_preprocessing_if_required(enabled_case.workflow.id, enabled_case.actor)
    finally:
        event.remove(FailingCommitSession, "before_commit", fail_third_commit)

    with base_factory() as observer:
        op = DatasetQueryService(observer).find_preprocessing_operation_by_workflow(
            enabled_case.workflow.id
        )
        assert op is not None and op.status is PreprocessingStatus.RUNNING
        assert DatasetQueryService(observer).find_prepared_data_artifact_by_operation(op.id) is None
    published_files = list(
        (store.root / "prepared" / str(enabled_case.workflow.id)).rglob("artifact.bin")
    )
    assert len(published_files) == 1
