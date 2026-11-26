"""Unit tests for ModelTrainingCoordinator Tx1-Tx4 boundaries, locks, and failure paths."""

import copy
import hashlib
import os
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
    PreparedDataArtifactSnapshot,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
)
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    PluginCapability,
    PluginMetadata,
    TrainingInput,
    TrainingOutput,
)
from ai_lifecycle.infrastructure import (
    ArtifactCollisionError,
    ArtifactStorageIOError,
    LocalArtifactStore,
)
from ai_lifecycle.model_lifecycle import (
    CompleteTrainingRunCommand,
    CreateTrainingRunCommand,
    DuplicateModelVersionError,
    FailTrainingRunCommand,
    MarkTrainingRunningCommand,
    ModelRegistrationErrorInfo,
    ModelRegistrationFailureCode,
    ModelRegistrationNotEligibleError,
    ModelVersionSnapshot,
    RegisterModelVersionCommand,
    TrainingConflictError,
    TrainingErrorInfo,
    TrainingFailureCode,
    TrainingInputProvenanceError,
    TrainingRunNotFoundError,
    TrainingRunSnapshot,
    TrainingRunStatus,
    published_model_identity,
)
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    PluginRegistrationSnapshot,
    ResolvedCapability,
)
from ai_lifecycle.plugin_management.errors import (
    PluginArtifactIntegrityError,
    PluginRegistrationNotFoundError,
)
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.workflow import training as training_module
from ai_lifecycle.workflow.errors import (
    TrainingAlreadyRecordedError,
    TrainingCapacityError,
    TrainingContextChangedError,
    TrainingInProgressError,
    TrainingNotAllowedError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.schemas import WorkflowFailureReason, WorkflowSnapshot
from ai_lifecycle.workflow.state import WorkflowState
from ai_lifecycle.workflow.training import ModelTrainingCoordinator
from ai_lifecycle.workflow.training_contracts import (
    TrainingExecutionOutcome,
    TrainingInvalidConfigurationOutcome,
)


class _StagingDemoTrainingPlugin:
    """Deterministic test plugin writing real model bytes to output_target.local_path."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            plugin_id="staging-training-demo",
            name="Staging Training Demo",
            version="1.0.0",
            domain_type="test-cv",
            capabilities=frozenset(
                {
                    PluginCapability.VALIDATION,
                    PluginCapability.PREPROCESSING,
                    PluginCapability.TRAINING,
                    PluginCapability.EVALUATION,
                }
            ),
        )

    def train(self, input: TrainingInput) -> TrainingOutput:
        target = input.run_context["output_target"]
        assert isinstance(target, dict)
        artifact_ref = str(target["artifact_ref"])
        target_path = Path(str(target["local_path"]))
        payload = (
            f"weights:lr={input.training_config.get('lr', 0.01)};"
            f"prepared={input.prepared_data_ref is not None}"
        ).encode()
        target_path.parent.mkdir(parents=True, exist_ok=True)
        part_path = target_path.with_name(target_path.name + ".part")
        with part_path.open("wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(part_path, target_path)
        digest = f"sha256:{hashlib.sha256(payload).hexdigest()}"
        return TrainingOutput(
            produced_model_artifact=ArtifactDescriptor(
                artifact_ref=artifact_ref,
                artifact_hash=digest,
                metadata={"bytes": len(payload)},
            ),
            training_summary="trained deterministic model",
            training_metrics={"loss": 0.125, "train_accuracy": 0.94},
            output_metadata={"epochs": 3},
        )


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


class InMemoryTrainingState:
    def __init__(self) -> None:
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.validations: dict[uuid.UUID, ValidationResult] = {}
        self.dataset_versions: dict[uuid.UUID, DatasetVersionSnapshot] = {}
        self.registrations: dict[uuid.UUID, PluginRegistrationSnapshot] = {}
        self.prep_operations: dict[uuid.UUID, PreprocessingOperationSnapshot] = {}
        self.prep_artifacts: dict[uuid.UUID, PreparedDataArtifactSnapshot] = {}
        self.training_runs: dict[uuid.UUID, TrainingRunSnapshot] = {}
        self.model_versions: dict[uuid.UUID, ModelVersionSnapshot] = {}
        self.audit_events: list[Any] = []
        self.active_sessions = 0
        self.tx_count = 0
        self.lock_events: list[tuple[int, str]] = []
        self.on_commit: Callable[[int], None] | None = None
        self.after_commit: Callable[[int], None] | None = None
        self.fail_register_with: Exception | None = None


class FakeSession:
    def __init__(self, state: InMemoryTrainingState) -> None:
        self.state = state
        self.tx_index = 0
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.validations: dict[uuid.UUID, ValidationResult] = {}
        self.training_runs: dict[uuid.UUID, TrainingRunSnapshot] = {}
        self.model_versions: dict[uuid.UUID, ModelVersionSnapshot] = {}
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
        self.training_runs = dict(self.state.training_runs)
        self.model_versions = dict(self.state.model_versions)
        self.audit_events = list(self.state.audit_events)
        try:
            yield self
            if self.state.on_commit is not None:
                self.state.on_commit(self.tx_index)
        except BaseException:
            raise
        self.state.workflows = self.workflows
        self.state.validations = self.validations
        self.state.training_runs = self.training_runs
        self.state.model_versions = self.model_versions
        self.state.audit_events = self.audit_events
        if self.state.after_commit is not None:
            self.state.after_commit(self.tx_index)

    def flush(self) -> None:
        return None


def _install_fakes(monkeypatch: pytest.MonkeyPatch, state: InMemoryTrainingState) -> None:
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

        def get_dataset_version(self, dv_id: uuid.UUID) -> DatasetVersionSnapshot | None:
            return self._s.state.dataset_versions.get(dv_id)

        def require_dataset_version(self, dv_id: uuid.UUID) -> DatasetVersionSnapshot:
            dv = self.get_dataset_version(dv_id)
            if dv is None:
                raise DatasetVersionNotFoundError(dv_id)
            return dv

        def find_preprocessing_operation_by_workflow(
            self, workflow_id: uuid.UUID
        ) -> PreprocessingOperationSnapshot | None:
            return next(
                (
                    op
                    for op in self._s.state.prep_operations.values()
                    if op.workflow_id == workflow_id
                ),
                None,
            )

        def get_preprocessing_operation(
            self, op_id: uuid.UUID
        ) -> PreprocessingOperationSnapshot | None:
            return self._s.state.prep_operations.get(op_id)

        def get_prepared_data_artifact(
            self, art_id: uuid.UUID
        ) -> PreparedDataArtifactSnapshot | None:
            return self._s.state.prep_artifacts.get(art_id)

        def find_prepared_data_artifact_by_operation(
            self, op_id: uuid.UUID
        ) -> PreparedDataArtifactSnapshot | None:
            return next(
                (
                    art
                    for art in self._s.state.prep_artifacts.values()
                    if art.preprocessing_operation_id == op_id
                ),
                None,
            )

    class FakePluginQuery:
        def __init__(self, session: FakeSession) -> None:
            self._s = session

        def get_registration(self, reg_id: uuid.UUID) -> PluginRegistrationSnapshot | None:
            return self._s.state.registrations.get(reg_id)

        def require_registration(self, reg_id: uuid.UUID) -> PluginRegistrationSnapshot:
            reg = self.get_registration(reg_id)
            if reg is None:
                raise PluginRegistrationNotFoundError(reg_id)
            return reg

    class FakeModelQuery:
        def __init__(self, session: FakeSession) -> None:
            self._s = session

        def find_training_run_by_workflow(
            self, workflow_id: uuid.UUID
        ) -> TrainingRunSnapshot | None:
            return next(
                (r for r in self._s.training_runs.values() if r.workflow_id == workflow_id),
                None,
            )

        def find_model_version_by_training_run(
            self, run_id: uuid.UUID
        ) -> ModelVersionSnapshot | None:
            return next(
                (v for v in self._s.model_versions.values() if v.training_run_id == run_id),
                None,
            )

    class FakeModelCommand:
        def __init__(self, session: FakeSession) -> None:
            self._s = session

        def create_training_run(self, command: CreateTrainingRunCommand) -> TrainingRunSnapshot:
            command = CreateTrainingRunCommand.model_validate(command)
            if any(r.workflow_id == command.workflow_id for r in self._s.training_runs.values()):
                raise TrainingConflictError("Duplicate TrainingRun")
            if command.prepared_data_artifact_id is not None:
                art = self._s.state.prep_artifacts.get(command.prepared_data_artifact_id)
                if art is None:
                    raise TrainingInputProvenanceError("Missing PreparedDataArtifact")
                op = self._s.state.prep_operations.get(art.preprocessing_operation_id)
                if (
                    op is None
                    or op.status is not PreprocessingStatus.SUCCEEDED
                    or op.source_dataset_version_id != command.source_dataset_version_id
                ):
                    raise TrainingInputProvenanceError("Mismatched provenance")
            snap = TrainingRunSnapshot(
                id=uuid.uuid4(),
                workflow_id=command.workflow_id,
                source_dataset_version_id=command.source_dataset_version_id,
                prepared_data_artifact_id=command.prepared_data_artifact_id,
                plugin_registration_id=command.plugin_registration_id,
                training_config=json_object_value(command.training_config),
                metadata=json_object_value(command.metadata),
                status=TrainingRunStatus.CREATED,
                started_at=None,
                completed_at=None,
                error_info=None,
            )
            self._s.training_runs[snap.id] = snap
            return snap

        def mark_training_running(self, command: MarkTrainingRunningCommand) -> TrainingRunSnapshot:
            self._s.state.lock_events.append((self._s.tx_index, "training_run"))
            run = self._s.training_runs.get(command.training_run_id)
            if run is None:
                raise TrainingRunNotFoundError(command.training_run_id)
            if run.status is not TrainingRunStatus.CREATED:
                raise TrainingConflictError("Expected CREATED")
            updated = TrainingRunSnapshot.model_validate(
                run.model_copy(
                    update={"status": TrainingRunStatus.RUNNING, "started_at": datetime.now(UTC)}
                )
            )
            self._s.training_runs[run.id] = updated
            return updated

        def complete_training_run(self, command: CompleteTrainingRunCommand) -> TrainingRunSnapshot:
            self._s.state.lock_events.append((self._s.tx_index, "training_run"))
            run = self._s.training_runs.get(command.training_run_id)
            if run is None:
                raise TrainingRunNotFoundError(command.training_run_id)
            if run.status is not TrainingRunStatus.RUNNING:
                raise TrainingConflictError("Expected RUNNING")
            envelope = command.to_envelope()
            meta = json_object_value(run.metadata)
            meta["completion"] = envelope.model_dump(mode="json")
            now = datetime.now(UTC)
            completed_at = max(now, run.started_at) if run.started_at is not None else now
            updated = TrainingRunSnapshot.model_validate(
                run.model_copy(
                    update={
                        "status": TrainingRunStatus.SUCCEEDED,
                        "completed_at": completed_at,
                        "metadata": meta,
                        "training_summary": envelope.training_summary,
                        "training_metrics": envelope.training_metrics,
                        "output_metadata": envelope.output_metadata,
                        "produced_model_artifact": envelope.produced_model_artifact,
                    }
                )
            )
            self._s.training_runs[run.id] = updated
            return updated

        def fail_training_run(self, command: FailTrainingRunCommand) -> TrainingRunSnapshot:
            self._s.state.lock_events.append((self._s.tx_index, "training_run"))
            run = self._s.training_runs.get(command.training_run_id)
            if run is None:
                raise TrainingRunNotFoundError(command.training_run_id)
            if run.status not in {TrainingRunStatus.CREATED, TrainingRunStatus.RUNNING}:
                raise TrainingConflictError("Expected CREATED or RUNNING")
            now = datetime.now(UTC)
            completed_at = max(now, run.started_at) if run.started_at is not None else now
            updated = TrainingRunSnapshot.model_validate(
                run.model_copy(
                    update={
                        "status": TrainingRunStatus.FAILED,
                        "completed_at": completed_at,
                        "error_info": command.error_info,
                    }
                )
            )
            self._s.training_runs[run.id] = updated
            return updated

        def register_model_version(
            self, command: RegisterModelVersionCommand
        ) -> ModelVersionSnapshot:
            self._s.state.lock_events.append((self._s.tx_index, "training_run"))
            if self._s.state.fail_register_with is not None:
                raise self._s.state.fail_register_with
            run = self._s.training_runs.get(command.training_run_id)
            if run is None:
                raise TrainingRunNotFoundError(command.training_run_id)
            if run.status is not TrainingRunStatus.SUCCEEDED:
                raise ModelRegistrationNotEligibleError("Not SUCCEEDED")
            if any(v.training_run_id == run.id for v in self._s.model_versions.values()):
                raise DuplicateModelVersionError(run.id)
            wf_id, r_id, _ = published_model_identity(command.model_artifact_ref)
            if wf_id != run.workflow_id or r_id != run.id:
                raise ModelRegistrationNotEligibleError("Provenance mismatch")
            mv = ModelVersionSnapshot(
                id=uuid.uuid4(),
                training_run_id=run.id,
                model_artifact_ref=command.model_artifact_ref,
                model_artifact_hash=command.model_artifact_hash,
                created_at=datetime.now(UTC),
                metadata=json_object_value(command.metadata),
            )
            self._s.model_versions[mv.id] = mv
            return mv

    class FakeAuditCommand:
        def __init__(self, session: FakeSession) -> None:
            self._s = session

        def record_event(self, command: Any) -> Any:
            self._s.audit_events.append(command)
            return command

    monkeypatch.setattr(training_module, "WorkflowRepository", FakeWorkflowRepo)
    monkeypatch.setattr(training_module, "ValidationResultRepository", FakeValidationRepo)
    monkeypatch.setattr(training_module, "DatasetQueryService", FakeDatasetQuery)
    monkeypatch.setattr(training_module, "PluginRegistryQueryService", FakePluginQuery)
    monkeypatch.setattr(training_module, "ModelLifecycleQueryService", FakeModelQuery)
    monkeypatch.setattr(training_module, "ModelLifecycleCommandService", FakeModelCommand)
    monkeypatch.setattr(training_module, "AuditCommandService", FakeAuditCommand)


def _sessions(state: InMemoryTrainingState) -> Callable[[], Session]:
    return lambda: cast(Session, FakeSession(state))


def _default_verifier(
    plugin: Any | None = None,
) -> Callable[[PluginCapabilityVerificationInput], ResolvedCapability]:
    demo = _StagingDemoTrainingPlugin() if plugin is None else plugin

    def _verify(cmd: PluginCapabilityVerificationInput) -> ResolvedCapability:
        checked = PluginCapabilityVerificationInput.model_validate(cmd)
        return ResolvedCapability(
            plugin_registration_id=checked.plugin_registration_id,
            plugin_id=checked.plugin_id,
            version=checked.version,
            capability_type=checked.required_capability,
            handle=demo,
        )

    return _verify


def _seed_state(
    store: LocalArtifactStore,
    *,
    preprocessing_config: dict[str, Any] | None = None,
    seed_prepared_artifact: bool = True,
    source_manifest_local: bool = True,
    source_manifest_override: str | None = None,
    workflow_state: WorkflowState = WorkflowState.IN_PROGRESS,
    with_validation: bool = True,
    valid_validation: bool = True,
    raw_lifecycle_config: dict[str, Any] | None = None,
) -> tuple[InMemoryTrainingState, ActorContext, uuid.UUID]:
    now = datetime.now(UTC)
    state = InMemoryTrainingState()
    actor = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    workflow_id = uuid.uuid4()
    source_id = uuid.uuid4()
    eval_id = uuid.uuid4()
    reg_id = uuid.uuid4()
    policy_id = uuid.uuid4()

    if source_manifest_override is not None:
        manifest_ref = source_manifest_override
    elif source_manifest_local:
        desc = store.put(
            b'{"samples":[{"id":"s1","label":"cat"}]}',
            f"datasets/{source_id}/v1/manifest.json",
        )
        manifest_ref = desc.artifact_ref
    else:
        manifest_ref = "fake://datasets/source-v1"

    state.dataset_versions[source_id] = DatasetVersionSnapshot(
        id=source_id,
        dataset_id=uuid.uuid4(),
        version=1,
        manifest_ref=manifest_ref,
        content_identity="sha256:" + "1" * 64,
        created_at=now,
        created_by=actor.actor_id,
        metadata={"split": "train"},
    )
    state.registrations[reg_id] = PluginRegistrationSnapshot(
        id=reg_id,
        plugin_id="staging-training-demo",
        version="1.0.0",
        name="Staging Training Demo",
        domain_type="test-cv",
        capabilities=frozenset(
            {
                PluginCapability.VALIDATION,
                PluginCapability.PREPROCESSING,
                PluginCapability.TRAINING,
                PluginCapability.EVALUATION,
            }
        ),
        artifact_ref="python://staging.demo:plugin",
        artifact_hash="sha256:" + "2" * 64,
        registration_metadata={"tier": "p0"},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=now,
        registered_by=uuid.uuid4(),
    )

    if preprocessing_config is not None and seed_prepared_artifact:
        op_id = uuid.uuid4()
        pub_id = uuid.uuid4()
        prep_desc = store.put(
            b'{"prepared_samples":[1,2,3]}',
            f"prepared/{workflow_id}/{op_id}/{pub_id}/artifact.bin",
            metadata={"normalized": True},
        )
        assert prep_desc.artifact_hash is not None
        state.prep_operations[op_id] = PreprocessingOperationSnapshot(
            id=op_id,
            workflow_id=workflow_id,
            source_dataset_version_id=source_id,
            plugin_registration_id=reg_id,
            preprocessing_config=preprocessing_config,
            status=PreprocessingStatus.SUCCEEDED,
            started_at=now,
            completed_at=now,
            error_info=None,
            metadata={
                "completion": {
                    "schema_version": 1,
                    "preprocessing_summary": "normalized",
                    "applied_config": preprocessing_config,
                    "output_metadata": {},
                }
            },
            preprocessing_summary="normalized",
            applied_config=preprocessing_config,
            output_metadata={},
        )
        state.prep_artifacts[pub_id] = PreparedDataArtifactSnapshot(
            id=pub_id,
            preprocessing_operation_id=op_id,
            artifact_ref=prep_desc.artifact_ref,
            artifact_hash=prep_desc.artifact_hash,
            created_at=now,
            metadata=prep_desc.metadata,
        )

    lifecycle_cfg = (
        raw_lifecycle_config
        if raw_lifecycle_config is not None
        else {
            "validation_config": {},
            "training_config": {"lr": 0.05, "epochs": 3},
            "evaluation_config": {},
            "preprocessing_config": preprocessing_config,
        }
    )
    state.workflows[workflow_id] = Workflow(
        id=workflow_id,
        source_dataset_version_id=source_id,
        evaluation_dataset_version_id=eval_id,
        plugin_registration_id=reg_id,
        quality_gate_policy_id=policy_id,
        lifecycle_config=lifecycle_cfg,
        initiated_by=actor.actor_id,
        state=workflow_state,
        created_at=now,
        started_at=now if workflow_state is not WorkflowState.CREATED else None,
        completed_at=None,
        failure_reason=None,
        metadata_={"experiment": "wp02-a"},
    )
    if with_validation:
        state.validations[workflow_id] = ValidationResult(
            id=uuid.uuid4(),
            workflow_id=workflow_id,
            valid=valid_validation,
            violations=[] if valid_validation else ["corrupt"],
            warnings=[],
            summary="valid" if valid_validation else "invalid",
            created_at=now,
            metadata_={},
        )
    return state, actor, workflow_id


def test_r1_option2_malformed_config_anti_bypass_and_coordinator(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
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
            code=TrainingFailureCode.CONTEXT_INVALID,
            stage="TRAINING",
            message=TrainingErrorInfo.for_code(TrainingFailureCode.CONTEXT_INVALID).message,
        ),
        metadata={},
    )
    with pytest.raises(ValidationError, match="Valid lifecycle configuration"):
        TrainingInvalidConfigurationOutcome(workflow=valid_wf)

    store = LocalArtifactStore(tmp_path / "artifacts")
    state, actor, wf_id = _seed_state(store, raw_lifecycle_config={"corrupt": 1})
    _install_fakes(monkeypatch, state)
    coord = ModelTrainingCoordinator(
        _sessions(state), store, capability_verifier=_default_verifier()
    )
    outcome = coord.execute_training(wf_id, actor)
    assert isinstance(outcome, TrainingInvalidConfigurationOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.stage == "TRAINING"
    assert outcome.workflow.failure_reason.code is TrainingFailureCode.CONTEXT_INVALID
    assert outcome.workflow.lifecycle_config == {"corrupt": 1}
    assert state.training_runs == {}
    assert state.model_versions == {}


def test_prerequisites_authorization_and_invocation_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    state, actor, wf_id = _seed_state(store)
    _install_fakes(monkeypatch, state)
    coord = ModelTrainingCoordinator(
        _sessions(state), store, capability_verifier=_default_verifier()
    )

    reviewer = ActorContext(actor_id=actor.actor_id, roles=frozenset({Role.REVIEWER}))
    before_tx = state.tx_count
    with pytest.raises(AuthorizationError):
        coord.execute_training(wf_id, reviewer)
    assert state.tx_count == before_tx

    with pytest.raises(WorkflowNotFoundError):
        coord.execute_training(uuid.uuid4(), actor)
    with pytest.raises(WorkflowOwnershipError):
        coord.execute_training(
            wf_id, ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
        )

    for bad_state in (WorkflowState.CREATED,):
        s_bad, act_bad, wf_bad = _seed_state(store, workflow_state=bad_state)
        _install_fakes(monkeypatch, s_bad)
        with pytest.raises(TrainingNotAllowedError):
            ModelTrainingCoordinator(
                _sessions(s_bad), store, capability_verifier=_default_verifier()
            ).execute_training(wf_bad, act_bad)

    s_noval, act_noval, wf_noval = _seed_state(store, with_validation=False)
    _install_fakes(monkeypatch, s_noval)
    with pytest.raises(TrainingNotAllowedError):
        ModelTrainingCoordinator(
            _sessions(s_noval), store, capability_verifier=_default_verifier()
        ).execute_training(wf_noval, act_noval)

    s_noprep, act_noprep, wf_noprep = _seed_state(
        store, preprocessing_config={"resize": 16}, seed_prepared_artifact=False
    )
    _install_fakes(monkeypatch, s_noprep)
    with pytest.raises(TrainingNotAllowedError):
        ModelTrainingCoordinator(
            _sessions(s_noprep), store, capability_verifier=_default_verifier()
        ).execute_training(wf_noprep, act_noprep)

    # Re-entrant same-workflow and exhausted capacity guards.
    s_guard, act_guard, wf_guard = _seed_state(store)
    _install_fakes(monkeypatch, s_guard)
    guarded_coord: ModelTrainingCoordinator | None = None

    class ReentrantPlugin(_StagingDemoTrainingPlugin):
        def train(self, input: TrainingInput) -> TrainingOutput:
            assert guarded_coord is not None
            with pytest.raises(TrainingInProgressError):
                guarded_coord.execute_training(wf_guard, act_guard)
            with pytest.raises(TrainingCapacityError):
                guarded_coord.execute_training(uuid.uuid4(), act_guard)
            return super().train(input)

    guarded_coord = ModelTrainingCoordinator(
        _sessions(s_guard),
        store,
        capability_verifier=_default_verifier(ReentrantPlugin()),
        max_concurrent_invocations=1,
    )
    out = guarded_coord.execute_training(wf_guard, act_guard)
    assert isinstance(out, TrainingExecutionOutcome)
    assert out.model_version is not None


@pytest.mark.parametrize("prep_cfg", [None, {"normalize": True}])
def test_happy_paths_prove_zero_open_sessions_and_strict_lock_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, prep_cfg: dict[str, Any] | None
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    state, actor, wf_id = _seed_state(store, preprocessing_config=prep_cfg)
    _install_fakes(monkeypatch, state)

    observed_sessions: list[tuple[str, int]] = []
    captured_inputs: list[TrainingInput] = []

    class SpyPlugin(_StagingDemoTrainingPlugin):
        def train(self, input: TrainingInput) -> TrainingOutput:
            observed_sessions.append(("train", state.active_sessions))
            captured_inputs.append(input)
            return super().train(input)

    spy_plugin = SpyPlugin()
    real_get = store.get
    real_put = store.put
    real_verify = store.verify

    def wrap_get(ref: str) -> Path:
        observed_sessions.append(("store.get", state.active_sessions))
        return real_get(ref)

    def wrap_verify(ref: str, expected_hash: str) -> bool:
        observed_sessions.append(("store.verify", state.active_sessions))
        return real_verify(ref, expected_hash)

    def wrap_put(src: Any, key: str, metadata: Any = None) -> ArtifactDescriptor:
        observed_sessions.append(("store.put", state.active_sessions))
        return real_put(src, key, metadata=metadata)

    monkeypatch.setattr(store, "get", wrap_get)
    monkeypatch.setattr(store, "verify", wrap_verify)
    monkeypatch.setattr(store, "put", wrap_put)

    def wrap_verifier(cmd: PluginCapabilityVerificationInput) -> ResolvedCapability:
        observed_sessions.append(("verify_capability", state.active_sessions))
        return _default_verifier(spy_plugin)(cmd)

    coord = ModelTrainingCoordinator(_sessions(state), store, capability_verifier=wrap_verifier)
    real_alloc = coord.allocate_training_staging

    def wrap_alloc(*args: Any, **kwargs: Any) -> Any:
        observed_sessions.append(("allocate_staging", state.active_sessions))
        return real_alloc(*args, **kwargs)

    monkeypatch.setattr(coord, "allocate_training_staging", wrap_alloc)

    outcome = coord.execute_training(wf_id, actor)
    assert isinstance(outcome, TrainingExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS
    assert outcome.training_run is not None
    assert outcome.training_run.status is TrainingRunStatus.SUCCEEDED
    assert outcome.model_version is not None
    assert store.verify(
        outcome.model_version.model_artifact_ref, outcome.model_version.model_artifact_hash
    )

    # Zero open DB sessions across EVERY detached step!
    assert all(active == 0 for _, active in observed_sessions)
    step_names = [name for name, _ in observed_sessions]
    assert "allocate_staging" in step_names
    assert "verify_capability" in step_names
    assert "train" in step_names
    assert "store.put" in step_names

    # Effective input check
    assert len(captured_inputs) == 1
    ti = captured_inputs[0]
    if prep_cfg is None:
        assert ti.dataset_ref is not None
        assert ti.prepared_data_ref is None
        assert outcome.training_run.prepared_data_artifact_id is None
    else:
        assert ti.dataset_ref is None
        assert ti.prepared_data_ref is not None
        assert outcome.training_run.prepared_data_artifact_id is not None

    # Strict Workflow -> TrainingRun lock order in Tx2, Tx3, and Tx4!
    assert state.tx_count == 4
    for tx_idx in (2, 3, 4):
        locks = [kind for tx, kind in state.lock_events if tx == tx_idx]
        assert locks == ["workflow", "training_run"]

    # Duplicate invocation rejected with TrainingAlreadyRecordedError.
    with pytest.raises(TrainingAlreadyRecordedError):
        coord.execute_training(wf_id, actor)


def test_tx1_detached_prep_and_tx2_admission_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")

    # 1. Missing source DatasetVersion -> FAILED(INPUT_UNAVAILABLE), zero TrainingRun.
    s1, a1, w1 = _seed_state(store)
    s1.dataset_versions.clear()
    _install_fakes(monkeypatch, s1)
    out1 = ModelTrainingCoordinator(
        _sessions(s1), store, capability_verifier=_default_verifier()
    ).execute_training(w1, a1)
    assert isinstance(out1, TrainingExecutionOutcome)
    assert out1.training_run is None and out1.model_version is None
    assert out1.workflow.failure_reason is not None
    assert out1.workflow.failure_reason.code is TrainingFailureCode.INPUT_UNAVAILABLE

    # 2. Blank source manifest -> CREATED -> FAILED(INPUT_UNAVAILABLE), started_at=None.
    s2, a2, w2 = _seed_state(store, source_manifest_override="   ")
    _install_fakes(monkeypatch, s2)
    out2 = ModelTrainingCoordinator(
        _sessions(s2), store, capability_verifier=_default_verifier()
    ).execute_training(w2, a2)
    assert isinstance(out2, TrainingExecutionOutcome)
    assert out2.training_run is not None
    assert out2.training_run.status is TrainingRunStatus.FAILED
    assert out2.training_run.started_at is None
    assert out2.training_run.error_info is not None
    assert out2.training_run.error_info.code is TrainingFailureCode.INPUT_UNAVAILABLE

    # 3. Staging allocation failure -> PREPARATION_FAILED, started_at=None, lock order preserved.
    s3, a3, w3 = _seed_state(store)
    _install_fakes(monkeypatch, s3)
    coord3 = ModelTrainingCoordinator(_sessions(s3), store, capability_verifier=_default_verifier())
    monkeypatch.setattr(
        coord3,
        "allocate_training_staging",
        lambda *a, **kw: (_ for _ in ()).throw(ArtifactStorageIOError("disk error")),
    )
    out3 = coord3.execute_training(w3, a3)
    assert isinstance(out3, TrainingExecutionOutcome)
    assert out3.training_run is not None and out3.training_run.error_info is not None
    assert out3.training_run.error_info.code is TrainingFailureCode.PREPARATION_FAILED
    assert [k for tx, k in s3.lock_events if tx == 2] == ["workflow", "training_run"]

    # 4. Snapshot verifier failure -> PLUGIN_UNAVAILABLE.
    s4, a4, w4 = _seed_state(store)
    _install_fakes(monkeypatch, s4)
    out4 = ModelTrainingCoordinator(
        _sessions(s4),
        store,
        capability_verifier=lambda _c: (_ for _ in ()).throw(
            PluginArtifactIntegrityError("python://bad", "tampered")
        ),
    ).execute_training(w4, a4)
    assert isinstance(out4, TrainingExecutionOutcome)
    assert out4.training_run is not None and out4.training_run.error_info is not None
    assert out4.training_run.error_info.code is TrainingFailureCode.PLUGIN_UNAVAILABLE

    # 5. Plugin disabled before Tx2 -> train() NEVER called, FAILED(PLUGIN_UNAVAILABLE).
    s5, a5, w5 = _seed_state(store)
    _install_fakes(monkeypatch, s5)
    reg5_id = s5.workflows[w5].plugin_registration_id
    train_called = False

    class NeverTrainPlugin(_StagingDemoTrainingPlugin):
        def train(self, input: TrainingInput) -> TrainingOutput:
            nonlocal train_called
            train_called = True
            raise AssertionError("Disabled plugin must never execute train()")

    def disable_before_tx2(cmd: PluginCapabilityVerificationInput) -> ResolvedCapability:
        s5.registrations[reg5_id] = s5.registrations[reg5_id].model_copy(
            update={"status": PluginStatus.DISABLED}
        )
        return _default_verifier(NeverTrainPlugin())(cmd)

    out5 = ModelTrainingCoordinator(
        _sessions(s5), store, capability_verifier=disable_before_tx2
    ).execute_training(w5, a5)
    assert train_called is False
    assert isinstance(out5, TrainingExecutionOutcome)
    assert out5.training_run is not None and out5.training_run.started_at is None
    assert out5.training_run.error_info is not None
    assert out5.training_run.error_info.code is TrainingFailureCode.PLUGIN_UNAVAILABLE
    assert out5.model_version is None

    # 6. Source DatasetVersion drift before Tx2 -> TrainingContextChangedError.
    s6, a6, w6 = _seed_state(store)
    _install_fakes(monkeypatch, s6)
    src6_id = s6.workflows[w6].source_dataset_version_id

    def drift_source(cmd: PluginCapabilityVerificationInput) -> ResolvedCapability:
        s6.dataset_versions[src6_id] = s6.dataset_versions[src6_id].model_copy(
            update={"content_identity": "drifted"}
        )
        return _default_verifier()(cmd)

    with pytest.raises(TrainingContextChangedError):
        ModelTrainingCoordinator(
            _sessions(s6), store, capability_verifier=drift_source
        ).execute_training(w6, a6)


def test_training_failures_and_registration_failures_preserve_succeeded_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")

    # 1. Plugin raises RuntimeError -> EXECUTION_FAILED, sanitized message, zero ModelVersion.
    class ExplodingPlugin(_StagingDemoTrainingPlugin):
        def train(self, input: TrainingInput) -> TrainingOutput:
            raise RuntimeError("sensitive internal path /credentials/key")

    s1, a1, w1 = _seed_state(store)
    _install_fakes(monkeypatch, s1)
    out1 = ModelTrainingCoordinator(
        _sessions(s1), store, capability_verifier=_default_verifier(ExplodingPlugin())
    ).execute_training(w1, a1)
    assert isinstance(out1, TrainingExecutionOutcome)
    assert out1.workflow.state is WorkflowState.FAILED
    assert out1.workflow.failure_reason is not None
    assert out1.workflow.failure_reason.stage == "TRAINING"
    assert out1.workflow.failure_reason.code is TrainingFailureCode.EXECUTION_FAILED
    assert "sensitive" not in out1.workflow.failure_reason.model_dump_json()
    assert out1.training_run is not None and out1.training_run.status is TrainingRunStatus.FAILED
    assert out1.model_version is None
    assert s1.model_versions == {}

    # 2. Plugin returns non-DTO -> OUTPUT_INVALID, zero ModelVersion.
    class BadOutputPlugin(_StagingDemoTrainingPlugin):
        def train(self, input: TrainingInput) -> Any:
            return {"not": "TrainingOutput"}

    s2, a2, w2 = _seed_state(store)
    _install_fakes(monkeypatch, s2)
    out2 = ModelTrainingCoordinator(
        _sessions(s2), store, capability_verifier=_default_verifier(BadOutputPlugin())
    ).execute_training(w2, a2)
    assert isinstance(out2, TrainingExecutionOutcome)
    assert out2.training_run is not None and out2.training_run.error_info is not None
    assert out2.training_run.error_info.code is TrainingFailureCode.OUTPUT_INVALID
    assert out2.model_version is None

    # 3. Plugin succeeds in Tx3, but returns foreign/missing candidate ref ->
    #    TrainingRun=SUCCEEDED preserved, zero ModelVersion, Workflow=FAILED(MODEL_REGISTRATION)!
    class MissingCandidatePlugin(_StagingDemoTrainingPlugin):
        def train(self, input: TrainingInput) -> TrainingOutput:
            target = input.run_context["output_target"]
            assert isinstance(target, dict)
            # Do NOT write file to local_path!
            return TrainingOutput(
                produced_model_artifact=ArtifactDescriptor(
                    artifact_ref=str(target["artifact_ref"]),
                    artifact_hash="sha256:" + "9" * 64,
                ),
                training_summary="forgot to write weights",
                training_metrics={"loss": 0.2},
            )

    s3, a3, w3 = _seed_state(store)
    _install_fakes(monkeypatch, s3)
    out3 = ModelTrainingCoordinator(
        _sessions(s3), store, capability_verifier=_default_verifier(MissingCandidatePlugin())
    ).execute_training(w3, a3)
    assert isinstance(out3, TrainingExecutionOutcome)
    assert out3.training_run is not None
    assert out3.training_run.status is TrainingRunStatus.SUCCEEDED
    assert out3.model_version is None
    assert s3.model_versions == {}
    assert out3.workflow.state is WorkflowState.FAILED
    assert out3.workflow.failure_reason is not None
    assert out3.workflow.failure_reason.stage == "MODEL_REGISTRATION"
    assert out3.workflow.failure_reason.code is ModelRegistrationFailureCode.ARTIFACT_INVALID
    assert (
        out3.workflow.failure_reason.message
        == ModelRegistrationErrorInfo.for_code(
            ModelRegistrationFailureCode.ARTIFACT_INVALID
        ).message
    )

    # 4. LocalArtifactStore.put raises ArtifactCollisionError ->
    #    TrainingRun=SUCCEEDED preserved, zero ModelVersion, PUBLICATION_FAILED!
    store4 = LocalArtifactStore(tmp_path / "artifacts4")
    s4, a4, w4 = _seed_state(store4)
    _install_fakes(monkeypatch, s4)
    monkeypatch.setattr(
        store4,
        "put",
        lambda *a, **kw: (_ for _ in ()).throw(ArtifactCollisionError("collision")),
    )
    out4 = ModelTrainingCoordinator(
        _sessions(s4), store4, capability_verifier=_default_verifier()
    ).execute_training(w4, a4)
    assert isinstance(out4, TrainingExecutionOutcome)
    assert out4.training_run is not None
    assert out4.training_run.status is TrainingRunStatus.SUCCEEDED
    assert out4.model_version is None
    assert out4.workflow.failure_reason is not None
    assert out4.workflow.failure_reason.stage == "MODEL_REGISTRATION"
    assert out4.workflow.failure_reason.code is ModelRegistrationFailureCode.PUBLICATION_FAILED

    # 5. register_model_version raises ModelLifecycleError ->
    #    Tx4 rolls back and records REGISTRATION_FAILED while preserving TrainingRun=SUCCEEDED!
    store5 = LocalArtifactStore(tmp_path / "artifacts5")
    s5, a5, w5 = _seed_state(store5)
    s5.fail_register_with = ModelRegistrationNotEligibleError("injected registration failure")
    _install_fakes(monkeypatch, s5)
    out5 = ModelTrainingCoordinator(
        _sessions(s5), store5, capability_verifier=_default_verifier()
    ).execute_training(w5, a5)
    assert isinstance(out5, TrainingExecutionOutcome)
    assert out5.training_run is not None
    assert out5.training_run.status is TrainingRunStatus.SUCCEEDED
    assert out5.model_version is None
    assert s5.model_versions == {}
    assert out5.workflow.failure_reason is not None
    assert out5.workflow.failure_reason.stage == "MODEL_REGISTRATION"
    assert out5.workflow.failure_reason.code is ModelRegistrationFailureCode.REGISTRATION_FAILED

    # 6. Post-Tx2 plugin disable allows Tx3 + Tx4 completion; Tx4 SQLAlchemyError rollback
    #    retains TrainingRun=SUCCEEDED and zero ModelVersion.
    store6 = LocalArtifactStore(tmp_path / "artifacts6")
    s6, a6, w6 = _seed_state(store6)
    _install_fakes(monkeypatch, s6)
    reg6_id = s6.workflows[w6].plugin_registration_id

    def disable_after_tx2(tx_idx: int) -> None:
        if tx_idx == 2:
            s6.registrations[reg6_id] = s6.registrations[reg6_id].model_copy(
                update={"status": PluginStatus.DISABLED}
            )

    s6.after_commit = disable_after_tx2
    out6 = ModelTrainingCoordinator(
        _sessions(s6), store6, capability_verifier=_default_verifier()
    ).execute_training(w6, a6)
    assert isinstance(out6, TrainingExecutionOutcome)
    assert out6.model_version is not None
    assert out6.workflow.state is WorkflowState.IN_PROGRESS

    store7 = LocalArtifactStore(tmp_path / "artifacts7")
    s7, a7, w7 = _seed_state(store7)
    _install_fakes(monkeypatch, s7)
    s7.on_commit = lambda tx_idx: (
        (_ for _ in ()).throw(SQLAlchemyError("tx4 commit lost")) if tx_idx == 4 else None
    )
    with pytest.raises(SQLAlchemyError, match="tx4 commit lost"):
        ModelTrainingCoordinator(
            _sessions(s7), store7, capability_verifier=_default_verifier()
        ).execute_training(w7, a7)
    assert s7.model_versions == {}
    assert next(iter(s7.training_runs.values())).status is TrainingRunStatus.SUCCEEDED
    assert len(list((store7.root / "models" / str(w7)).rglob("model.bin"))) == 1
    # Tx4 rollback discards MODEL_VERSION_REGISTERED while keeping Tx2/Tx3 events.
    from ai_lifecycle.audit_provenance.events import AuditEventType

    assert [e.event_type for e in s7.audit_events] == [
        AuditEventType.TRAINING_STARTED,
        AuditEventType.TRAINING_COMPLETED,
    ]
    assert [e.event_type for e in s6.audit_events] == [
        AuditEventType.TRAINING_STARTED,
        AuditEventType.TRAINING_COMPLETED,
        AuditEventType.MODEL_VERSION_REGISTERED,
    ]
    assert s6.audit_events[-1].details["workflow_id"] == str(w6)
    assert [e.event_type for e in s5.audit_events] == [
        AuditEventType.TRAINING_STARTED,
        AuditEventType.TRAINING_COMPLETED,
        AuditEventType.MODEL_REGISTRATION_FAILED,
    ]


def test_training_coordinator_shares_module_guard_and_removes_dead_param(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import inspect
    from threading import Event

    # CORE-16: dead allow_synthetic_fake_artifacts parameter removed.
    assert (
        "allow_synthetic_fake_artifacts"
        not in inspect.signature(ModelTrainingCoordinator.__init__).parameters
    )

    # CORE-10: two distinct coordinator instances share the module-level _INVOCATIONS guard.
    store = LocalArtifactStore(tmp_path / "artifacts_cross")
    state, actor, wf_id = _seed_state(store)
    _install_fakes(monkeypatch, state)
    entered, release = Event(), Event()
    real_plugin = _StagingDemoTrainingPlugin()

    class BlockingPlugin(_StagingDemoTrainingPlugin):
        def train(self, input: TrainingInput) -> TrainingOutput:
            entered.set()
            assert release.wait(5)
            return real_plugin.train(input)

    coord_a = ModelTrainingCoordinator(
        _sessions(state), store, capability_verifier=_default_verifier(BlockingPlugin())
    )
    coord_b = ModelTrainingCoordinator(
        _sessions(state), store, capability_verifier=_default_verifier(real_plugin)
    )
    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(coord_a.execute_training, wf_id, actor)
        try:
            assert entered.wait(5)
            with pytest.raises(TrainingInProgressError):
                coord_b.execute_training(wf_id, actor)
        finally:
            release.set()
        outcome = future.result(timeout=5)
    assert isinstance(outcome, TrainingExecutionOutcome)
    assert outcome.model_version is not None
