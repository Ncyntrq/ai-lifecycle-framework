"""Offline unit tests for W2-B 5-version plugin coexistence & coordinator integration.

Per W2B-D5, kept in a dedicated module with zero overlap with W2-A's
``test_model_evaluation_coordinator.py``.

Verifies:
1. Simultaneous ``verify_capability_snapshot()`` coexistence across all 5 real
   plugin releases (``primary-cv-classifier`` 1.0.0 + 1.0.1 and
   ``secondary-bbox-detector`` 1.0.0 + 1.0.1 + 1.0.2).
2. ``DomainValidationCoordinator`` maps ``PLG-02`` empty/malformed/traversal
   manifests on ``primary_cv_v1_0_1`` and ``secondary_detection_v1_0_2`` to
   ``ValidationResult(valid=False)`` + ``WorkflowState.VALIDATION_FAILED``
   (NEVER technical ``WorkflowState.FAILED``).
3. ``ModelEvaluationCoordinator`` maps ``PLG-03``/``PLG-04`` corrupt weights and
   malformed/empty evaluation data on ``primary_cv_v1_0_1`` and
   ``secondary_detection_v1_0_2`` to ``EvaluationRunStatus.FAILED`` +
   ``WorkflowState.FAILED`` (``EvaluationFailureCode.EXECUTION_FAILED``).
"""

from __future__ import annotations

import copy
import json
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pytest
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.dataset import (
    PreparedDataArtifactSnapshot,
    PreprocessingOperationSnapshot,
)
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    PluginCapability,
    PreprocessingInput,
    TrainingInput,
)
from ai_lifecycle.evaluation import (
    CompleteEvaluationCommand,
    CreateEvaluationRunCommand,
    EvaluationCompletion,
    EvaluationFailureCode,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    FailEvaluationCommand,
    MarkEvaluationRunningCommand,
    QualityGatePolicySnapshot,
    QualityGatePolicyStatus,
    QualityGateResultSnapshot,
)
from ai_lifecycle.infrastructure import LocalArtifactStore
from ai_lifecycle.model_lifecycle import (
    ModelVersionNotFoundError,
    ModelVersionSnapshot,
    ProducedModelArtifactEvidence,
    TrainingRunSnapshot,
    TrainingRunStatus,
)
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    PluginRegistrationSnapshot,
    ResolvePluginCapabilityCommand,
    verify_capability_snapshot,
)
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.errors import PluginRegistrationNotFoundError
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.workflow import evaluation as evaluation_module
from ai_lifecycle.workflow import validation as validation_module
from ai_lifecycle.workflow.evaluation import ModelEvaluationCoordinator
from ai_lifecycle.workflow.evaluation_contracts import EvaluationExecutionOutcome
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.state import WorkflowState
from ai_lifecycle.workflow.validation import DomainValidationCoordinator

PRIMARY_100_REF = "python://ai_lifecycle_plugins.primary_cv:plugin"
PRIMARY_101_REF = "python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin"
DETECTION_100_REF = "python://ai_lifecycle_plugins.secondary_detection:plugin"
DETECTION_101_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin"
DETECTION_102_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin"


# ---------------------------------------------------------------------------
# 1. Simultaneous 5-version coexistence
# ---------------------------------------------------------------------------


def test_w2b_five_version_coexistence_verify_capability_snapshot() -> None:
    """All 5 real plugin releases verify and resolve simultaneously with distinct hashes."""
    loader = LocalPythonPluginLoader()
    hasher = LocalPluginArtifactHasher()
    now = datetime.now(UTC)
    actor_id = uuid.uuid4()

    expected_specs = [
        (
            PRIMARY_100_REF,
            "primary-cv-classifier",
            "1.0.0",
            "sha256:43cd33c34c207ee457c57649c1185f5759b1471450b3275cc32b5fe757b2113b",
        ),
        (PRIMARY_101_REF, "primary-cv-classifier", "1.0.1", None),
        (
            DETECTION_100_REF,
            "secondary-bbox-detector",
            "1.0.0",
            "sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1",
        ),
        (
            DETECTION_101_REF,
            "secondary-bbox-detector",
            "1.0.1",
            "sha256:1cc77b75db7043487ebf6d95a6d4e5f8bc0a2e9701235e11a46aa86e390505c7",
        ),
        (DETECTION_102_REF, "secondary-bbox-detector", "1.0.2", None),
    ]

    seen_hashes: set[str] = set()
    for ref, plugin_id, version, pinned_hash in expected_specs:
        plug: Any = loader.load(ref)
        art_hash = hasher.hash_reference(ref)
        if pinned_hash is not None:
            assert art_hash == pinned_hash
        assert art_hash not in seen_hashes
        seen_hashes.add(art_hash)

        reg = PluginRegistrationSnapshot(
            id=uuid.uuid4(),
            plugin_id=plug.metadata.plugin_id,
            version=plug.metadata.version,
            name=plug.metadata.name,
            domain_type=plug.metadata.domain_type,
            capabilities=plug.metadata.capabilities,
            artifact_ref=ref,
            artifact_hash=art_hash,
            registration_metadata={},
            validation_status=PluginValidationStatus.VALID,
            status=PluginStatus.ACTIVE,
            registered_at=now,
            registered_by=actor_id,
        )
        assert reg.plugin_id == plugin_id
        assert reg.version == version

        for cap in (PluginCapability.VALIDATION, PluginCapability.EVALUATION):
            resolved = verify_capability_snapshot(
                PluginCapabilityVerificationInput.from_registration(
                    reg,
                    ResolvePluginCapabilityCommand(
                        plugin_id=plugin_id,
                        version=version,
                        required_capability=cap,
                    ),
                )
            )
            assert resolved.plugin_id == plugin_id
            assert resolved.version == version
            assert resolved.capability_type is cap

    assert len(seen_hashes) == 5


# ---------------------------------------------------------------------------
# 2. Offline Coordinator State Harness (No DB Connection Required)
# ---------------------------------------------------------------------------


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


class _CoordinatorState:
    def __init__(self) -> None:
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.validations: dict[uuid.UUID, ValidationResult] = {}
        self.dataset_versions: dict[uuid.UUID, DatasetVersionSnapshot] = {}
        self.prep_operations: dict[uuid.UUID, PreprocessingOperationSnapshot] = {}
        self.prep_artifacts: dict[uuid.UUID, PreparedDataArtifactSnapshot] = {}
        self.training_runs: dict[uuid.UUID, TrainingRunSnapshot] = {}
        self.model_versions: dict[uuid.UUID, ModelVersionSnapshot] = {}
        self.registrations: dict[uuid.UUID, PluginRegistrationSnapshot] = {}
        self.policies: dict[uuid.UUID, QualityGatePolicySnapshot] = {}
        self.eval_runs: dict[uuid.UUID, EvaluationRunSnapshot] = {}
        self.eval_results: dict[uuid.UUID, EvaluationResultSnapshot] = {}
        self.gate_results: dict[uuid.UUID, QualityGateResultSnapshot] = {}


class _FakeSession:
    def __init__(self, state: _CoordinatorState) -> None:
        self.state = state
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.validations: dict[uuid.UUID, ValidationResult] = {}
        self.eval_runs: dict[uuid.UUID, EvaluationRunSnapshot] = {}
        self.eval_results: dict[uuid.UUID, EvaluationResultSnapshot] = {}
        self.gate_results: dict[uuid.UUID, QualityGateResultSnapshot] = {}

    def __enter__(self) -> _FakeSession:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None

    @contextmanager
    def begin(self) -> Any:
        self.workflows = {k: _clone_workflow(v) for k, v in self.state.workflows.items()}
        self.validations = {k: _clone_validation(v) for k, v in self.state.validations.items()}
        self.eval_runs = dict(self.state.eval_runs)
        self.eval_results = dict(self.state.eval_results)
        self.gate_results = dict(self.state.gate_results)
        yield self
        self.state.workflows = self.workflows
        self.state.validations = self.validations
        self.state.eval_runs = self.eval_runs
        self.state.eval_results = self.eval_results
        self.state.gate_results = self.gate_results

    def flush(self) -> None:
        for res in self.validations.values():
            if res.id is None:
                res.id = uuid.uuid4()
            if res.created_at is None:
                res.created_at = datetime.now(UTC)


def _session_factory(state: _CoordinatorState) -> Any:
    def _make() -> Session:
        return cast(Session, _FakeSession(state))

    return _make


def _install_validation_fakes(monkeypatch: pytest.MonkeyPatch, state: _CoordinatorState) -> None:
    class FakeWorkflowRepo:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def get(self, workflow_id: uuid.UUID) -> Workflow | None:
            return self._s.workflows.get(workflow_id)

        def get_for_update(self, workflow_id: uuid.UUID) -> Workflow | None:
            return self._s.workflows.get(workflow_id)

    class FakeValidationRepo:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def find_by_workflow(self, workflow_id: uuid.UUID) -> ValidationResult | None:
            return self._s.validations.get(workflow_id)

        def add(self, result: ValidationResult) -> None:
            self._s.validations[result.workflow_id] = result

    class FakeDatasetQuery:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def get_dataset_version(self, dv_id: uuid.UUID) -> DatasetVersionSnapshot | None:
            return self._s.state.dataset_versions.get(dv_id)

        def require_dataset_version(self, dv_id: uuid.UUID) -> DatasetVersionSnapshot:
            dv = self._s.state.dataset_versions.get(dv_id)
            if dv is None:
                raise DatasetVersionNotFoundError(dv_id)
            return dv

    class FakePluginQuery:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def get_registration(self, reg_id: uuid.UUID) -> PluginRegistrationSnapshot | None:
            return self._s.state.registrations.get(reg_id)

        def require_registration(self, reg_id: uuid.UUID) -> PluginRegistrationSnapshot:
            reg = self._s.state.registrations.get(reg_id)
            if reg is None:
                raise PluginRegistrationNotFoundError(reg_id)
            return reg

    class FakeAuditCommand:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def record_event(self, command: Any) -> Any:
            return command

    monkeypatch.setattr(validation_module, "WorkflowRepository", FakeWorkflowRepo)
    monkeypatch.setattr(validation_module, "ValidationResultRepository", FakeValidationRepo)
    monkeypatch.setattr(validation_module, "DatasetQueryService", FakeDatasetQuery)
    monkeypatch.setattr(validation_module, "PluginRegistryQueryService", FakePluginQuery)
    monkeypatch.setattr(validation_module, "AuditCommandService", FakeAuditCommand)


def _install_eval_fakes(monkeypatch: pytest.MonkeyPatch, state: _CoordinatorState) -> None:
    class FakeWorkflowRepo:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def get_for_update(self, workflow_id: uuid.UUID) -> Workflow | None:
            return self._s.workflows.get(workflow_id)

    class FakeValidationRepo:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def find_by_workflow(self, workflow_id: uuid.UUID) -> ValidationResult | None:
            return self._s.validations.get(workflow_id)

    class FakeDatasetQuery:
        def __init__(self, session: _FakeSession) -> None:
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
            for op in self._s.state.prep_operations.values():
                if op.workflow_id == workflow_id:
                    return op
            return None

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
            for art in self._s.state.prep_artifacts.values():
                if art.preprocessing_operation_id == op_id:
                    return art
            return None

    class FakeModelQuery:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def find_training_run_by_workflow(
            self, workflow_id: uuid.UUID
        ) -> TrainingRunSnapshot | None:
            for tr in self._s.state.training_runs.values():
                if tr.workflow_id == workflow_id:
                    return tr
            return None

        def find_model_version_by_training_run(
            self, tr_id: uuid.UUID
        ) -> ModelVersionSnapshot | None:
            for mv in self._s.state.model_versions.values():
                if mv.training_run_id == tr_id:
                    return mv
            return None

        def get_model_version(self, mv_id: uuid.UUID) -> ModelVersionSnapshot | None:
            return self._s.state.model_versions.get(mv_id)

        def require_model_version(self, mv_id: uuid.UUID) -> ModelVersionSnapshot:
            mv = self.get_model_version(mv_id)
            if mv is None:
                raise ModelVersionNotFoundError(mv_id)
            return mv

    class FakePluginQuery:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def get_registration(self, reg_id: uuid.UUID) -> PluginRegistrationSnapshot | None:
            return self._s.state.registrations.get(reg_id)

        def require_registration(self, reg_id: uuid.UUID) -> PluginRegistrationSnapshot:
            reg = self.get_registration(reg_id)
            if reg is None:
                raise PluginRegistrationNotFoundError(reg_id)
            return reg

    class FakeEvaluationQuery:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def find_evaluation_run_by_workflow(
            self, workflow_id: uuid.UUID
        ) -> EvaluationRunSnapshot | None:
            for run in self._s.eval_runs.values():
                if run.workflow_id == workflow_id:
                    return run
            return None

        def find_evaluation_result_by_run(
            self, run_id: uuid.UUID
        ) -> EvaluationResultSnapshot | None:
            for res in self._s.eval_results.values():
                if res.evaluation_run_id == run_id:
                    return res
            return None

        def find_quality_gate_result_by_evaluation_result(
            self, res_id: uuid.UUID
        ) -> QualityGateResultSnapshot | None:
            for gate in self._s.gate_results.values():
                if gate.evaluation_result_id == res_id:
                    return gate
            return None

    class FakeEvaluationCommand:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def create_evaluation_run(
            self, command: CreateEvaluationRunCommand
        ) -> EvaluationRunSnapshot:
            run = EvaluationRunSnapshot(
                id=uuid.uuid4(),
                workflow_id=command.workflow_id,
                model_version_id=command.model_version_id,
                evaluation_dataset_version_id=command.evaluation_dataset_version_id,
                prepared_data_artifact_id=command.prepared_data_artifact_id,
                plugin_registration_id=command.plugin_registration_id,
                evaluation_config=json_object_value(command.evaluation_config),
                metadata=json_object_value(command.metadata),
                status=EvaluationRunStatus.CREATED,
                started_at=None,
                completed_at=None,
                error_info=None,
            )
            self._s.eval_runs[run.id] = run
            return run

        def mark_evaluation_running(
            self, command: MarkEvaluationRunningCommand
        ) -> EvaluationRunSnapshot:
            run = self._s.eval_runs[command.evaluation_run_id]
            updated = run.model_copy(
                update={"status": EvaluationRunStatus.RUNNING, "started_at": datetime.now(UTC)}
            )
            self._s.eval_runs[run.id] = updated
            return updated

        def fail_evaluation(self, command: FailEvaluationCommand) -> EvaluationRunSnapshot:
            run = self._s.eval_runs[command.evaluation_run_id]
            updated = EvaluationRunSnapshot.model_validate(
                run.model_copy(
                    update={
                        "status": EvaluationRunStatus.FAILED,
                        "completed_at": datetime.now(UTC),
                        "error_info": command.error_info,
                    }
                )
            )
            self._s.eval_runs[run.id] = updated
            return updated

        def complete_evaluation(self, command: CompleteEvaluationCommand) -> EvaluationCompletion:
            run = self._s.eval_runs[command.evaluation_run_id]
            now = datetime.now(UTC)
            updated_run = EvaluationRunSnapshot.model_validate(
                run.model_copy(
                    update={"status": EvaluationRunStatus.SUCCEEDED, "completed_at": now}
                )
            )
            res = EvaluationResultSnapshot(
                id=uuid.uuid4(),
                evaluation_run_id=run.id,
                metrics=dict(command.metrics),
                summary=command.summary,
                artifact_refs=command.artifact_refs,
                created_at=now,
                metadata=dict(command.output_metadata),
            )
            self._s.eval_runs[run.id] = updated_run
            self._s.eval_results[res.id] = res
            return EvaluationCompletion(evaluation_run=updated_run, evaluation_result=res)

    class FakeAuditCommand:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def record_event(self, command: Any) -> Any:
            return command

    monkeypatch.setattr(evaluation_module, "WorkflowRepository", FakeWorkflowRepo)
    monkeypatch.setattr(evaluation_module, "ValidationResultRepository", FakeValidationRepo)
    monkeypatch.setattr(evaluation_module, "DatasetQueryService", FakeDatasetQuery)
    monkeypatch.setattr(evaluation_module, "ModelLifecycleQueryService", FakeModelQuery)
    monkeypatch.setattr(evaluation_module, "PluginRegistryQueryService", FakePluginQuery)
    monkeypatch.setattr(evaluation_module, "EvaluationQueryService", FakeEvaluationQuery)
    monkeypatch.setattr(evaluation_module, "EvaluationCommandService", FakeEvaluationCommand)
    monkeypatch.setattr(evaluation_module, "AuditCommandService", FakeAuditCommand)


# ---------------------------------------------------------------------------
# 3. DomainValidationCoordinator -> VALIDATION_FAILED on PLG-02 inputs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("plugin_ref", [PRIMARY_101_REF, DETECTION_102_REF])
@pytest.mark.parametrize(
    "case_name",
    ["empty_samples", "malformed_json_root", "path_traversal", "missing_label"],
)
def test_w2b_validation_coordinator_maps_plg02_to_validation_failed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    plugin_ref: str,
    case_name: str,
) -> None:
    """PLG-02 bad datasets yield ValidationResult(valid=False) + VALIDATION_FAILED (not FAILED)."""
    loader = LocalPythonPluginLoader()
    hasher = LocalPluginArtifactHasher()
    plug: Any = loader.load(plugin_ref)
    art_hash = hasher.hash_reference(plugin_ref)

    (tmp_path / "secret.pgm").write_bytes(b"P5\n8 8\n255\n" + b"\x77" * 64)
    ds_dir = tmp_path / "ds"
    (ds_dir / "images").mkdir(parents=True)
    (ds_dir / "images" / "ok.pgm").write_bytes(b"P5\n8 8\n255\n" + b"\x55" * 64)
    manifest_path = ds_dir / "manifest.json"

    if case_name == "empty_samples":
        manifest_path.write_text(
            json.dumps({"classes": ["target"], "samples": []}), encoding="utf-8"
        )
    elif case_name == "malformed_json_root":
        manifest_path.write_text("[1, 2, 3]", encoding="utf-8")
    elif case_name == "path_traversal":
        manifest_path.write_text(
            json.dumps(
                {
                    "classes": ["target"],
                    "samples": [
                        {
                            "sample_id": "s0",
                            "label": "target",
                            "image_ref": "../secret.pgm",
                            "boxes": [
                                {
                                    "x_min": 0,
                                    "y_min": 0,
                                    "x_max": 4,
                                    "y_max": 4,
                                    "class_label": "target",
                                }
                            ],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
    else:
        manifest_path.write_text(
            json.dumps(
                {
                    "classes": ["target"],
                    "samples": [
                        {
                            "sample_id": "s0",
                            "image_ref": "images/ok.pgm",
                            "boxes": [{"x_min": 0, "y_min": 0, "x_max": 4, "y_max": 4}],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )

    state = _CoordinatorState()
    actor = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    now = datetime.now(UTC)
    dv_id = uuid.uuid4()
    reg_id = uuid.uuid4()
    wf_id = uuid.uuid4()

    reg = PluginRegistrationSnapshot(
        id=reg_id,
        plugin_id=plug.metadata.plugin_id,
        version=plug.metadata.version,
        name=plug.metadata.name,
        domain_type=plug.metadata.domain_type,
        capabilities=plug.metadata.capabilities,
        artifact_ref=plugin_ref,
        artifact_hash=art_hash,
        registration_metadata={},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=now,
        registered_by=actor.actor_id,
    )
    state.registrations[reg_id] = reg
    state.dataset_versions[dv_id] = DatasetVersionSnapshot(
        id=dv_id,
        dataset_id=uuid.uuid4(),
        version=1,
        manifest_ref=str(manifest_path),
        content_identity="w2b-val-test",
        created_at=now,
        created_by=actor.actor_id,
        metadata={},
    )
    state.workflows[wf_id] = Workflow(
        id=wf_id,
        source_dataset_version_id=dv_id,
        evaluation_dataset_version_id=dv_id,
        plugin_registration_id=reg_id,
        quality_gate_policy_id=uuid.uuid4(),
        lifecycle_config={
            "validation_config": {},
            "training_config": {},
            "evaluation_config": {},
            "preprocessing_config": {},
        },
        initiated_by=actor.actor_id,
        state=WorkflowState.IN_PROGRESS,
        created_at=now,
        started_at=now,
        completed_at=None,
        failure_reason=None,
        metadata_={},
    )

    _install_validation_fakes(monkeypatch, state)

    coordinator = DomainValidationCoordinator(_session_factory(state))
    outcome = coordinator.execute_validation(wf_id, actor)

    assert outcome.validation_result is not None
    assert outcome.validation_result.valid is False
    assert len(outcome.validation_result.violations) >= 1
    assert outcome.workflow.state is WorkflowState.VALIDATION_FAILED
    assert outcome.workflow.failure_reason is None


# ---------------------------------------------------------------------------
# 4. ModelEvaluationCoordinator -> FAILED on PLG-03 / PLG-04 corrupt inputs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("plugin_ref", [PRIMARY_101_REF, DETECTION_102_REF])
@pytest.mark.parametrize("fault_kind", ["corrupt_weights", "malformed_eval_json", "empty_eval"])
def test_w2b_evaluation_coordinator_maps_plg03_plg04_corrupt_inputs_to_failed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    plugin_ref: str,
    fault_kind: str,
) -> None:
    """PLG-03/04 corrupt weights or bad eval JSON map cleanly to FAILED (never GATE_FAILED)."""
    loader = LocalPythonPluginLoader()
    hasher = LocalPluginArtifactHasher()
    plug: Any = loader.load(plugin_ref)
    art_hash = hasher.hash_reference(plugin_ref)
    store = LocalArtifactStore(tmp_path / "artifacts")

    state = _CoordinatorState()
    actor = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    now = datetime.now(UTC)
    wf_id = uuid.uuid4()
    reg_id = uuid.uuid4()
    policy_id = uuid.uuid4()
    src_dv_id = uuid.uuid4()
    eval_dv_id = uuid.uuid4()
    tr_id = uuid.uuid4()

    # Build a valid dataset and train a valid baseline model first
    raw_dir = tmp_path / "valid_ds"
    (raw_dir / "images").mkdir(parents=True)
    if plugin_ref == PRIMARY_101_REF:
        (raw_dir / "images" / "a.pgm").write_bytes(b"P5\n16 16\n255\n" + b"\x10" * 256)
        (raw_dir / "images" / "b.pgm").write_bytes(b"P5\n16 16\n255\n" + b"\xe0" * 256)
        valid_manifest = raw_dir / "manifest.json"
        valid_manifest.write_text(
            json.dumps(
                {
                    "schema": "primary-cv-v1",
                    "classes": ["class_a", "class_b"],
                    "samples": [
                        {"sample_id": "s0", "label": "class_a", "image_ref": "images/a.pgm"},
                        {"sample_id": "s1", "label": "class_b", "image_ref": "images/b.pgm"},
                    ],
                }
            ),
            encoding="utf-8",
        )
        prep_cfg = {"target_height": 16, "target_width": 16}
    else:
        raster = bytearray([20] * 1024)
        for y in range(6, 20):
            for x in range(6, 20):
                raster[y * 32 + x] = 220
        (raw_dir / "images" / "s0.pgm").write_bytes(b"P5\n32 32\n255\n" + bytes(raster))
        valid_manifest = raw_dir / "manifest.json"
        valid_manifest.write_text(
            json.dumps(
                {
                    "schema": "secondary-detection-v1",
                    "classes": ["target"],
                    "samples": [
                        {
                            "sample_id": "s0",
                            "image_ref": "images/s0.pgm",
                            "boxes": [
                                {
                                    "x_min": 6,
                                    "y_min": 6,
                                    "x_max": 20,
                                    "y_max": 20,
                                    "class_label": "target",
                                }
                            ],
                        }
                    ],
                }
            ),
            encoding="utf-8",
        )
        prep_cfg = {"target_width": 32, "target_height": 32}

    prep_stage = store.allocate_preprocessing_staging(wf_id, uuid.uuid4())
    prep_out = plug.preprocess(
        PreprocessingInput(
            source_data_ref=ArtifactDescriptor(artifact_ref=str(valid_manifest)),
            preprocessing_config=prep_cfg,
            execution_context={
                "output_target": {
                    "artifact_ref": prep_stage.artifact_ref,
                    "local_path": str(prep_stage.local_path),
                }
            },
        )
    )
    store.publish_prepared_artifact(prep_stage, prep_out.prepared_data_ref)

    trained_path = tmp_path / "trained_model.bin"
    plug.train(
        TrainingInput(
            prepared_data_ref=prep_out.prepared_data_ref,
            training_config={},
            run_context={
                "prepared_data_local_path": str(prep_stage.local_path),
                "output_target": {
                    "artifact_ref": "local://tmp/model.bin",
                    "local_path": str(trained_path),
                },
            },
        )
    )
    model_bytes = trained_path.read_bytes()
    if fault_kind == "corrupt_weights":
        model_bytes = model_bytes + b"\x00"  # trailing byte corruption

    sealed_model = store.put(
        model_bytes,
        f"models/{wf_id}/{tr_id}/{uuid.uuid4()}/model.bin",
        metadata={},
    )
    assert sealed_model.artifact_hash is not None

    eval_manifest = tmp_path / "eval_manifest.json"
    if fault_kind == "malformed_eval_json":
        eval_manifest.write_bytes(b"{broken json")
    elif fault_kind == "empty_eval":
        eval_manifest.write_text(json.dumps({"samples": []}), encoding="utf-8")
    else:
        eval_manifest = valid_manifest

    state.dataset_versions[src_dv_id] = DatasetVersionSnapshot(
        id=src_dv_id,
        dataset_id=uuid.uuid4(),
        version=1,
        manifest_ref=str(valid_manifest),
        content_identity="src-v1",
        created_at=now,
        created_by=actor.actor_id,
        metadata={},
    )
    state.dataset_versions[eval_dv_id] = DatasetVersionSnapshot(
        id=eval_dv_id,
        dataset_id=uuid.uuid4(),
        version=2,
        manifest_ref=str(eval_manifest),
        content_identity="eval-v1",
        created_at=now,
        created_by=actor.actor_id,
        metadata={},
    )
    state.registrations[reg_id] = PluginRegistrationSnapshot(
        id=reg_id,
        plugin_id=plug.metadata.plugin_id,
        version=plug.metadata.version,
        name=plug.metadata.name,
        domain_type=plug.metadata.domain_type,
        capabilities=plug.metadata.capabilities,
        artifact_ref=plugin_ref,
        artifact_hash=art_hash,
        registration_metadata={},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=now,
        registered_by=actor.actor_id,
    )
    spec = plug.get_policy()
    state.policies[policy_id] = QualityGatePolicySnapshot(
        id=policy_id,
        policy_key=spec.policy_id,
        version=spec.version,
        source_plugin_registration_id=reg_id,
        conditions=spec.conditions,
        combination_rule=spec.combination_rule,
        status=QualityGatePolicyStatus.ACTIVE,
        created_at=now,
        created_by=actor.actor_id,
    )
    produced = ProducedModelArtifactEvidence(
        artifact_ref=sealed_model.artifact_ref,
        artifact_hash=sealed_model.artifact_hash,
        metadata={},
    )
    state.training_runs[tr_id] = TrainingRunSnapshot.model_validate(
        {
            "id": tr_id,
            "workflow_id": wf_id,
            "source_dataset_version_id": src_dv_id,
            "prepared_data_artifact_id": None,
            "plugin_registration_id": reg_id,
            "training_config": {},
            "status": TrainingRunStatus.SUCCEEDED,
            "started_at": now,
            "completed_at": now,
            "error_info": None,
            "metadata": {
                "completion": {
                    "schema_version": 1,
                    "training_summary": "trained",
                    "training_metrics": {"sample_count": 1.0},
                    "output_metadata": {},
                    "produced_model_artifact": produced.model_dump(mode="json"),
                }
            },
            "training_summary": "trained",
            "training_metrics": {"sample_count": 1.0},
            "output_metadata": {},
            "produced_model_artifact": produced,
        }
    )
    mv_id = uuid.uuid4()
    state.model_versions[mv_id] = ModelVersionSnapshot(
        id=mv_id,
        training_run_id=tr_id,
        model_artifact_ref=sealed_model.artifact_ref,
        model_artifact_hash=sealed_model.artifact_hash,
        created_at=now,
        metadata={},
    )
    state.workflows[wf_id] = Workflow(
        id=wf_id,
        source_dataset_version_id=src_dv_id,
        evaluation_dataset_version_id=eval_dv_id,
        plugin_registration_id=reg_id,
        quality_gate_policy_id=policy_id,
        lifecycle_config={
            "validation_config": {},
            "training_config": {},
            "evaluation_config": {},
            "preprocessing_config": {},
        },
        initiated_by=actor.actor_id,
        state=WorkflowState.IN_PROGRESS,
        created_at=now,
        started_at=now,
        completed_at=None,
        failure_reason=None,
        metadata_={},
    )
    state.validations[wf_id] = ValidationResult(
        id=uuid.uuid4(),
        workflow_id=wf_id,
        valid=True,
        violations=[],
        warnings=[],
        summary="valid",
        created_at=now,
        metadata_={},
    )

    _install_eval_fakes(monkeypatch, state)
    outcome = ModelEvaluationCoordinator(
        _session_factory(state),
        store,
        capability_verifier=verify_capability_snapshot,
    ).execute_evaluation(wf_id, actor)

    assert isinstance(outcome, EvaluationExecutionOutcome)
    assert outcome.evaluation_run is not None
    assert outcome.evaluation_run.status is EvaluationRunStatus.FAILED
    assert outcome.evaluation_run.error_info is not None
    assert outcome.evaluation_run.error_info.code is EvaluationFailureCode.EXECUTION_FAILED
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.code is EvaluationFailureCode.EXECUTION_FAILED
    assert outcome.workflow.failure_reason.stage == "EVALUATION"
    assert outcome.evaluation_result is None
    assert state.eval_results == {}
    assert state.gate_results == {}
