import copy
import uuid
from collections.abc import Callable
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, AuthorizationError, Role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.dataset import (
    CompletePreprocessingCommand,
    CreatePreprocessingOperationCommand,
    FailPreprocessingCommand,
    MarkPreprocessingRunningCommand,
    PreparedDataArtifactSnapshot,
    PreprocessingCompletion,
    PreprocessingErrorInfo,
    PreprocessingFailureCode,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
)
from ai_lifecycle.dataset.errors import (
    DatasetVersionNotFoundError,
    PreprocessingConflictError,
)
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    PluginCapability,
    PreprocessingInput,
    PreprocessingOutput,
)
from ai_lifecycle.infrastructure import (
    ArtifactCollisionError,
    ArtifactStorageIOError,
    LocalArtifactStore,
)
from ai_lifecycle.plugin_management import (
    PluginRegistrationSnapshot,
    ResolvedCapability,
    verify_capability_snapshot,
)
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.errors import (
    PluginArtifactIntegrityError,
    PluginRegistrationNotFoundError,
)
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.workflow import (
    PreprocessingAlreadyRecordedError,
    PreprocessingContextChangedError,
    PreprocessingExecutionOutcome,
    PreprocessingInvalidConfigurationOutcome,
    PreprocessingNotAllowedError,
    SourcePreprocessingCoordinator,
    WorkflowFailureReason,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
    WorkflowSnapshot,
    WorkflowState,
)
from ai_lifecycle.workflow import preprocessing as preprocessing_module
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle_plugins.preprocessing_demo import LocalPreprocessingDemoPlugin


def _clone_workflow(row: Workflow) -> Workflow:
    return Workflow(
        id=row.id,
        source_dataset_version_id=row.source_dataset_version_id,
        evaluation_dataset_version_id=row.evaluation_dataset_version_id,
        plugin_registration_id=row.plugin_registration_id,
        quality_gate_policy_id=row.quality_gate_policy_id,
        lifecycle_config=copy.deepcopy(row.lifecycle_config),
        initiated_by=row.initiated_by,
        state=row.state,
        created_at=row.created_at,
        started_at=row.started_at,
        completed_at=row.completed_at,
        failure_reason=copy.deepcopy(row.failure_reason),
        metadata_=copy.deepcopy(row.metadata_),
    )


def _clone_validation(row: ValidationResult) -> ValidationResult:
    return ValidationResult(
        id=row.id,
        workflow_id=row.workflow_id,
        valid=row.valid,
        violations=list(row.violations),
        warnings=list(row.warnings),
        summary=row.summary,
        created_at=row.created_at,
        metadata_=copy.deepcopy(row.metadata_),
    )


class InMemoryState:
    def __init__(self) -> None:
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.validations: dict[uuid.UUID, ValidationResult] = {}
        self.dataset_versions: dict[uuid.UUID, DatasetVersionSnapshot] = {}
        self.registrations: dict[uuid.UUID, PluginRegistrationSnapshot] = {}
        self.operations: dict[uuid.UUID, PreprocessingOperationSnapshot] = {}
        self.artifacts: dict[uuid.UUID, PreparedDataArtifactSnapshot] = {}
        self.audit_events: list[Any] = []
        self.active_sessions = 0
        self.tx_count = 0
        self.lock_events: list[tuple[int, str]] = []
        self.on_commit: Callable[[int], None] | None = None
        self.after_commit: Callable[[int], None] | None = None


class FakeSession:
    def __init__(self, state: InMemoryState) -> None:
        self.state = state
        self.tx_index = 0
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.validations: dict[uuid.UUID, ValidationResult] = {}
        self.operations: dict[uuid.UUID, PreprocessingOperationSnapshot] = {}
        self.artifacts: dict[uuid.UUID, PreparedDataArtifactSnapshot] = {}
        self.audit_events: list[Any] = []

    def __enter__(self) -> "FakeSession":
        self.state.active_sessions += 1
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.state.active_sessions -= 1

    @contextmanager
    def begin(self) -> Any:
        self.state.tx_count += 1
        self.tx_index = self.state.tx_count
        self.workflows = {k: _clone_workflow(v) for k, v in self.state.workflows.items()}
        self.validations = {k: _clone_validation(v) for k, v in self.state.validations.items()}
        self.operations = dict(self.state.operations)
        self.artifacts = dict(self.state.artifacts)
        self.audit_events = list(self.state.audit_events)
        try:
            yield self
            if self.state.on_commit is not None:
                self.state.on_commit(self.tx_index)
        except BaseException:
            # Rollback discards staged mutations cleanly.
            raise
        self.state.workflows = self.workflows
        self.state.validations = self.validations
        self.state.operations = self.operations
        self.state.artifacts = self.artifacts
        self.state.audit_events = self.audit_events
        if self.state.after_commit is not None:
            self.state.after_commit(self.tx_index)

    def flush(self) -> None:
        return None


def _install_fakes(monkeypatch: pytest.MonkeyPatch, state: InMemoryState) -> None:
    class FakeWorkflowRepo:
        def __init__(self, session: FakeSession) -> None:
            self._s = session

        def get_for_update(self, workflow_id: uuid.UUID) -> Workflow | None:
            self._s.state.lock_events.append((self._s.tx_index, "workflow"))
            return self._s.workflows.get(workflow_id)

    class FakeValidationRepo:
        def __init__(self, session: FakeSession) -> None:
            self._s = session

        def find_by_workflow(self, workflow_id: uuid.UUID) -> ValidationResult | None:
            return self._s.validations.get(workflow_id)

    class FakeDatasetQuery:
        def __init__(self, session: FakeSession) -> None:
            self._s = session

        def find_preprocessing_operation_by_workflow(
            self, workflow_id: uuid.UUID
        ) -> PreprocessingOperationSnapshot | None:
            for op in self._s.operations.values():
                if op.workflow_id == workflow_id:
                    return op
            return None

        def get_dataset_version(
            self, dataset_version_id: uuid.UUID
        ) -> DatasetVersionSnapshot | None:
            return self._s.state.dataset_versions.get(dataset_version_id)

        def require_dataset_version(self, dataset_version_id: uuid.UUID) -> DatasetVersionSnapshot:
            dv = self.get_dataset_version(dataset_version_id)
            if dv is None:
                raise DatasetVersionNotFoundError(dataset_version_id)
            return dv

    class FakeDatasetCommand:
        def __init__(self, session: FakeSession) -> None:
            self._s = session

        def create_preprocessing_operation(
            self, command: CreatePreprocessingOperationCommand
        ) -> PreprocessingOperationSnapshot:
            command = CreatePreprocessingOperationCommand.model_validate(command)
            for op in self._s.operations.values():
                if op.workflow_id == command.workflow_id:
                    raise PreprocessingConflictError("Duplicate operation")
            op = PreprocessingOperationSnapshot(
                id=uuid.uuid4(),
                workflow_id=command.workflow_id,
                source_dataset_version_id=command.source_dataset_version_id,
                plugin_registration_id=command.plugin_registration_id,
                preprocessing_config=json_object_value(command.preprocessing_config),
                metadata=json_object_value(command.metadata),
                status=PreprocessingStatus.CREATED,
                started_at=None,
                completed_at=None,
                error_info=None,
            )
            self._s.operations[op.id] = op
            return op

        def fail_preprocessing(
            self, command: FailPreprocessingCommand
        ) -> PreprocessingOperationSnapshot:
            self._s.state.lock_events.append((self._s.tx_index, "operation"))
            op = self._s.operations.get(command.preprocessing_operation_id)
            assert op is not None
            updated = op.model_copy(
                update={
                    "status": PreprocessingStatus.FAILED,
                    "completed_at": datetime.now(UTC),
                    "error_info": command.error_info,
                }
            )
            PreprocessingOperationSnapshot.model_validate(updated)
            self._s.operations[op.id] = updated
            return updated

        def mark_preprocessing_running(
            self, command: MarkPreprocessingRunningCommand
        ) -> PreprocessingOperationSnapshot:
            self._s.state.lock_events.append((self._s.tx_index, "operation"))
            op = self._s.operations.get(command.preprocessing_operation_id)
            assert op is not None
            if op.status is not PreprocessingStatus.CREATED:
                raise PreprocessingConflictError("Not CREATED")
            updated = op.model_copy(
                update={
                    "status": PreprocessingStatus.RUNNING,
                    "started_at": datetime.now(UTC),
                }
            )
            self._s.operations[op.id] = updated
            return updated

        def complete_preprocessing(
            self, command: CompletePreprocessingCommand
        ) -> PreprocessingCompletion:
            self._s.state.lock_events.append((self._s.tx_index, "operation"))
            op = self._s.operations.get(command.preprocessing_operation_id)
            assert op is not None
            if op.status is not PreprocessingStatus.RUNNING:
                raise PreprocessingConflictError("Not RUNNING")
            now = datetime.now(UTC)
            meta = dict(op.metadata)
            meta["completion"] = command.completion.model_dump(mode="json")
            updated = op.model_copy(
                update={
                    "status": PreprocessingStatus.SUCCEEDED,
                    "completed_at": now,
                    "metadata": meta,
                    "preprocessing_summary": command.completion.preprocessing_summary,
                    "applied_config": command.completion.applied_config,
                    "output_metadata": command.completion.output_metadata,
                }
            )
            artifact = PreparedDataArtifactSnapshot(
                id=uuid.uuid4(),
                preprocessing_operation_id=op.id,
                artifact_ref=command.prepared_data_ref.artifact_ref,
                artifact_hash=command.prepared_data_ref.artifact_hash,
                created_at=now,
                metadata=dict(command.prepared_data_ref.metadata),
            )
            completion = PreprocessingCompletion(operation=updated, prepared_data_artifact=artifact)
            self._s.operations[op.id] = updated
            self._s.artifacts[op.id] = artifact
            return completion

    class FakePluginQuery:
        def __init__(self, session: FakeSession) -> None:
            self._s = session

        def get_registration(
            self, plugin_registration_id: uuid.UUID
        ) -> PluginRegistrationSnapshot | None:
            return self._s.state.registrations.get(plugin_registration_id)

        def require_registration(
            self, plugin_registration_id: uuid.UUID
        ) -> PluginRegistrationSnapshot:
            reg = self.get_registration(plugin_registration_id)
            if reg is None:
                raise PluginRegistrationNotFoundError(plugin_registration_id)
            return reg

    class FakeAuditCommand:
        def __init__(self, session: FakeSession) -> None:
            self._s = session

        def record_event(self, command: Any) -> Any:
            self._s.audit_events.append(command)
            return command

    monkeypatch.setattr(preprocessing_module, "WorkflowRepository", FakeWorkflowRepo)
    monkeypatch.setattr(preprocessing_module, "ValidationResultRepository", FakeValidationRepo)
    monkeypatch.setattr(preprocessing_module, "DatasetQueryService", FakeDatasetQuery)
    monkeypatch.setattr(preprocessing_module, "DatasetCommandService", FakeDatasetCommand)
    monkeypatch.setattr(preprocessing_module, "PluginRegistryQueryService", FakePluginQuery)
    monkeypatch.setattr(preprocessing_module, "AuditCommandService", FakeAuditCommand)


def _seed_valid_state(
    *,
    preprocessing_config: dict[str, Any] | None = None,
    raw_lifecycle_config: Any = None,
    valid_validation: bool = True,
    with_validation: bool = True,
    workflow_state: WorkflowState = WorkflowState.IN_PROGRESS,
    source_manifest: str = "local://datasets/ds1/v1/manifest.json",
    plugin_status: PluginStatus = PluginStatus.ACTIVE,
) -> tuple[InMemoryState, ActorContext, uuid.UUID]:
    state = InMemoryState()
    actor = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    now = datetime.now(UTC)

    dataset_id = uuid.uuid4()
    source_id = uuid.uuid4()
    eval_id = uuid.uuid4()
    plugin_reg_id = uuid.uuid4()
    policy_id = uuid.uuid4()
    workflow_id = uuid.uuid4()

    artifact_ref = "python://ai_lifecycle_plugins.preprocessing_demo:plugin"
    artifact_hash = LocalPluginArtifactHasher().hash_reference(artifact_ref)

    state.dataset_versions[source_id] = DatasetVersionSnapshot(
        id=source_id,
        dataset_id=dataset_id,
        version=1,
        manifest_ref=source_manifest,
        content_identity="src-id",
        created_at=now,
        created_by=actor.actor_id,
        metadata={"split": "train"},
    )
    state.registrations[plugin_reg_id] = PluginRegistrationSnapshot(
        id=plugin_reg_id,
        plugin_id="local-preprocessing-demo",
        version="1.0.0",
        name="Deterministic Local Preprocessing Demo Plugin",
        domain_type="test-local",
        capabilities=frozenset(
            {
                PluginCapability.VALIDATION,
                PluginCapability.PREPROCESSING,
                PluginCapability.TRAINING,
                PluginCapability.EVALUATION,
                PluginCapability.QUALITY_GATE_POLICY,
            }
        ),
        artifact_ref=artifact_ref,
        artifact_hash=artifact_hash,
        registration_metadata={"demo": True},
        validation_status=PluginValidationStatus.VALID,
        status=plugin_status,
        registered_at=now,
        registered_by=actor.actor_id,
    )

    lc_config = (
        raw_lifecycle_config
        if raw_lifecycle_config is not None
        else {
            "validation_config": {},
            "training_config": {},
            "evaluation_config": {},
            "preprocessing_config": preprocessing_config,
        }
    )
    state.workflows[workflow_id] = Workflow(
        id=workflow_id,
        source_dataset_version_id=source_id,
        evaluation_dataset_version_id=eval_id,
        plugin_registration_id=plugin_reg_id,
        quality_gate_policy_id=policy_id,
        lifecycle_config=lc_config,
        initiated_by=actor.actor_id,
        state=workflow_state,
        created_at=now,
        started_at=now if workflow_state is WorkflowState.IN_PROGRESS else None,
        completed_at=None,
        failure_reason=None,
        metadata_={"tag": "demo"},
    )
    if with_validation:
        state.validations[workflow_id] = ValidationResult(
            id=uuid.uuid4(),
            workflow_id=workflow_id,
            valid=valid_validation,
            violations=() if valid_validation else ("bad",),
            warnings=("warn-1",) if valid_validation else (),
            summary="ok" if valid_validation else "invalid",
            created_at=now,
            metadata_={},
        )
    return state, actor, workflow_id


def test_r1_option2_malformed_outcome_anti_bypass_validator() -> None:
    now = datetime.now(UTC)
    valid_wf = WorkflowSnapshot(
        id=uuid.uuid4(),
        source_dataset_version_id=uuid.uuid4(),
        evaluation_dataset_version_id=uuid.uuid4(),
        plugin_registration_id=uuid.uuid4(),
        quality_gate_policy_id=uuid.uuid4(),
        lifecycle_config={
            "validation_config": {},
            "training_config": {},
            "evaluation_config": {},
            "preprocessing_config": None,
        },
        initiated_by=uuid.uuid4(),
        state=WorkflowState.FAILED,
        created_at=now,
        started_at=now,
        completed_at=now,
        failure_reason=WorkflowFailureReason(
            code=PreprocessingFailureCode.CONTEXT_INVALID,
            stage="PREPROCESSING",
            message=PreprocessingErrorInfo.for_code(
                PreprocessingFailureCode.CONTEXT_INVALID
            ).message,
        ),
        metadata={},
    )
    # Valid config cannot bypass PreprocessingExecutionOutcome.
    with pytest.raises(ValidationError, match="Valid lifecycle configuration"):
        PreprocessingInvalidConfigurationOutcome(workflow=valid_wf)

    malformed_wf = valid_wf.model_copy(update={"lifecycle_config": {"unexpected": 1}})
    outcome = PreprocessingInvalidConfigurationOutcome(workflow=malformed_wf)
    assert outcome.workflow.state is WorkflowState.FAILED


def _sessions(state: InMemoryState) -> Callable[[], Session]:
    return lambda: cast(Session, FakeSession(state))


def test_disabled_branch_and_prerequisites(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    state, actor, wf_id = _seed_valid_state(preprocessing_config=None)
    _install_fakes(monkeypatch, state)

    called_verifier = False

    def spy_verifier(cmd: Any) -> ResolvedCapability:
        nonlocal called_verifier
        called_verifier = True
        return verify_capability_snapshot(cmd)

    coord = SourcePreprocessingCoordinator(
        _sessions(state), store, capability_verifier=spy_verifier
    )
    outcome = coord.execute_preprocessing_if_required(wf_id, actor)
    assert isinstance(outcome, PreprocessingExecutionOutcome)
    assert outcome.preprocessing_required is False
    assert outcome.operation is None
    assert outcome.artifact is None
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS
    assert called_verifier is False
    assert state.operations == {}

    # Role check runs before session access.
    reviewer = ActorContext(actor_id=actor.actor_id, roles=frozenset({Role.REVIEWER}))
    sessions_before = state.tx_count
    with pytest.raises(AuthorizationError):
        coord.execute_preprocessing_if_required(wf_id, reviewer)
    assert state.tx_count == sessions_before

    # Wrong owner / missing workflow / wrong state / missing or false validation.
    with pytest.raises(WorkflowNotFoundError):
        coord.execute_preprocessing_if_required(uuid.uuid4(), actor)
    other_actor = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    with pytest.raises(WorkflowOwnershipError):
        coord.execute_preprocessing_if_required(wf_id, other_actor)

    state_bad_val, actor_bv, wf_bv = _seed_valid_state(valid_validation=False)
    _install_fakes(monkeypatch, state_bad_val)
    coord_bv = SourcePreprocessingCoordinator(_sessions(state_bad_val), store)
    with pytest.raises(PreprocessingNotAllowedError):
        coord_bv.execute_preprocessing_if_required(wf_bv, actor_bv)

    state_no_val, actor_nv, wf_nv = _seed_valid_state(with_validation=False)
    _install_fakes(monkeypatch, state_no_val)
    coord_nv = SourcePreprocessingCoordinator(_sessions(state_no_val), store)
    with pytest.raises(PreprocessingNotAllowedError):
        coord_nv.execute_preprocessing_if_required(wf_nv, actor_nv)

    state_created, actor_cr, wf_cr = _seed_valid_state(workflow_state=WorkflowState.CREATED)
    _install_fakes(monkeypatch, state_created)
    coord_cr = SourcePreprocessingCoordinator(_sessions(state_created), store)
    with pytest.raises(PreprocessingNotAllowedError):
        coord_cr.execute_preprocessing_if_required(wf_cr, actor_cr)


def test_malformed_historical_config_returns_r1_option2_outcome(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    state, actor, wf_id = _seed_valid_state(raw_lifecycle_config={"broken": True})
    _install_fakes(monkeypatch, state)
    coord = SourcePreprocessingCoordinator(_sessions(state), store)

    outcome = coord.execute_preprocessing_if_required(wf_id, actor)
    assert isinstance(outcome, PreprocessingInvalidConfigurationOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.stage == "PREPROCESSING"
    assert outcome.workflow.failure_reason.code is PreprocessingFailureCode.CONTEXT_INVALID
    assert outcome.workflow.lifecycle_config == {"broken": True}
    assert state.operations == {}


def test_enabled_happy_path_proves_no_open_session_during_external_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    state, actor, wf_id = _seed_valid_state(preprocessing_config={"resize": [32, 32]})
    _install_fakes(monkeypatch, state)

    observed_active_sessions: list[tuple[str, int]] = []
    real_alloc = store.allocate_preprocessing_staging
    real_pub = store.publish_prepared_artifact
    real_preprocess = LocalPreprocessingDemoPlugin.preprocess

    def wrap_alloc(*args: Any, **kwargs: Any) -> Any:
        observed_active_sessions.append(("allocate", state.active_sessions))
        return real_alloc(*args, **kwargs)

    def wrap_verifier(cmd: Any) -> ResolvedCapability:
        observed_active_sessions.append(("verify", state.active_sessions))
        return verify_capability_snapshot(cmd)

    def wrap_preprocess(self: LocalPreprocessingDemoPlugin, inp: PreprocessingInput) -> Any:
        observed_active_sessions.append(("preprocess", state.active_sessions))
        return real_preprocess(self, inp)

    def wrap_pub(*args: Any, **kwargs: Any) -> Any:
        observed_active_sessions.append(("publish", state.active_sessions))
        return real_pub(*args, **kwargs)

    monkeypatch.setattr(store, "allocate_preprocessing_staging", wrap_alloc)
    monkeypatch.setattr(store, "publish_prepared_artifact", wrap_pub)
    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "preprocess", wrap_preprocess)

    coord = SourcePreprocessingCoordinator(
        _sessions(state), store, capability_verifier=wrap_verifier
    )
    outcome = coord.execute_preprocessing_if_required(wf_id, actor)

    assert isinstance(outcome, PreprocessingExecutionOutcome)
    assert outcome.preprocessing_required is True
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS
    assert (
        outcome.operation is not None and outcome.operation.status is PreprocessingStatus.SUCCEEDED
    )
    assert outcome.artifact is not None
    assert store.verify(outcome.artifact.artifact_ref, outcome.artifact.artifact_hash) is True
    assert observed_active_sessions == [
        ("allocate", 0),
        ("verify", 0),
        ("preprocess", 0),
        ("publish", 0),
    ]
    # Lock order across Tx2 and Tx3 must always acquire workflow before operation.
    tx2_locks = [kind for tx, kind in state.lock_events if tx == 2]
    tx3_locks = [kind for tx, kind in state.lock_events if tx == 3]
    assert tx2_locks == ["workflow", "operation"]
    assert tx3_locks == ["workflow", "operation"]

    # Duplicate invocation on same Workflow raises PreprocessingAlreadyRecordedError.
    with pytest.raises(PreprocessingAlreadyRecordedError):
        coord.execute_preprocessing_if_required(wf_id, actor)


def test_tx1_and_detached_preparation_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")

    # 1. Missing source in Tx1 -> Workflow FAILED, zero operation.
    state1, actor1, wf1 = _seed_valid_state(preprocessing_config={})
    state1.dataset_versions.clear()
    _install_fakes(monkeypatch, state1)
    out1 = SourcePreprocessingCoordinator(
        _sessions(state1), store
    ).execute_preprocessing_if_required(wf1, actor1)
    assert isinstance(out1, PreprocessingExecutionOutcome)
    assert out1.workflow.state is WorkflowState.FAILED
    assert out1.operation is None
    assert out1.workflow.failure_reason is not None
    assert out1.workflow.failure_reason.code is PreprocessingFailureCode.INPUT_UNAVAILABLE

    # 2. Blank manifest_ref in Tx1 -> CREATED -> FAILED with started_at=None.
    state2, actor2, wf2 = _seed_valid_state(preprocessing_config={}, source_manifest="   ")
    _install_fakes(monkeypatch, state2)
    out2 = SourcePreprocessingCoordinator(
        _sessions(state2), store
    ).execute_preprocessing_if_required(wf2, actor2)
    assert isinstance(out2, PreprocessingExecutionOutcome)
    assert out2.operation is not None
    assert out2.operation.status is PreprocessingStatus.FAILED
    assert out2.operation.started_at is None
    assert out2.operation.error_info is not None
    assert out2.operation.error_info.code is PreprocessingFailureCode.INPUT_UNAVAILABLE

    # 3. Staging failure -> PREPARATION_FAILED.
    state3, actor3, wf3 = _seed_valid_state(preprocessing_config={})
    _install_fakes(monkeypatch, state3)
    monkeypatch.setattr(
        store,
        "allocate_preprocessing_staging",
        lambda *a, **kw: (_ for _ in ()).throw(ArtifactStorageIOError("disk full")),
    )
    out3 = SourcePreprocessingCoordinator(
        _sessions(state3), store
    ).execute_preprocessing_if_required(wf3, actor3)
    assert isinstance(out3, PreprocessingExecutionOutcome)
    assert out3.operation is not None
    assert out3.operation.error_info is not None
    assert out3.operation.error_info.code is PreprocessingFailureCode.PREPARATION_FAILED
    assert out3.operation.started_at is None
    monkeypatch.undo()

    # 4. Snapshot verifier failure -> PLUGIN_UNAVAILABLE.
    state4, actor4, wf4 = _seed_valid_state(preprocessing_config={})
    _install_fakes(monkeypatch, state4)

    def fail_verify(cmd: Any) -> ResolvedCapability:
        raise PluginArtifactIntegrityError("python://bad", "mismatch")

    out4 = SourcePreprocessingCoordinator(
        _sessions(state4), store, capability_verifier=fail_verify
    ).execute_preprocessing_if_required(wf4, actor4)
    assert isinstance(out4, PreprocessingExecutionOutcome)
    assert out4.operation is not None
    assert out4.operation.error_info is not None
    assert out4.operation.error_info.code is PreprocessingFailureCode.PLUGIN_UNAVAILABLE

    # 5. Stale preparation failure cannot overwrite winning RUNNING operation.
    state5, actor5, wf5 = _seed_valid_state(preprocessing_config={})
    _install_fakes(monkeypatch, state5)

    def race_to_running(cmd: Any) -> ResolvedCapability:
        op_id = next(iter(state5.operations))
        op = state5.operations[op_id]
        state5.operations[op_id] = op.model_copy(
            update={"status": PreprocessingStatus.RUNNING, "started_at": datetime.now(UTC)}
        )
        raise PluginArtifactIntegrityError("python://bad", "late")

    with pytest.raises(PreprocessingConflictError):
        SourcePreprocessingCoordinator(
            _sessions(state5), store, capability_verifier=race_to_running
        ).execute_preprocessing_if_required(wf5, actor5)


def test_tx2_admission_guards_prevent_invocation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    invoked = False

    def spy_preprocess(self: LocalPreprocessingDemoPlugin, inp: PreprocessingInput) -> Any:
        nonlocal invoked
        invoked = True
        raise AssertionError("Plugin must not be invoked when Tx2 rejects admission")

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "preprocess", spy_preprocess)

    # Case A: Plugin disabled during verification -> atomic FAILED, zero preprocess call.
    state_a, actor_a, wf_a = _seed_valid_state(preprocessing_config={})
    _install_fakes(monkeypatch, state_a)
    reg_id_a = state_a.workflows[wf_a].plugin_registration_id

    def disable_during_verify(cmd: Any) -> ResolvedCapability:
        reg = state_a.registrations[reg_id_a]
        state_a.registrations[reg_id_a] = reg.model_copy(update={"status": PluginStatus.DISABLED})
        return verify_capability_snapshot(cmd)

    out_a = SourcePreprocessingCoordinator(
        _sessions(state_a), store, capability_verifier=disable_during_verify
    ).execute_preprocessing_if_required(wf_a, actor_a)
    assert invoked is False
    assert isinstance(out_a, PreprocessingExecutionOutcome)
    assert out_a.workflow.state is WorkflowState.FAILED
    assert out_a.operation is not None and out_a.operation.started_at is None
    assert out_a.operation.error_info is not None
    assert out_a.operation.error_info.code is PreprocessingFailureCode.PLUGIN_UNAVAILABLE

    # Case B: Source metadata changes during verification -> PreprocessingContextChangedError.
    state_b, actor_b, wf_b = _seed_valid_state(preprocessing_config={})
    _install_fakes(monkeypatch, state_b)
    src_id_b = state_b.workflows[wf_b].source_dataset_version_id

    def mutate_source_during_verify(cmd: Any) -> ResolvedCapability:
        src = state_b.dataset_versions[src_id_b]
        state_b.dataset_versions[src_id_b] = src.model_copy(update={"content_identity": "drifted"})
        return verify_capability_snapshot(cmd)

    with pytest.raises(PreprocessingContextChangedError):
        SourcePreprocessingCoordinator(
            _sessions(state_b), store, capability_verifier=mutate_source_during_verify
        ).execute_preprocessing_if_required(wf_b, actor_b)
    assert invoked is False

    # Case C: Tx2 commit failure -> zero preprocess call.
    state_c, actor_c, wf_c = _seed_valid_state(preprocessing_config={})
    _install_fakes(monkeypatch, state_c)

    def fail_tx2_commit(tx_idx: int) -> None:
        if tx_idx == 2:
            raise SQLAlchemyError("tx2 commit lost")

    state_c.on_commit = fail_tx2_commit
    with pytest.raises(SQLAlchemyError, match="tx2 commit lost"):
        SourcePreprocessingCoordinator(_sessions(state_c), store).execute_preprocessing_if_required(
            wf_c, actor_c
        )
    assert invoked is False
    assert next(iter(state_c.operations.values())).status is PreprocessingStatus.CREATED


def test_execution_failures_post_tx2_disable_and_tx3_rollback_orphan_retention(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")

    # 1. Ordinary plugin exception -> sanitized EXECUTION_FAILED.
    state1, actor1, wf1 = _seed_valid_state(preprocessing_config={})
    _install_fakes(monkeypatch, state1)
    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "preprocess",
        lambda self, inp: (_ for _ in ()).throw(RuntimeError("secret stack trace")),
    )
    out1 = SourcePreprocessingCoordinator(
        _sessions(state1), store
    ).execute_preprocessing_if_required(wf1, actor1)
    assert isinstance(out1, PreprocessingExecutionOutcome)
    assert out1.workflow.state is WorkflowState.FAILED
    assert out1.workflow.failure_reason is not None
    assert out1.workflow.failure_reason.code is PreprocessingFailureCode.EXECUTION_FAILED
    assert "secret" not in out1.workflow.failure_reason.model_dump_json()

    # 2. Invalid output -> OUTPUT_INVALID.
    state2, actor2, wf2 = _seed_valid_state(preprocessing_config={})
    _install_fakes(monkeypatch, state2)
    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "preprocess", lambda self, inp: "not-dto")
    out2 = SourcePreprocessingCoordinator(
        _sessions(state2), store
    ).execute_preprocessing_if_required(wf2, actor2)
    assert isinstance(out2, PreprocessingExecutionOutcome)
    assert out2.operation is not None and out2.operation.error_info is not None
    assert out2.operation.error_info.code is PreprocessingFailureCode.OUTPUT_INVALID

    # 3. Foreign artifact ref -> ARTIFACT_INVALID.
    state3, actor3, wf3 = _seed_valid_state(preprocessing_config={})
    _install_fakes(monkeypatch, state3)
    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "preprocess",
        lambda self, inp: PreprocessingOutput(
            prepared_data_ref=ArtifactDescriptor(artifact_ref="fake://bad-target"),
            preprocessing_summary="bad",
        ),
    )
    out3 = SourcePreprocessingCoordinator(
        _sessions(state3), store
    ).execute_preprocessing_if_required(wf3, actor3)
    assert isinstance(out3, PreprocessingExecutionOutcome)
    assert out3.operation is not None and out3.operation.error_info is not None
    assert out3.operation.error_info.code is PreprocessingFailureCode.ARTIFACT_INVALID

    # 4. Storage I/O failure during publication -> PUBLICATION_FAILED.
    state4, actor4, wf4 = _seed_valid_state(preprocessing_config={})
    _install_fakes(monkeypatch, state4)
    monkeypatch.undo()
    _install_fakes(monkeypatch, state4)
    monkeypatch.setattr(
        store,
        "publish_prepared_artifact",
        lambda *a, **kw: (_ for _ in ()).throw(ArtifactCollisionError("collision")),
    )
    out4 = SourcePreprocessingCoordinator(
        _sessions(state4), store
    ).execute_preprocessing_if_required(wf4, actor4)
    assert isinstance(out4, PreprocessingExecutionOutcome)
    assert out4.operation is not None and out4.operation.error_info is not None
    assert out4.operation.error_info.code is PreprocessingFailureCode.PUBLICATION_FAILED

    # 5. Post-Tx2 plugin disable must still allow Tx3 completion.
    monkeypatch.undo()
    state5, actor5, wf5 = _seed_valid_state(preprocessing_config={"mode": "ok"})
    _install_fakes(monkeypatch, state5)
    reg5_id = state5.workflows[wf5].plugin_registration_id

    def disable_after_tx2(tx_idx: int) -> None:
        if tx_idx == 2:
            state5.registrations[reg5_id] = state5.registrations[reg5_id].model_copy(
                update={"status": PluginStatus.DISABLED}
            )

    state5.after_commit = disable_after_tx2
    out5 = SourcePreprocessingCoordinator(
        _sessions(state5), store
    ).execute_preprocessing_if_required(wf5, actor5)
    assert isinstance(out5, PreprocessingExecutionOutcome)
    assert out5.operation is not None and out5.operation.status is PreprocessingStatus.SUCCEEDED
    assert out5.artifact is not None

    # 6. Tx3 commit rollback leaves published artifact.bin intact (orphan retention).
    state6, actor6, wf6 = _seed_valid_state(preprocessing_config={"mode": "orphan"})
    _install_fakes(monkeypatch, state6)

    def fail_tx3_commit(tx_idx: int) -> None:
        if tx_idx == 3:
            raise SQLAlchemyError("tx3 commit lost")

    state6.on_commit = fail_tx3_commit
    with pytest.raises(SQLAlchemyError, match="tx3 commit lost"):
        SourcePreprocessingCoordinator(_sessions(state6), store).execute_preprocessing_if_required(
            wf6, actor6
        )

    assert state6.artifacts == {}
    assert state6.audit_events == []
    assert next(iter(state6.operations.values())).status is PreprocessingStatus.RUNNING
    published_files = list((store.root / "prepared" / str(wf6)).rglob("artifact.bin"))
    assert len(published_files) == 1


def test_preprocessing_atomic_audit_events_and_backward_clock_clamp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import timedelta
    from unittest.mock import Mock

    from ai_lifecycle.audit_provenance.events import AuditEventType
    from ai_lifecycle.dataset import service as ds_service_module
    from ai_lifecycle.dataset.models import PreprocessingOperation
    from ai_lifecycle.dataset.service import DatasetCommandService

    store = LocalArtifactStore(tmp_path / "artifacts")
    state_ok, actor_ok, wf_ok = _seed_valid_state(preprocessing_config={"mode": "ok"})
    _install_fakes(monkeypatch, state_ok)
    out_ok = SourcePreprocessingCoordinator(
        _sessions(state_ok), store
    ).execute_preprocessing_if_required(wf_ok, actor_ok)
    assert isinstance(out_ok, PreprocessingExecutionOutcome)
    assert [e.event_type for e in state_ok.audit_events] == [AuditEventType.PREPROCESSING_COMPLETED]
    assert state_ok.audit_events[0].target_type == "workflow"
    assert state_ok.audit_events[0].target_id == wf_ok

    state_fail, actor_fail, wf_fail = _seed_valid_state(preprocessing_config={"mode": "fail"})
    _install_fakes(monkeypatch, state_fail)
    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "preprocess",
        lambda self, inp: (_ for _ in ()).throw(RuntimeError("boom")),
    )
    out_fail = SourcePreprocessingCoordinator(
        _sessions(state_fail), store
    ).execute_preprocessing_if_required(wf_fail, actor_fail)
    assert isinstance(out_fail, PreprocessingExecutionOutcome)
    assert out_fail.workflow.state is WorkflowState.FAILED
    assert [e.event_type for e in state_fail.audit_events] == [AuditEventType.PREPROCESSING_FAILED]
    assert state_fail.audit_events[0].target_type == "workflow"
    assert state_fail.audit_events[0].target_id == wf_fail

    # CORE-14: DatasetCommandService clamps completed_at >= started_at on backward clock skew.
    future_start = datetime.now(UTC) + timedelta(hours=1)
    op = PreprocessingOperation(
        id=uuid.uuid4(),
        workflow_id=uuid.uuid4(),
        source_dataset_version_id=uuid.uuid4(),
        plugin_registration_id=uuid.uuid4(),
        preprocessing_config={},
        status=PreprocessingStatus.RUNNING,
        started_at=future_start,
        completed_at=None,
        error_info=None,
        metadata_={},
    )
    mock_session = Mock(spec=Session)
    mock_repo = Mock()
    mock_repo.get_preprocessing_operation.return_value = op
    mock_repo.find_prepared_data_artifact_by_operation.return_value = None
    monkeypatch.setattr(ds_service_module, "DatasetRepository", lambda _s: mock_repo)
    failed_snap = DatasetCommandService(mock_session).fail_preprocessing(
        FailPreprocessingCommand(
            preprocessing_operation_id=op.id,
            error_info=PreprocessingErrorInfo.for_code(PreprocessingFailureCode.EXECUTION_FAILED),
        )
    )
    assert failed_snap.completed_at is not None
    assert failed_snap.completed_at >= future_start

    # Also verify complete_preprocessing clamps completed_at >= started_at.
    from ai_lifecycle.dataset.preprocessing_contracts import (
        PreprocessingCompletionEnvelope,
        PublishedPreparedDataDescriptor,
    )

    op2 = PreprocessingOperation(
        id=uuid.uuid4(),
        workflow_id=uuid.uuid4(),
        source_dataset_version_id=uuid.uuid4(),
        plugin_registration_id=uuid.uuid4(),
        preprocessing_config={},
        status=PreprocessingStatus.RUNNING,
        started_at=future_start,
        completed_at=None,
        error_info=None,
        metadata_={},
    )
    mock_repo2 = Mock()
    mock_repo2.get_preprocessing_operation.return_value = op2
    mock_repo2.find_prepared_data_artifact_by_operation.return_value = None

    def _assign_artifact_id(art: Any) -> None:
        if art.id is None:
            art.id = uuid.uuid4()

    mock_repo2.add_prepared_data_artifact.side_effect = _assign_artifact_id
    monkeypatch.setattr(ds_service_module, "DatasetRepository", lambda _s: mock_repo2)
    pub_ref = f"local://prepared/{op2.workflow_id}/{op2.id}/{uuid.uuid4()}/artifact.bin"
    completion = DatasetCommandService(mock_session).complete_preprocessing(
        CompletePreprocessingCommand(
            preprocessing_operation_id=op2.id,
            prepared_data_ref=PublishedPreparedDataDescriptor(
                artifact_ref=pub_ref,
                artifact_hash="sha256:" + "a" * 64,
                metadata={},
            ),
            completion=PreprocessingCompletionEnvelope(
                schema_version=1,
                preprocessing_summary="clamped ok",
                applied_config={},
                output_metadata={},
            ),
        )
    )
    assert completion.operation.completed_at is not None
    assert completion.operation.completed_at >= future_start
