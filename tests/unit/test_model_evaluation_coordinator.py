import copy
import hashlib
import os
import shutil
import stat
import uuid
from collections.abc import Callable
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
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
    CombinationRule,
    ComparisonOperator,
    EvaluationInput,
    EvaluationOutput,
    PluginCapability,
    QualityGateCondition,
)
from ai_lifecycle.evaluation import (
    CompleteEvaluationCommand,
    CreateEvaluationRunCommand,
    DuplicateQualityGateResultError,
    EvaluatedCondition,
    EvaluateQualityGateCommand,
    EvaluationCommandService,
    EvaluationCompletion,
    EvaluationConflictError,
    EvaluationErrorInfo,
    EvaluationFailureCode,
    EvaluationInputProvenanceError,
    EvaluationQueryService,
    EvaluationResultNotFoundError,
    EvaluationResultSnapshot,
    EvaluationRunNotFoundError,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    FailEvaluationCommand,
    MarkEvaluationRunningCommand,
    QualityGateDecision,
    QualityGateEvaluation,
    QualityGateEvaluator,
    QualityGateFailureCode,
    QualityGateMissingMetricError,
    QualityGatePolicyDisabledError,
    QualityGatePolicyNotFoundError,
    QualityGatePolicySnapshot,
    QualityGatePolicyStatus,
    QualityGateResultNotFoundError,
    QualityGateResultSnapshot,
)
from ai_lifecycle.infrastructure import (
    ArtifactIntegrityError,
    ArtifactStorageIOError,
    AssignedEvaluationStaging,
    LocalArtifactStore,
)
from ai_lifecycle.infrastructure import local_artifact_store as store_module
from ai_lifecycle.model_lifecycle import (
    ModelVersionNotFoundError,
    ModelVersionSnapshot,
    ProducedModelArtifactEvidence,
    TrainingRunSnapshot,
    TrainingRunStatus,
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
from ai_lifecycle.workflow import evaluation as evaluation_module
from ai_lifecycle.workflow.errors import (
    EvaluationAlreadyRecordedError,
    EvaluationCapacityError,
    EvaluationContextChangedError,
    EvaluationInProgressError,
    EvaluationNotAllowedError,
    QualityGateAlreadyRecordedError,
    QualityGateNotAllowedError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.evaluation import ModelEvaluationCoordinator
from ai_lifecycle.workflow.evaluation_contracts import (
    EvaluationExecutionOutcome,
    EvaluationInvalidConfigurationOutcome,
    QualityGateExecutionOutcome,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.schemas import WorkflowFailureReason, WorkflowSnapshot
from ai_lifecycle.workflow.state import WorkflowState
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


class InMemoryEvalState:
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
        self.audit_events: list[Any] = []
        self.active_sessions = 0
        self.tx_count = 0
        self.lock_events: list[tuple[int, str]] = []
        self.on_commit: Callable[[int], None] | None = None
        self.fail_complete_evaluation = False


class FakeEvalSession:
    def __init__(self, state: InMemoryEvalState) -> None:
        self.state = state
        self.tx_index = 0
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.validations: dict[uuid.UUID, ValidationResult] = {}
        self.eval_runs: dict[uuid.UUID, EvaluationRunSnapshot] = {}
        self.eval_results: dict[uuid.UUID, EvaluationResultSnapshot] = {}
        self.gate_results: dict[uuid.UUID, QualityGateResultSnapshot] = {}
        self.audit_events: list[Any] = []

    def __enter__(self) -> "FakeEvalSession":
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
        self.eval_runs = dict(self.state.eval_runs)
        self.eval_results = dict(self.state.eval_results)
        self.gate_results = dict(self.state.gate_results)
        self.audit_events = list(self.state.audit_events)
        try:
            yield self
            if self.state.on_commit is not None:
                self.state.on_commit(self.tx_index)
        except BaseException:
            raise
        self.state.workflows = self.workflows
        self.state.validations = self.validations
        self.state.eval_runs = self.eval_runs
        self.state.eval_results = self.eval_results
        self.state.gate_results = self.gate_results
        self.state.audit_events = self.audit_events

    def flush(self) -> None:
        return None


def _install_eval_fakes(monkeypatch: pytest.MonkeyPatch, state: InMemoryEvalState) -> None:
    class FakeWorkflowRepo:
        def __init__(self, session: FakeEvalSession) -> None:
            self._s = session

        def get_for_update(self, workflow_id: uuid.UUID) -> Workflow | None:
            self._s.state.lock_events.append((self._s.tx_index, "workflow"))
            return self._s.workflows.get(workflow_id)

    class FakeValidationRepo:
        def __init__(self, session: FakeEvalSession) -> None:
            self._s = session

        def find_by_workflow(self, workflow_id: uuid.UUID) -> ValidationResult | None:
            return self._s.validations.get(workflow_id)

    class FakeDatasetQuery:
        def __init__(self, session: FakeEvalSession) -> None:
            self._s = session

        def get_dataset_version(
            self, dataset_version_id: uuid.UUID
        ) -> DatasetVersionSnapshot | None:
            return self._s.state.dataset_versions.get(dataset_version_id)

        def require_dataset_version(self, dataset_version_id: uuid.UUID) -> DatasetVersionSnapshot:
            dv = self.get_dataset_version(dataset_version_id)
            if dv is None:
                raise DatasetVersionNotFoundError(dataset_version_id)
            return dv

        def find_preprocessing_operation_by_workflow(
            self, workflow_id: uuid.UUID
        ) -> PreprocessingOperationSnapshot | None:
            for op in self._s.state.prep_operations.values():
                if op.workflow_id == workflow_id:
                    return op
            return None

        def get_preprocessing_operation(
            self, operation_id: uuid.UUID
        ) -> PreprocessingOperationSnapshot | None:
            return self._s.state.prep_operations.get(operation_id)

        def get_prepared_data_artifact(
            self, artifact_id: uuid.UUID
        ) -> PreparedDataArtifactSnapshot | None:
            return self._s.state.prep_artifacts.get(artifact_id)

        def find_prepared_data_artifact_by_operation(
            self, operation_id: uuid.UUID
        ) -> PreparedDataArtifactSnapshot | None:
            for art in self._s.state.prep_artifacts.values():
                if art.preprocessing_operation_id == operation_id:
                    return art
            return None

    class FakeModelQuery:
        def __init__(self, session: FakeEvalSession) -> None:
            self._s = session

        def find_training_run_by_workflow(
            self, workflow_id: uuid.UUID
        ) -> TrainingRunSnapshot | None:
            for tr in self._s.state.training_runs.values():
                if tr.workflow_id == workflow_id:
                    return tr
            return None

        def find_model_version_by_training_run(
            self, training_run_id: uuid.UUID
        ) -> ModelVersionSnapshot | None:
            for mv in self._s.state.model_versions.values():
                if mv.training_run_id == training_run_id:
                    return mv
            return None

        def get_model_version(self, model_version_id: uuid.UUID) -> ModelVersionSnapshot | None:
            return self._s.state.model_versions.get(model_version_id)

        def require_model_version(self, model_version_id: uuid.UUID) -> ModelVersionSnapshot:
            mv = self.get_model_version(model_version_id)
            if mv is None:
                raise ModelVersionNotFoundError(model_version_id)
            return mv

    class FakePluginQuery:
        def __init__(self, session: FakeEvalSession) -> None:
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

    class FakeEvaluationQuery:
        def __init__(self, session: FakeEvalSession) -> None:
            self._s = session

        def find_evaluation_run_by_workflow(
            self, workflow_id: uuid.UUID
        ) -> EvaluationRunSnapshot | None:
            for run in self._s.eval_runs.values():
                if run.workflow_id == workflow_id:
                    return run
            return None

        def find_evaluation_result_by_run(
            self, evaluation_run_id: uuid.UUID
        ) -> EvaluationResultSnapshot | None:
            for res in self._s.eval_results.values():
                if res.evaluation_run_id == evaluation_run_id:
                    return res
            return None

        def find_quality_gate_result_by_evaluation_result(
            self, evaluation_result_id: uuid.UUID
        ) -> QualityGateResultSnapshot | None:
            for gate in self._s.gate_results.values():
                if gate.evaluation_result_id == evaluation_result_id:
                    return gate
            return None

    class FakeEvaluationCommand:
        def __init__(self, session: FakeEvalSession) -> None:
            self._s = session

        def create_evaluation_run(
            self, command: CreateEvaluationRunCommand
        ) -> EvaluationRunSnapshot:
            command = CreateEvaluationRunCommand.model_validate(command)
            for existing in self._s.eval_runs.values():
                if existing.workflow_id == command.workflow_id:
                    raise EvaluationConflictError("Duplicate EvaluationRun")
            if command.prepared_data_artifact_id is not None:
                art = self._s.state.prep_artifacts.get(command.prepared_data_artifact_id)
                if art is None:
                    raise EvaluationInputProvenanceError("Missing prepared artifact")
                op = self._s.state.prep_operations.get(art.preprocessing_operation_id)
                if (
                    op is None
                    or op.status is not PreprocessingStatus.SUCCEEDED
                    or op.source_dataset_version_id != command.evaluation_dataset_version_id
                ):
                    raise EvaluationInputProvenanceError("Prepared artifact provenance mismatch")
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
            self._s.state.lock_events.append((self._s.tx_index, "evaluation_run"))
            run = self._s.eval_runs.get(command.evaluation_run_id)
            assert run is not None
            if run.status is not EvaluationRunStatus.CREATED:
                raise EvaluationConflictError("Not CREATED")
            updated = run.model_copy(
                update={
                    "status": EvaluationRunStatus.RUNNING,
                    "started_at": datetime.now(UTC),
                }
            )
            self._s.eval_runs[run.id] = updated
            return updated

        def fail_evaluation(self, command: FailEvaluationCommand) -> EvaluationRunSnapshot:
            self._s.state.lock_events.append((self._s.tx_index, "evaluation_run"))
            run = self._s.eval_runs.get(command.evaluation_run_id)
            assert run is not None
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
            self._s.state.lock_events.append((self._s.tx_index, "evaluation_run"))
            if self._s.state.fail_complete_evaluation:
                raise ValueError("simulated result persistence validation failure")
            run = self._s.eval_runs.get(command.evaluation_run_id)
            assert run is not None
            if run.status is not EvaluationRunStatus.RUNNING:
                raise EvaluationConflictError("Not RUNNING")
            now = datetime.now(UTC)
            completed_at = max(now, run.started_at) if run.started_at is not None else now
            updated_run = EvaluationRunSnapshot.model_validate(
                run.model_copy(
                    update={
                        "status": EvaluationRunStatus.SUCCEEDED,
                        "completed_at": completed_at,
                    }
                )
            )
            res = EvaluationResultSnapshot(
                id=uuid.uuid4(),
                evaluation_run_id=run.id,
                metrics=dict(command.metrics),
                summary=command.summary,
                artifact_refs=command.artifact_refs,
                created_at=completed_at,
                metadata=dict(command.output_metadata),
            )
            completion = EvaluationCompletion(evaluation_run=updated_run, evaluation_result=res)
            self._s.eval_runs[run.id] = updated_run
            self._s.eval_results[res.id] = res
            return completion

        def evaluate_quality_gate(
            self, command: EvaluateQualityGateCommand
        ) -> QualityGateEvaluation:
            res = self._s.eval_results.get(command.evaluation_result_id)
            if res is None:
                raise EvaluationResultNotFoundError(command.evaluation_result_id)
            for existing in self._s.gate_results.values():
                if existing.evaluation_result_id == res.id:
                    raise DuplicateQualityGateResultError(res.id)
            policy = self._s.state.policies.get(command.quality_gate_policy_id)
            if policy is None:
                raise QualityGatePolicyNotFoundError(command.quality_gate_policy_id)
            if policy.status is not QualityGatePolicyStatus.ACTIVE:
                raise QualityGatePolicyDisabledError(policy.id)

            decision, conditions = QualityGateEvaluator.evaluate(res.metrics, policy)
            gate_snap = QualityGateResultSnapshot(
                id=uuid.uuid4(),
                evaluation_result_id=res.id,
                quality_gate_policy_id=policy.id,
                decision=decision,
                evaluated_conditions=tuple(
                    EvaluatedCondition.model_validate(item.model_dump()) for item in conditions
                ),
                created_at=datetime.now(UTC),
                metadata=dict(command.metadata),
            )
            self._s.gate_results[gate_snap.id] = gate_snap
            return QualityGateEvaluation(quality_gate_result=gate_snap)

    class FakeAuditCommand:
        def __init__(self, session: FakeEvalSession) -> None:
            self._s = session

        def record_event(self, command: Any) -> Any:
            self._s.audit_events.append(command)
            return command

    monkeypatch.setattr(evaluation_module, "WorkflowRepository", FakeWorkflowRepo)
    monkeypatch.setattr(evaluation_module, "ValidationResultRepository", FakeValidationRepo)
    monkeypatch.setattr(evaluation_module, "DatasetQueryService", FakeDatasetQuery)
    monkeypatch.setattr(evaluation_module, "ModelLifecycleQueryService", FakeModelQuery)
    monkeypatch.setattr(evaluation_module, "PluginRegistryQueryService", FakePluginQuery)
    monkeypatch.setattr(evaluation_module, "EvaluationQueryService", FakeEvaluationQuery)
    monkeypatch.setattr(evaluation_module, "EvaluationCommandService", FakeEvaluationCommand)
    monkeypatch.setattr(evaluation_module, "AuditCommandService", FakeAuditCommand)


def _sessions(state: InMemoryEvalState) -> Callable[[], Session]:
    return lambda: cast(Session, FakeEvalSession(state))


def _seed_ready_for_evaluation(
    store: LocalArtifactStore,
    *,
    same_dataset: bool = False,
    preprocessing_config: dict[str, Any] | None = None,
    raw_lifecycle_config: Any = None,
    eval_manifest_ref: str = "local://datasets/demo/v1/eval.json",
    materialize_eval_manifest: bool = True,
    policy_conditions: tuple[QualityGateCondition, ...] | None = None,
    policy_status: QualityGatePolicyStatus = QualityGatePolicyStatus.ACTIVE,
    plugin_status: PluginStatus = PluginStatus.ACTIVE,
    with_model: bool = True,
    with_training: bool = True,
) -> tuple[InMemoryEvalState, ActorContext, uuid.UUID]:
    state = InMemoryEvalState()
    actor = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    now = datetime.now(UTC)

    dataset_id = uuid.uuid4()
    source_id = uuid.uuid4()
    eval_id = source_id if same_dataset else uuid.uuid4()
    plugin_reg_id = uuid.uuid4()
    policy_id = uuid.uuid4()
    workflow_id = uuid.uuid4()

    artifact_ref = "python://ai_lifecycle_plugins.preprocessing_demo:plugin"
    artifact_hash = LocalPluginArtifactHasher().hash_reference(artifact_ref)

    if materialize_eval_manifest and eval_manifest_ref.startswith("local://datasets/"):
        logical_key = eval_manifest_ref.removeprefix("local://")
        if not store.exists(eval_manifest_ref):
            store.put(b'{"samples": 4}', logical_key)

    state.dataset_versions[source_id] = DatasetVersionSnapshot(
        id=source_id,
        dataset_id=dataset_id,
        version=1,
        manifest_ref=eval_manifest_ref if same_dataset else "local://datasets/demo/v1/train.json",
        content_identity="source-v1",
        created_at=now,
        created_by=actor.actor_id,
        metadata={"split": "train"},
    )
    if not same_dataset:
        state.dataset_versions[eval_id] = DatasetVersionSnapshot(
            id=eval_id,
            dataset_id=dataset_id,
            version=2,
            manifest_ref=eval_manifest_ref,
            content_identity="eval-v2",
            created_at=now,
            created_by=actor.actor_id,
            metadata={"split": "eval"},
        )

    state.registrations[plugin_reg_id] = PluginRegistrationSnapshot(
        id=plugin_reg_id,
        plugin_id="local-preprocessing-demo",
        version="1.0.0",
        name="Deterministic Local Preprocessing Demo Plugin",
        domain_type="test-local",
        capabilities=frozenset(PluginCapability),
        artifact_ref=artifact_ref,
        artifact_hash=artifact_hash,
        registration_metadata={"demo": True},
        validation_status=PluginValidationStatus.VALID,
        status=plugin_status,
        registered_at=now,
        registered_by=actor.actor_id,
    )

    conditions = policy_conditions or (
        QualityGateCondition(
            metric="accuracy",
            operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
            threshold=0.90,
        ),
    )
    state.policies[policy_id] = QualityGatePolicySnapshot(
        id=policy_id,
        policy_key="eval-gate",
        version="1.0",
        conditions=conditions,
        combination_rule=CombinationRule.ALL,
        status=policy_status,
        created_at=now,
        created_by=actor.actor_id,
    )

    prepared_id: uuid.UUID | None = None
    if preprocessing_config is not None:
        target = store.allocate_preprocessing_staging(workflow_id, uuid.uuid4())
        target.local_path.write_bytes(b"prepared-eval-bytes")
        published_prep = store.publish_prepared_artifact(
            target,
            ArtifactDescriptor(artifact_ref=target.artifact_ref),
        )
        op_snap = PreprocessingOperationSnapshot.model_validate(
            {
                "id": target.operation_id,
                "workflow_id": workflow_id,
                "source_dataset_version_id": source_id,
                "plugin_registration_id": plugin_reg_id,
                "preprocessing_config": preprocessing_config,
                "status": PreprocessingStatus.SUCCEEDED,
                "started_at": now,
                "completed_at": now,
                "error_info": None,
                "metadata": {
                    "completion": {
                        "schema_version": 1,
                        "preprocessing_summary": "prepared",
                        "applied_config": preprocessing_config,
                        "output_metadata": {},
                    }
                },
                "preprocessing_summary": "prepared",
                "applied_config": preprocessing_config,
                "output_metadata": {},
            }
        )
        prep_snap = PreparedDataArtifactSnapshot(
            id=uuid.uuid4(),
            preprocessing_operation_id=op_snap.id,
            artifact_ref=published_prep.artifact_ref,
            artifact_hash=published_prep.artifact_hash,
            created_at=now,
            metadata=dict(published_prep.metadata),
        )
        state.prep_operations[op_snap.id] = op_snap
        state.prep_artifacts[prep_snap.id] = prep_snap
        prepared_id = prep_snap.id

    if with_training:
        tr_id = uuid.uuid4()
        model_aid = uuid.uuid4()
        sealed_model = store.put(
            b"deterministic-trained-weights",
            f"models/{workflow_id}/{tr_id}/{model_aid}/model.bin",
            metadata={"arch": "linear"},
        )
        assert sealed_model.artifact_hash is not None
        produced = ProducedModelArtifactEvidence(
            artifact_ref=sealed_model.artifact_ref,
            artifact_hash=sealed_model.artifact_hash,
            metadata={"arch": "linear"},
        )
        tr_snap = TrainingRunSnapshot.model_validate(
            {
                "id": tr_id,
                "workflow_id": workflow_id,
                "source_dataset_version_id": source_id,
                "prepared_data_artifact_id": prepared_id,
                "plugin_registration_id": plugin_reg_id,
                "training_config": {"epochs": 3},
                "status": TrainingRunStatus.SUCCEEDED,
                "started_at": now,
                "completed_at": now,
                "error_info": None,
                "metadata": {
                    "completion": {
                        "schema_version": 1,
                        "training_summary": "trained",
                        "training_metrics": {"loss": 0.05},
                        "output_metadata": {},
                        "produced_model_artifact": produced.model_dump(mode="json"),
                    }
                },
                "training_summary": "trained",
                "training_metrics": {"loss": 0.05},
                "output_metadata": {},
                "produced_model_artifact": produced,
            }
        )
        state.training_runs[tr_id] = tr_snap
        if with_model:
            mv_snap = ModelVersionSnapshot(
                id=uuid.uuid4(),
                training_run_id=tr_id,
                model_artifact_ref=sealed_model.artifact_ref,
                model_artifact_hash=sealed_model.artifact_hash,
                created_at=now,
                metadata={"arch": "linear"},
            )
            state.model_versions[mv_snap.id] = mv_snap

    lc_config = (
        raw_lifecycle_config
        if raw_lifecycle_config is not None
        else {
            "validation_config": {},
            "training_config": {"epochs": 3},
            "evaluation_config": {"batch_size": 8},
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
        state=WorkflowState.IN_PROGRESS,
        created_at=now,
        started_at=now,
        completed_at=None,
        failure_reason=None,
        metadata_={"tag": "wp02-eval"},
    )
    state.validations[workflow_id] = ValidationResult(
        id=uuid.uuid4(),
        workflow_id=workflow_id,
        valid=True,
        violations=[],
        warnings=[],
        summary="valid",
        created_at=now,
        metadata_={},
    )
    return state, actor, workflow_id


def test_r1_option2_invalid_configuration_outcome_anti_bypass(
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
            code=EvaluationFailureCode.CONTEXT_INVALID,
            stage="EVALUATION",
            message=EvaluationErrorInfo.for_code(EvaluationFailureCode.CONTEXT_INVALID).message,
        ),
        metadata={},
    )
    with pytest.raises(ValidationError, match="Valid lifecycle configuration"):
        EvaluationInvalidConfigurationOutcome(workflow=valid_wf)

    store = LocalArtifactStore(tmp_path / "artifacts")
    state, actor, wf_id = _seed_ready_for_evaluation(
        store, raw_lifecycle_config={"corrupt_config": 123}
    )
    _install_eval_fakes(monkeypatch, state)
    outcome = ModelEvaluationCoordinator(_sessions(state), store).execute_evaluation(wf_id, actor)
    assert isinstance(outcome, EvaluationInvalidConfigurationOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.stage == "EVALUATION"
    assert outcome.workflow.failure_reason.code is EvaluationFailureCode.CONTEXT_INVALID
    assert state.eval_runs == {}


def test_source_not_equal_eval_forces_prepared_none_and_proves_zero_open_sessions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    # Even when source preprocessing ran and produced a PreparedDataArtifact, source != eval
    # MUST keep EvaluationRun.prepared_data_artifact_id == None!
    state, actor, wf_id = _seed_ready_for_evaluation(
        store,
        same_dataset=False,
        preprocessing_config={"resize": [32, 32]},
    )
    _install_eval_fakes(monkeypatch, state)

    observed_sessions: list[tuple[str, int]] = []
    real_get = store.get
    real_verify = store.verify
    real_allocate = store.allocate_evaluation_staging
    real_publish = store.publish_evaluation_artifacts

    def spy_get(ref: str) -> Path:
        observed_sessions.append(("store.get", state.active_sessions))
        return real_get(ref)

    def spy_verify(ref: str, expected_hash: str) -> bool:
        observed_sessions.append(("store.verify", state.active_sessions))
        return real_verify(ref, expected_hash)

    def spy_allocate(*args: Any, **kwargs: Any) -> AssignedEvaluationStaging:
        observed_sessions.append(("store.allocate_evaluation_staging", state.active_sessions))
        return real_allocate(*args, **kwargs)

    def spy_publish(*args: Any, **kwargs: Any) -> tuple[ArtifactDescriptor, ...]:
        observed_sessions.append(("store.publish_evaluation_artifacts", state.active_sessions))
        return real_publish(*args, **kwargs)

    def spy_verifier(cmd: Any) -> ResolvedCapability:
        observed_sessions.append(("verify_capability_snapshot", state.active_sessions))
        return verify_capability_snapshot(cmd)

    def evaluate_with_staged_report(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        observed_sessions.append(("plugin.evaluate", state.active_sessions))
        # Verify source != eval passed the evaluation DatasetVersion manifest, NOT prepared data!
        assert inp.evaluation_data_ref.artifact_ref == "local://datasets/demo/v1/eval.json"
        assert inp.evaluation_context["prepared_data_artifact_id"] is None
        assert Path(inp.evaluation_context["model_local_path"]).read_bytes() == (
            b"deterministic-trained-weights"
        )
        staging_dir = Path(inp.evaluation_context["staging_dir"])
        staging_prefix = inp.evaluation_context["staging_prefix"]
        report_file = staging_dir / "metrics.json"
        report_file.write_bytes(b'{"accuracy":0.96}')
        return EvaluationOutput(
            metrics={"accuracy": 0.96, "macro_f1": 0.94},
            summary="evaluated external eval split",
            artifacts=(
                ArtifactDescriptor(
                    artifact_ref=f"{staging_prefix}/metrics.json",
                    metadata={"format": "json"},
                ),
            ),
            output_metadata={"split": "external"},
        )

    monkeypatch.setattr(store, "get", spy_get)
    monkeypatch.setattr(store, "verify", spy_verify)
    monkeypatch.setattr(store, "allocate_evaluation_staging", spy_allocate)
    monkeypatch.setattr(store, "publish_evaluation_artifacts", spy_publish)
    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", evaluate_with_staged_report)

    coord = ModelEvaluationCoordinator(_sessions(state), store, capability_verifier=spy_verifier)
    outcome = coord.execute_evaluation_and_gate(wf_id, actor)

    assert isinstance(outcome, QualityGateExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS
    assert outcome.workflow.failure_reason is None
    assert outcome.evaluation_run is not None
    assert (
        outcome.evaluation_run.evaluation_dataset_version_id
        == outcome.workflow.evaluation_dataset_version_id
    )
    assert outcome.evaluation_run.prepared_data_artifact_id is None
    assert outcome.evaluation_result is not None
    assert len(outcome.evaluation_result.artifact_refs) == 1
    sealed_ref = outcome.evaluation_result.artifact_refs[0]
    assert sealed_ref.artifact_ref.startswith(
        f"local://evaluations/{wf_id}/{outcome.evaluation_run.id}/"
    )
    assert sealed_ref.artifact_hash is not None
    assert real_verify(sealed_ref.artifact_ref, sealed_ref.artifact_hash) is True

    assert outcome.quality_gate_result is not None
    assert outcome.quality_gate_result.decision is QualityGateDecision.PASS
    assert all(active == 0 for _, active in observed_sessions)
    observed_names = [name for name, _ in observed_sessions]
    assert "store.get" in observed_names
    assert "store.allocate_evaluation_staging" in observed_names
    assert "verify_capability_snapshot" in observed_names
    assert "plugin.evaluate" in observed_names
    assert "store.publish_evaluation_artifacts" in observed_names

    # Lock order in Tx2 and Tx3 must always lock Workflow BEFORE EvaluationRun.
    tx2_locks = [kind for tx, kind in state.lock_events if tx == 2]
    tx3_locks = [kind for tx, kind in state.lock_events if tx == 3]
    tx4_locks = [kind for tx, kind in state.lock_events if tx == 4]
    assert tx2_locks == ["workflow", "evaluation_run"]
    assert tx3_locks == ["workflow", "evaluation_run"]
    assert tx4_locks == ["workflow"]

    # Duplicate calls are rejected.
    with pytest.raises(EvaluationAlreadyRecordedError):
        coord.execute_evaluation(wf_id, actor)
    with pytest.raises(QualityGateAlreadyRecordedError):
        coord.execute_quality_gate(wf_id, actor)


def test_same_dataset_reuses_prepared_artifact_when_preprocessing_enabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    state, actor, wf_id = _seed_ready_for_evaluation(
        store,
        same_dataset=True,
        preprocessing_config={"normalize": True},
    )
    _install_eval_fakes(monkeypatch, state)
    expected_prep = next(iter(state.prep_artifacts.values()))

    observed_ref: list[str] = []
    real_eval = LocalPreprocessingDemoPlugin.evaluate

    def spy_eval(self: LocalPreprocessingDemoPlugin, inp: EvaluationInput) -> EvaluationOutput:
        observed_ref.append(inp.evaluation_data_ref.artifact_ref)
        assert Path(inp.evaluation_context["evaluation_data_local_path"]).read_bytes() == (
            b"prepared-eval-bytes"
        )
        return real_eval(self, inp)

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", spy_eval)

    outcome = ModelEvaluationCoordinator(_sessions(state), store).execute_evaluation(wf_id, actor)
    assert isinstance(outcome, EvaluationExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS
    assert outcome.evaluation_run is not None
    assert outcome.evaluation_run.prepared_data_artifact_id == expected_prep.id
    assert observed_ref == [expected_prep.artifact_ref]


def test_quality_gate_fail_missing_metric_and_disabled_policy_outcomes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")

    # 1. Valid FAIL -> atomic QualityGateResult(FAIL) + Workflow -> GATE_FAILED (no reason).
    state_fail, actor_fail, wf_fail = _seed_ready_for_evaluation(
        store,
        policy_conditions=(
            QualityGateCondition(
                metric="accuracy",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.99,
            ),
        ),
    )
    _install_eval_fakes(monkeypatch, state_fail)
    out_fail = ModelEvaluationCoordinator(_sessions(state_fail), store).execute_evaluation_and_gate(
        wf_fail, actor_fail
    )
    assert isinstance(out_fail, QualityGateExecutionOutcome)
    assert out_fail.workflow.state is WorkflowState.GATE_FAILED
    assert out_fail.workflow.failure_reason is None
    assert out_fail.workflow.completed_at is not None
    assert out_fail.quality_gate_result is not None
    assert out_fail.quality_gate_result.decision is QualityGateDecision.FAIL
    assert out_fail.quality_gate_result.evaluated_conditions[0].passed is False

    # 2. Missing required metric -> zero QualityGateResult + Workflow -> FAILED(QUALITY_GATE).
    state_miss, actor_miss, wf_miss = _seed_ready_for_evaluation(
        store,
        policy_conditions=(
            QualityGateCondition(
                metric="accuracy",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.90,
            ),
            QualityGateCondition(
                metric="sensitivity",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.85,
            ),
        ),
    )
    _install_eval_fakes(monkeypatch, state_miss)
    out_miss = ModelEvaluationCoordinator(_sessions(state_miss), store).execute_evaluation_and_gate(
        wf_miss, actor_miss
    )
    assert isinstance(out_miss, QualityGateExecutionOutcome)
    assert out_miss.workflow.state is WorkflowState.FAILED
    assert out_miss.workflow.failure_reason is not None
    assert out_miss.workflow.failure_reason.stage == "QUALITY_GATE"
    assert out_miss.workflow.failure_reason.code is QualityGateFailureCode.METRIC_MISSING
    assert out_miss.quality_gate_result is None
    assert state_miss.gate_results == {}

    # 3. Disabled policy mid-workflow -> zero QualityGateResult + FAILED(POLICY_UNAVAILABLE).
    state_dis, actor_dis, wf_dis = _seed_ready_for_evaluation(
        store,
        policy_status=QualityGatePolicyStatus.DISABLED,
    )
    _install_eval_fakes(monkeypatch, state_dis)
    out_dis = ModelEvaluationCoordinator(_sessions(state_dis), store).execute_evaluation_and_gate(
        wf_dis, actor_dis
    )
    assert isinstance(out_dis, QualityGateExecutionOutcome)
    assert out_dis.workflow.state is WorkflowState.FAILED
    assert out_dis.workflow.failure_reason is not None
    assert out_dis.workflow.failure_reason.stage == "QUALITY_GATE"
    assert out_dis.workflow.failure_reason.code is QualityGateFailureCode.POLICY_UNAVAILABLE
    assert out_dis.quality_gate_result is None
    assert state_dis.gate_results == {}


def test_authorization_prerequisites_and_invocation_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    state, actor, wf_id = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, state)
    coord = ModelEvaluationCoordinator(_sessions(state), store, invocation_capacity=1)

    reviewer = ActorContext(actor_id=actor.actor_id, roles=frozenset({Role.REVIEWER}))
    tx_before = state.tx_count
    with pytest.raises(AuthorizationError):
        coord.execute_evaluation(wf_id, reviewer)
    with pytest.raises(AuthorizationError):
        coord.execute_quality_gate(wf_id, reviewer)
    assert state.tx_count == tx_before

    with pytest.raises(WorkflowNotFoundError):
        coord.execute_evaluation(uuid.uuid4(), actor)

    stranger = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    with pytest.raises(WorkflowOwnershipError):
        coord.execute_evaluation(wf_id, stranger)

    # Calling execute_quality_gate before EvaluationRun exists raises QualityGateNotAllowedError.
    with pytest.raises(QualityGateNotAllowedError):
        coord.execute_quality_gate(wf_id, actor)

    # Missing TrainingRun or missing ModelVersion raises EvaluationNotAllowedError.
    state_no_tr, actor_nt, wf_nt = _seed_ready_for_evaluation(store, with_training=False)
    _install_eval_fakes(monkeypatch, state_no_tr)
    with pytest.raises(EvaluationNotAllowedError):
        ModelEvaluationCoordinator(_sessions(state_no_tr), store).execute_evaluation(
            wf_nt, actor_nt
        )

    state_no_mv, actor_nm, wf_nm = _seed_ready_for_evaluation(store, with_model=False)
    _install_eval_fakes(monkeypatch, state_no_mv)
    with pytest.raises(EvaluationNotAllowedError):
        ModelEvaluationCoordinator(_sessions(state_no_mv), store).execute_evaluation(
            wf_nm, actor_nm
        )

    # Overlap & capacity guard checks.
    with coord._invocation_guard.claim(wf_id):
        with pytest.raises(EvaluationInProgressError):
            coord.execute_evaluation(wf_id, actor)
        with pytest.raises(EvaluationCapacityError):
            coord.execute_evaluation(uuid.uuid4(), actor)


def test_tx1_detached_tx2_and_tx3_technical_failures(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")

    # 1. Missing evaluation dataset in Tx1 -> Workflow FAILED, evaluation_run=None.
    s1, a1, w1 = _seed_ready_for_evaluation(store, same_dataset=False)
    del s1.dataset_versions[s1.workflows[w1].evaluation_dataset_version_id]
    _install_eval_fakes(monkeypatch, s1)
    o1 = ModelEvaluationCoordinator(_sessions(s1), store).execute_evaluation(w1, a1)
    assert isinstance(o1, EvaluationExecutionOutcome)
    assert o1.workflow.state is WorkflowState.FAILED
    assert o1.evaluation_run is None
    assert o1.workflow.failure_reason is not None
    assert o1.workflow.failure_reason.code is EvaluationFailureCode.INPUT_UNAVAILABLE

    # 2. Missing model file on disk during detached check -> MODEL_UNAVAILABLE (started_at=None).
    s2, a2, w2 = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, s2)
    mv2 = next(iter(s2.model_versions.values()))
    store.get(mv2.model_artifact_ref).unlink()
    o2 = ModelEvaluationCoordinator(_sessions(s2), store).execute_evaluation(w2, a2)
    assert isinstance(o2, EvaluationExecutionOutcome)
    assert o2.evaluation_run is not None
    assert o2.evaluation_run.status is EvaluationRunStatus.FAILED
    assert o2.evaluation_run.started_at is None
    assert o2.evaluation_run.error_info is not None
    assert o2.evaluation_run.error_info.code is EvaluationFailureCode.MODEL_UNAVAILABLE
    assert s2.eval_results == {}

    # 3. Plugin disabled during detached verification -> Tx2 rejects admission, plugin never called.
    s3, a3, w3 = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, s3)
    reg_id3 = s3.workflows[w3].plugin_registration_id
    invoked_eval = False

    def should_not_run(self: LocalPreprocessingDemoPlugin, inp: EvaluationInput) -> Any:
        nonlocal invoked_eval
        invoked_eval = True
        raise AssertionError("Plugin must not run when disabled before Tx2")

    def disable_mid_verify(cmd: Any) -> ResolvedCapability:
        reg = s3.registrations[reg_id3]
        s3.registrations[reg_id3] = reg.model_copy(update={"status": PluginStatus.DISABLED})
        return verify_capability_snapshot(cmd)

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", should_not_run)
    o3 = ModelEvaluationCoordinator(
        _sessions(s3), store, capability_verifier=disable_mid_verify
    ).execute_evaluation(w3, a3)
    assert invoked_eval is False
    assert isinstance(o3, EvaluationExecutionOutcome)
    assert o3.evaluation_run is not None and o3.evaluation_run.started_at is None
    assert o3.evaluation_run.error_info is not None
    assert o3.evaluation_run.error_info.code is EvaluationFailureCode.PLUGIN_UNAVAILABLE
    monkeypatch.undo()

    # 4. Snapshot verifier failure -> PLUGIN_UNAVAILABLE.
    s4, a4, w4 = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, s4)
    o4 = ModelEvaluationCoordinator(
        _sessions(s4),
        store,
        capability_verifier=lambda cmd: (_ for _ in ()).throw(
            PluginArtifactIntegrityError("python://bad", "tampered")
        ),
    ).execute_evaluation(w4, a4)
    assert isinstance(o4, EvaluationExecutionOutcome)
    assert o4.evaluation_run is not None and o4.evaluation_run.error_info is not None
    assert o4.evaluation_run.error_info.code is EvaluationFailureCode.PLUGIN_UNAVAILABLE

    # 5. Context drift during preparation -> EvaluationContextChangedError.
    s5, a5, w5 = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, s5)
    eval_ds_id5 = s5.workflows[w5].evaluation_dataset_version_id

    def drift_dataset(cmd: Any) -> ResolvedCapability:
        ds = s5.dataset_versions[eval_ds_id5]
        s5.dataset_versions[eval_ds_id5] = ds.model_copy(update={"content_identity": "drifted"})
        return verify_capability_snapshot(cmd)

    with pytest.raises(EvaluationContextChangedError):
        ModelEvaluationCoordinator(
            _sessions(s5), store, capability_verifier=drift_dataset
        ).execute_evaluation(w5, a5)

    # 6. Plugin raises ordinary exception -> sanitized EXECUTION_FAILED, zero EvaluationResult.
    s6, a6, w6 = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, s6)
    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "evaluate",
        lambda self, inp: (_ for _ in ()).throw(RuntimeError("sensitive path /secret/weights")),
    )
    o6 = ModelEvaluationCoordinator(_sessions(s6), store).execute_evaluation(w6, a6)
    assert isinstance(o6, EvaluationExecutionOutcome)
    assert o6.workflow.state is WorkflowState.FAILED
    assert o6.workflow.failure_reason is not None
    assert o6.workflow.failure_reason.code is EvaluationFailureCode.EXECUTION_FAILED
    assert "sensitive" not in o6.workflow.failure_reason.model_dump_json()
    assert s6.eval_results == {}
    monkeypatch.undo()

    # 7. SQLAlchemyError inside plugin propagates without being swallowed as EXECUTION_FAILED.
    s7, a7, w7 = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, s7)
    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "evaluate",
        lambda self, inp: (_ for _ in ()).throw(SQLAlchemyError("infra boom")),
    )
    with pytest.raises(SQLAlchemyError, match="infra boom"):
        ModelEvaluationCoordinator(_sessions(s7), store).execute_evaluation(w7, a7)
    monkeypatch.undo()

    # 8. Foreign local:// artifact ref in EvaluationOutput -> ARTIFACT_INVALID.
    s8, a8, w8 = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, s8)
    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "evaluate",
        lambda self, inp: EvaluationOutput(
            metrics={"accuracy": 0.95},
            summary="bad artifact",
            artifacts=(ArtifactDescriptor(artifact_ref="local://models/foreign/model.bin"),),
        ),
    )
    o8 = ModelEvaluationCoordinator(_sessions(s8), store).execute_evaluation(w8, a8)
    assert isinstance(o8, EvaluationExecutionOutcome)
    assert o8.evaluation_run is not None and o8.evaluation_run.error_info is not None
    assert o8.evaluation_run.error_info.code is EvaluationFailureCode.ARTIFACT_INVALID
    assert s8.eval_results == {}
    monkeypatch.undo()

    # 9. EvaluationResult persistence failure in Tx3 -> RESULT_PERSISTENCE_FAILED.
    s9, a9, w9 = _seed_ready_for_evaluation(store)
    s9.fail_complete_evaluation = True
    _install_eval_fakes(monkeypatch, s9)
    o9 = ModelEvaluationCoordinator(_sessions(s9), store).execute_evaluation(w9, a9)
    assert isinstance(o9, EvaluationExecutionOutcome)
    assert o9.workflow.state is WorkflowState.FAILED
    assert o9.evaluation_run is not None and o9.evaluation_run.error_info is not None
    assert o9.evaluation_run.error_info.code is EvaluationFailureCode.RESULT_PERSISTENCE_FAILED
    assert s9.eval_results == {}


def test_evaluation_command_and_query_services_lifecycle_and_provenance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_lifecycle.evaluation import service as eval_service_mod
    from ai_lifecycle.evaluation.models import EvaluationResult, EvaluationRun, QualityGateResult

    store = LocalArtifactStore(tmp_path / "artifacts")
    state, _actor, wf_id = _seed_ready_for_evaluation(
        store,
        same_dataset=False,
        preprocessing_config={"resize": [16, 16]},
    )

    runs: dict[uuid.UUID, EvaluationRun] = {}
    results: dict[uuid.UUID, EvaluationResult] = {}
    gates: dict[uuid.UUID, QualityGateResult] = {}

    class MemRunRepo:
        def __init__(self, _s: Any) -> None:
            pass

        def add(self, run: EvaluationRun) -> None:
            runs[run.id] = run

        def get(self, run_id: uuid.UUID, *, for_update: bool = False) -> EvaluationRun | None:
            return runs.get(run_id)

        def get_for_update(self, run_id: uuid.UUID) -> EvaluationRun | None:
            return runs.get(run_id)

        def find_by_workflow(
            self, workflow_id: uuid.UUID, *, for_update: bool = False
        ) -> EvaluationRun | None:
            return next((r for r in runs.values() if r.workflow_id == workflow_id), None)

        def get_evaluation_evidence(
            self,
            *,
            evaluation_run_id: uuid.UUID | None = None,
            workflow_id: uuid.UUID | None = None,
            evaluation_result_id: uuid.UUID | None = None,
        ) -> tuple[EvaluationRun, EvaluationResult | None] | None:
            if evaluation_run_id is not None:
                run = runs.get(evaluation_run_id)
            elif workflow_id is not None:
                run = self.find_by_workflow(workflow_id)
            else:
                res = results.get(evaluation_result_id) if evaluation_result_id else None
                run = runs.get(res.evaluation_run_id) if res else None
            if run is None:
                return None
            res = next((x for x in results.values() if x.evaluation_run_id == run.id), None)
            return run, res

    class MemResultRepo:
        def __init__(self, _s: Any) -> None:
            pass

        def add(self, res: EvaluationResult) -> None:
            results[res.id] = res

        def get_for_update(self, res_id: uuid.UUID) -> EvaluationResult | None:
            return results.get(res_id)

        def find_by_run(self, run_id: uuid.UUID) -> EvaluationResult | None:
            return next((x for x in results.values() if x.evaluation_run_id == run_id), None)

    class MemGateRepo:
        def __init__(self, _s: Any) -> None:
            pass

        def add(self, gate: QualityGateResult) -> None:
            gates[gate.id] = gate

        def get(self, gate_id: uuid.UUID) -> QualityGateResult | None:
            return gates.get(gate_id)

        def find_by_evaluation_result(self, res_id: uuid.UUID) -> QualityGateResult | None:
            return next((g for g in gates.values() if g.evaluation_result_id == res_id), None)

    class MemPolicyQuery:
        def __init__(self, _s: Any) -> None:
            pass

        def get_policy(self, pid: uuid.UUID) -> QualityGatePolicySnapshot | None:
            return state.policies.get(pid)

        def require_policy(self, pid: uuid.UUID) -> QualityGatePolicySnapshot:
            p = state.policies.get(pid)
            if p is None:
                raise QualityGatePolicyNotFoundError(pid)
            return p

        def require_active_policy(self, pid: uuid.UUID) -> QualityGatePolicySnapshot:
            p = self.require_policy(pid)
            if p.status is not QualityGatePolicyStatus.ACTIVE:
                raise QualityGatePolicyDisabledError(pid)
            return p

    _install_eval_fakes(monkeypatch, state)
    monkeypatch.setattr(eval_service_mod, "EvaluationRunRepository", MemRunRepo)
    monkeypatch.setattr(eval_service_mod, "EvaluationResultRepository", MemResultRepo)
    monkeypatch.setattr(eval_service_mod, "QualityGateResultRepository", MemGateRepo)
    monkeypatch.setattr(eval_service_mod, "QualityGatePolicyQueryService", MemPolicyQuery)
    eval_mod_any = cast(Any, evaluation_module)
    monkeypatch.setattr(eval_service_mod, "DatasetQueryService", eval_mod_any.DatasetQueryService)
    monkeypatch.setattr(
        eval_service_mod, "ModelLifecycleQueryService", eval_mod_any.ModelLifecycleQueryService
    )
    monkeypatch.setattr(
        eval_service_mod, "PluginRegistryQueryService", eval_mod_any.PluginRegistryQueryService
    )

    session = cast(Session, FakeEvalSession(state))
    commands = EvaluationCommandService(session)
    queries = EvaluationQueryService(session)

    wf = state.workflows[wf_id]
    mv = next(iter(state.model_versions.values()))
    source_prep = next(iter(state.prep_artifacts.values()))

    # Passing source PreparedDataArtifact for a different evaluation_dataset_version_id is rejected!
    with pytest.raises(EvaluationInputProvenanceError):
        commands.create_evaluation_run(
            CreateEvaluationRunCommand(
                workflow_id=wf.id,
                model_version_id=mv.id,
                evaluation_dataset_version_id=wf.evaluation_dataset_version_id,
                prepared_data_artifact_id=source_prep.id,
                plugin_registration_id=wf.plugin_registration_id,
                evaluation_config={"batch_size": 8},
            )
        )

    created = commands.create_evaluation_run(
        CreateEvaluationRunCommand(
            workflow_id=wf.id,
            model_version_id=mv.id,
            evaluation_dataset_version_id=wf.evaluation_dataset_version_id,
            prepared_data_artifact_id=None,
            plugin_registration_id=wf.plugin_registration_id,
            evaluation_config={"batch_size": 8},
        )
    )
    assert queries.require_evaluation_run(created.id) == created
    assert queries.find_evaluation_run_by_workflow(wf.id) == created

    running = commands.mark_evaluation_running(created.id)
    assert running.status is EvaluationRunStatus.RUNNING

    completion = commands.complete_evaluation(
        CompleteEvaluationCommand(
            evaluation_run_id=created.id,
            metrics={"other_metric": 0.5},
            summary="completed",
        )
    )
    assert queries.require_evaluation_result(completion.evaluation_result.id) == (
        completion.evaluation_result
    )
    assert queries.find_evaluation_result_by_run(created.id) == completion.evaluation_result

    # Missing required metric ('accuracy') raises QualityGateMissingMetricError and writes 0 rows.
    with pytest.raises(QualityGateMissingMetricError):
        commands.evaluate_quality_gate(
            EvaluateQualityGateCommand(
                evaluation_result_id=completion.evaluation_result.id,
                quality_gate_policy_id=wf.quality_gate_policy_id,
            )
        )
    assert gates == {}
    with pytest.raises(EvaluationRunNotFoundError):
        queries.require_evaluation_run(uuid.uuid4())
    with pytest.raises(QualityGateResultNotFoundError):
        queries.require_quality_gate_result(uuid.uuid4())


def _seed_secondary_detection_eval_state(
    store: LocalArtifactStore,
    tmp_path: Path,
    *,
    model_payload_override: bytes | None = None,
) -> tuple[InMemoryEvalState, ActorContext, uuid.UUID, Path]:
    from ai_lifecycle_plugins.secondary_detection_v1_0_1 import plugin as plugin_101
    from ai_lifecycle_plugins.secondary_detection_v1_0_1.image_io import ImageBuffer, write_pgm

    state = InMemoryEvalState()
    actor = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    now = datetime.now(UTC)

    dataset_id = uuid.uuid4()
    source_id = uuid.uuid4()
    plugin_reg_id = uuid.uuid4()
    policy_id = uuid.uuid4()
    workflow_id = uuid.uuid4()

    # Create valid synthetic 32x32 PGM dataset
    raw_dir = tmp_path / "det_raw"
    img_dir = raw_dir / "images"
    img_dir.mkdir(parents=True, exist_ok=True)
    raster = bytearray([20] * (32 * 32))
    for y in range(6, 20):
        for x in range(6, 20):
            raster[y * 32 + x] = 220
    (img_dir / "s0.pgm").write_bytes(
        write_pgm(ImageBuffer(width=32, height=32, channels=1, pixels=bytes(raster)))
    )
    raw_manifest = raw_dir / "manifest.json"
    import json

    raw_manifest.write_text(
        json.dumps(
            {
                "schema": "secondary-detection-v1",
                "classes": ["target"],
                "samples": [
                    {
                        "sample_id": "s-0",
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

    from ai_lifecycle.domain_contract import PreprocessingInput, TrainingInput

    prep_stage = store.allocate_preprocessing_staging(workflow_id, uuid.uuid4())
    prep_out = plugin_101.preprocess(
        PreprocessingInput(
            source_data_ref=ArtifactDescriptor(artifact_ref=str(raw_manifest)),
            preprocessing_config={"target_width": 32, "target_height": 32},
            execution_context={
                "output_target": {
                    "artifact_ref": prep_stage.artifact_ref,
                    "local_path": str(prep_stage.local_path),
                }
            },
        )
    )
    published_prep = store.publish_prepared_artifact(prep_stage, prep_out.prepared_data_ref)

    tr_id = uuid.uuid4()
    trained_weights_path = tmp_path / "trained" / "weights.bin"
    plugin_101.train(
        TrainingInput(
            prepared_data_ref=prep_out.prepared_data_ref,
            training_config={},
            run_context={
                "prepared_data_local_path": str(prep_stage.local_path),
                "output_target": {
                    "artifact_ref": "local://tmp/weights.bin",
                    "local_path": str(trained_weights_path),
                },
            },
        )
    )
    model_bytes = (
        model_payload_override
        if model_payload_override is not None
        else trained_weights_path.read_bytes()
    )
    sealed_model = store.put(
        model_bytes,
        f"models/{workflow_id}/{tr_id}/{uuid.uuid4()}/model.bin",
        metadata={"schema": "secondary-bbox-detector-v1"},
    )
    assert sealed_model.artifact_hash is not None
    sealed_model_local = store.get(sealed_model.artifact_ref)

    art_ref_101 = "python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin"
    art_hash_101 = LocalPluginArtifactHasher().hash_reference(art_ref_101)
    state.dataset_versions[source_id] = DatasetVersionSnapshot(
        id=source_id,
        dataset_id=dataset_id,
        version=1,
        manifest_ref=str(raw_manifest),
        content_identity="det-src-v1",
        created_at=now,
        created_by=actor.actor_id,
        metadata={},
    )
    state.registrations[plugin_reg_id] = PluginRegistrationSnapshot(
        id=plugin_reg_id,
        plugin_id=plugin_101.metadata.plugin_id,
        version="1.0.1",
        name=plugin_101.metadata.name,
        domain_type=plugin_101.metadata.domain_type,
        capabilities=plugin_101.metadata.capabilities,
        artifact_ref=art_ref_101,
        artifact_hash=art_hash_101,
        registration_metadata={},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=now,
        registered_by=actor.actor_id,
    )
    spec_101 = plugin_101.get_policy()
    state.policies[policy_id] = QualityGatePolicySnapshot(
        id=policy_id,
        policy_key=spec_101.policy_id,
        version=spec_101.version,
        source_plugin_registration_id=plugin_reg_id,
        conditions=spec_101.conditions,
        combination_rule=spec_101.combination_rule,
        status=QualityGatePolicyStatus.ACTIVE,
        created_at=now,
        created_by=actor.actor_id,
    )
    op_snap = PreprocessingOperationSnapshot.model_validate(
        {
            "id": prep_stage.operation_id,
            "workflow_id": workflow_id,
            "source_dataset_version_id": source_id,
            "plugin_registration_id": plugin_reg_id,
            "preprocessing_config": {"target_width": 32, "target_height": 32},
            "status": PreprocessingStatus.SUCCEEDED,
            "started_at": now,
            "completed_at": now,
            "error_info": None,
            "metadata": {
                "completion": {
                    "schema_version": 1,
                    "preprocessing_summary": "prepared",
                    "applied_config": {"target_width": 32, "target_height": 32},
                    "output_metadata": {},
                }
            },
            "preprocessing_summary": "prepared",
            "applied_config": {"target_width": 32, "target_height": 32},
            "output_metadata": {},
        }
    )
    prep_snap = PreparedDataArtifactSnapshot(
        id=uuid.uuid4(),
        preprocessing_operation_id=op_snap.id,
        artifact_ref=published_prep.artifact_ref,
        artifact_hash=published_prep.artifact_hash,
        created_at=now,
        metadata=dict(published_prep.metadata),
    )
    state.prep_operations[op_snap.id] = op_snap
    state.prep_artifacts[prep_snap.id] = prep_snap

    produced = ProducedModelArtifactEvidence(
        artifact_ref=sealed_model.artifact_ref,
        artifact_hash=sealed_model.artifact_hash,
        metadata={"schema": "secondary-bbox-detector-v1"},
    )
    tr_snap = TrainingRunSnapshot.model_validate(
        {
            "id": tr_id,
            "workflow_id": workflow_id,
            "source_dataset_version_id": source_id,
            "prepared_data_artifact_id": prep_snap.id,
            "plugin_registration_id": plugin_reg_id,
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
    mv_snap = ModelVersionSnapshot(
        id=uuid.uuid4(),
        training_run_id=tr_id,
        model_artifact_ref=sealed_model.artifact_ref,
        model_artifact_hash=sealed_model.artifact_hash,
        created_at=now,
        metadata={"schema": "secondary-bbox-detector-v1"},
    )
    state.training_runs[tr_id] = tr_snap
    state.model_versions[mv_snap.id] = mv_snap
    state.workflows[workflow_id] = Workflow(
        id=workflow_id,
        source_dataset_version_id=source_id,
        evaluation_dataset_version_id=source_id,
        plugin_registration_id=plugin_reg_id,
        quality_gate_policy_id=policy_id,
        lifecycle_config={
            "validation_config": {},
            "training_config": {},
            "evaluation_config": {},
            "preprocessing_config": {"target_width": 32, "target_height": 32},
        },
        initiated_by=actor.actor_id,
        state=WorkflowState.IN_PROGRESS,
        created_at=now,
        started_at=now,
        completed_at=None,
        failure_reason=None,
        metadata_={"tag": "w1b-det-101"},
    )
    state.validations[workflow_id] = ValidationResult(
        id=uuid.uuid4(),
        workflow_id=workflow_id,
        valid=True,
        violations=[],
        warnings=[],
        summary="valid",
        created_at=now,
        metadata_={},
    )
    return state, actor, workflow_id, sealed_model_local


def test_w1b_secondary_detection_101_missing_model_post_admission_fails_technically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    state, actor, wf_id, sealed_model_local = _seed_secondary_detection_eval_state(store, tmp_path)
    _install_eval_fakes(monkeypatch, state)

    def _verify_then_remove_model(inp: Any) -> ResolvedCapability:
        resolved = verify_capability_snapshot(inp)
        # Simulate post-admission disappearance between store.verify() and handle.evaluate()
        sealed_model_local.unlink()
        return resolved

    outcome = ModelEvaluationCoordinator(
        _sessions(state),
        store,
        capability_verifier=_verify_then_remove_model,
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
    assert outcome.workflow.failure_reason.required_capability is PluginCapability.EVALUATION
    assert outcome.evaluation_result is None
    assert state.eval_results == {}
    assert state.gate_results == {}


@pytest.mark.parametrize(
    "corruption_mode",
    ["truncated_1_byte", "template_blob_len_mismatch", "non_zero_sample_empty_template"],
)
def test_w1b_secondary_detection_101_corrupt_weights_fail_technically(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    corruption_mode: str,
) -> None:
    import json
    import struct

    store = LocalArtifactStore(tmp_path / "artifacts")
    _, _, _, valid_path = _seed_secondary_detection_eval_state(
        LocalArtifactStore(tmp_path / "ref_artifacts"), tmp_path / "ref"
    )
    valid_bytes = valid_path.read_bytes()
    (mlen,) = struct.unpack_from(">I", valid_bytes, 0)
    manifest = json.loads(valid_bytes[4 : 4 + mlen].decode("utf-8"))
    blob = valid_bytes[4 + mlen :]

    if corruption_mode == "truncated_1_byte":
        corrupt_payload = valid_bytes[:-1]
    elif corruption_mode == "template_blob_len_mismatch":
        bad_manifest = dict(manifest)
        bad_manifest["template_blob_len"] = len(blob) + 4
        bad_m_bytes = json.dumps(bad_manifest, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
        corrupt_payload = struct.pack(">I", len(bad_m_bytes)) + bad_m_bytes + blob
    else:
        bad_manifest = json.loads(json.dumps(manifest))
        bad_manifest["classes"][0]["sample_count"] = 1
        bad_manifest["classes"][0]["template_len"] = 0
        bad_manifest["classes"][0]["template_width"] = 0
        bad_manifest["classes"][0]["template_height"] = 0
        bad_manifest["template_blob_len"] = 0
        bad_m_bytes = json.dumps(bad_manifest, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
        corrupt_payload = struct.pack(">I", len(bad_m_bytes)) + bad_m_bytes

    state, actor, wf_id, _ = _seed_secondary_detection_eval_state(
        store,
        tmp_path,
        model_payload_override=corrupt_payload,
    )
    _install_eval_fakes(monkeypatch, state)

    outcome = ModelEvaluationCoordinator(
        _sessions(state),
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
    assert outcome.workflow.failure_reason.required_capability is PluginCapability.EVALUATION
    assert outcome.evaluation_result is None
    assert state.eval_results == {}
    assert state.gate_results == {}


def test_w1b_secondary_detection_dual_version_100_and_101_coexistence() -> None:
    from ai_lifecycle.plugin_management import (
        PluginCapabilityVerificationInput,
        ResolvePluginCapabilityCommand,
    )
    from ai_lifecycle_plugins.secondary_detection import plugin as plugin_100
    from ai_lifecycle_plugins.secondary_detection_v1_0_1 import plugin as plugin_101

    hasher = LocalPluginArtifactHasher()
    ref_100 = "python://ai_lifecycle_plugins.secondary_detection:plugin"
    ref_101 = "python://ai_lifecycle_plugins.secondary_detection_v1_0_1:plugin"
    hash_100 = hasher.hash_reference(ref_100)
    hash_101 = hasher.hash_reference(ref_101)
    assert hash_100 == "sha256:818a8d9027bb8d6892d8396c928f4a9912990e092e06fc87ffe74aac04d00ce1"
    assert hash_101 != hash_100

    now = datetime.now(UTC)
    actor_id = uuid.uuid4()
    reg_100 = PluginRegistrationSnapshot(
        id=uuid.uuid4(),
        plugin_id=plugin_100.metadata.plugin_id,
        version="1.0.0",
        name=plugin_100.metadata.name,
        domain_type=plugin_100.metadata.domain_type,
        capabilities=plugin_100.metadata.capabilities,
        artifact_ref=ref_100,
        artifact_hash=hash_100,
        registration_metadata={},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=now,
        registered_by=actor_id,
    )
    reg_101 = PluginRegistrationSnapshot(
        id=uuid.uuid4(),
        plugin_id=plugin_101.metadata.plugin_id,
        version="1.0.1",
        name=plugin_101.metadata.name,
        domain_type=plugin_101.metadata.domain_type,
        capabilities=plugin_101.metadata.capabilities,
        artifact_ref=ref_101,
        artifact_hash=hash_101,
        registration_metadata={},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=now,
        registered_by=actor_id,
    )

    res_100 = verify_capability_snapshot(
        PluginCapabilityVerificationInput.from_registration(
            reg_100,
            ResolvePluginCapabilityCommand(
                plugin_id="secondary-bbox-detector",
                version="1.0.0",
                required_capability=PluginCapability.EVALUATION,
            ),
        )
    )
    res_101 = verify_capability_snapshot(
        PluginCapabilityVerificationInput.from_registration(
            reg_101,
            ResolvePluginCapabilityCommand(
                plugin_id="secondary-bbox-detector",
                version="1.0.1",
                required_capability=PluginCapability.EVALUATION,
            ),
        )
    )
    assert res_100.version == "1.0.0"
    assert res_101.version == "1.0.1"
    assert res_100.handle is not res_101.handle

    tampered_101 = reg_101.model_copy(update={"artifact_hash": "sha256:" + "0" * 64})
    with pytest.raises(PluginArtifactIntegrityError):
        verify_capability_snapshot(
            PluginCapabilityVerificationInput.from_registration(
                tampered_101,
                ResolvePluginCapabilityCommand(
                    plugin_id="secondary-bbox-detector",
                    version="1.0.1",
                    required_capability=PluginCapability.EVALUATION,
                ),
            )
        )


def _sha256_bytes(data: bytes) -> str:
    return f"sha256:{hashlib.sha256(data).hexdigest()}"


def _fake_link_stat(*, reparse_tag: int = 0) -> os.stat_result:
    mode = (stat.S_IFDIR | 0o700) if reparse_tag else (stat.S_IFLNK | 0o777)
    return cast(
        os.stat_result,
        SimpleNamespace(
            st_mode=mode,
            st_size=0,
            st_mtime_ns=0,
            st_ino=1,
            st_dev=1,
            st_reparse_tag=reparse_tag,
        ),
    )


@pytest.mark.parametrize("failure_mode", ["symlink_lstat", "permission_lstat", "post_mkdir_sync"])
def test_w2a_staging_confinement_lstat_and_sync_errors_record_preparation_failed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure_mode: str,
) -> None:
    store = LocalArtifactStore(tmp_path / f"artifacts-{failure_mode}")
    state, actor, wf_id = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, state)

    plugin_invoked = False

    def forbidden_eval(self: LocalPreprocessingDemoPlugin, inp: EvaluationInput) -> Any:
        nonlocal plugin_invoked
        plugin_invoked = True
        raise AssertionError("Plugin must not run when staging allocation fails")

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", forbidden_eval)

    real_lstat = os.lstat
    created_candidates: list[Path] = []
    real_mkdir = os.mkdir

    if failure_mode == "symlink_lstat":

        def fake_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
            if Path(path) == store.root / "staging":
                return _fake_link_stat(
                    reparse_tag=getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)
                )
            return real_lstat(path, *args, **kwargs)

        monkeypatch.setattr(os, "lstat", fake_lstat)
    elif failure_mode == "permission_lstat":

        def perm_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
            if Path(path) == store.root / "staging":
                raise PermissionError("staging lstat denied")
            return real_lstat(path, *args, **kwargs)

        monkeypatch.setattr(os, "lstat", perm_lstat)
    else:
        staging_base = store.root / "staging"

        def spy_mkdir(path: Any, mode: int = 0o777) -> None:
            real_mkdir(path, mode)
            created = Path(path)
            if (
                created.is_relative_to(staging_base)
                and len(created.relative_to(staging_base).parts) == 3
            ):
                created_candidates.append(created)

        monkeypatch.setattr(os, "mkdir", spy_mkdir)
        monkeypatch.setattr(
            store_module,
            "_sync_directory_required",
            lambda _d: (_ for _ in ()).throw(ArtifactStorageIOError("staging dir sync failed")),
        )

    outcome = ModelEvaluationCoordinator(_sessions(state), store).execute_evaluation(wf_id, actor)
    assert plugin_invoked is False
    assert isinstance(outcome, EvaluationExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.code is EvaluationFailureCode.PREPARATION_FAILED
    assert outcome.evaluation_run is not None
    assert outcome.evaluation_run.status is EvaluationRunStatus.FAILED
    assert outcome.evaluation_run.started_at is None
    assert outcome.evaluation_run.error_info is not None
    assert outcome.evaluation_run.error_info.code is EvaluationFailureCode.PREPARATION_FAILED
    assert outcome.evaluation_result is None
    if failure_mode == "post_mkdir_sync":
        assert len(created_candidates) == 1
        assert not created_candidates[0].exists()


@pytest.mark.parametrize("case", ["fake_no_hash", "fake_with_hash", "batch_with_fake"])
def test_w2a_fake_uri_rejected_alone_and_in_batch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    store = LocalArtifactStore(tmp_path / f"artifacts-{case}")
    state, actor, wf_id = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, state)

    def eval_with_fake(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        staging_dir = Path(inp.evaluation_context["staging_dir"])
        staging_prefix = inp.evaluation_context["staging_prefix"]
        artifacts: tuple[ArtifactDescriptor, ...]
        if case == "fake_no_hash":
            artifacts = (ArtifactDescriptor(artifact_ref="fake://eval-report", artifact_hash=None),)
        elif case == "fake_with_hash":
            artifacts = (
                ArtifactDescriptor(
                    artifact_ref="fake://eval-report",
                    artifact_hash=_sha256_bytes(b"fake"),
                ),
            )
        else:
            (staging_dir / "valid.json").write_bytes(b'{"ok":true}')
            artifacts = (
                ArtifactDescriptor(
                    artifact_ref=f"{staging_prefix}/valid.json",
                    artifact_hash=_sha256_bytes(b'{"ok":true}'),
                ),
                ArtifactDescriptor(artifact_ref="fake://sneaky-artifact"),
            )
        return EvaluationOutput(
            metrics={"accuracy": 0.95},
            summary="fake artifact test",
            artifacts=artifacts,
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", eval_with_fake)
    outcome = ModelEvaluationCoordinator(_sessions(state), store).execute_evaluation(wf_id, actor)

    assert isinstance(outcome, EvaluationExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.evaluation_run is not None
    assert outcome.evaluation_run.status is EvaluationRunStatus.FAILED
    assert outcome.evaluation_run.error_info is not None
    assert outcome.evaluation_run.error_info.code is EvaluationFailureCode.ARTIFACT_INVALID
    assert outcome.evaluation_result is None
    assert state.eval_results == {}
    assert not (store.root / "evaluations").exists()


def test_w2a_direct_local_evaluations_rejected_across_two_instances_and_sealed_verifies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "artifacts"
    store1 = LocalArtifactStore(root)
    store2 = LocalArtifactStore(root)

    # 1. Direct local://evaluations/... (put by store1 OR raw on disk) rejected on store1 & store2.
    def _make_direct_eval(
        current_mode: str, current_wf_id: uuid.UUID
    ) -> Callable[[LocalPreprocessingDemoPlugin, EvaluationInput], EvaluationOutput]:
        def eval_direct(
            self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
        ) -> EvaluationOutput:
            run_id = inp.evaluation_context["evaluation_run_id"]
            if current_mode == "store_put":
                desc = store1.put(
                    b'{"planted":1}',
                    f"evaluations/{current_wf_id}/{run_id}/{uuid.uuid4()}/report.json",
                )
                ref = desc.artifact_ref
                digest = desc.artifact_hash
            else:
                raw_dir = (
                    root / "evaluations" / str(current_wf_id) / str(run_id) / str(uuid.uuid4())
                )
                raw_dir.mkdir(parents=True, exist_ok=True)
                (raw_dir / "raw.json").write_bytes(b'{"raw":1}')
                ref = f"local://evaluations/{current_wf_id}/{run_id}/{raw_dir.name}/raw.json"
                digest = _sha256_bytes(b'{"raw":1}')
            return EvaluationOutput(
                metrics={"accuracy": 0.96},
                summary="direct local://evaluations attempt",
                artifacts=(ArtifactDescriptor(artifact_ref=ref, artifact_hash=digest),),
            )

        return eval_direct

    for target_store, mode in (
        (store1, "store_put"),
        (store2, "store_put"),
        (store1, "raw_disk"),
        (store2, "raw_disk"),
    ):
        state, actor, wf_id = _seed_ready_for_evaluation(store1)
        _install_eval_fakes(monkeypatch, state)
        monkeypatch.setattr(
            LocalPreprocessingDemoPlugin, "evaluate", _make_direct_eval(mode, wf_id)
        )
        outcome = ModelEvaluationCoordinator(_sessions(state), target_store).execute_evaluation(
            wf_id, actor
        )
        assert isinstance(outcome, EvaluationExecutionOutcome)
        assert outcome.workflow.state is WorkflowState.FAILED
        assert outcome.evaluation_run is not None
        assert outcome.evaluation_run.status is EvaluationRunStatus.FAILED
        assert outcome.evaluation_run.error_info is not None
        assert outcome.evaluation_run.error_info.code is EvaluationFailureCode.ARTIFACT_INVALID
        assert outcome.evaluation_result is None
        assert state.eval_results == {}
        monkeypatch.undo()

    # 2. Valid multi-artifact staged batch sealed via store1 verifies cleanly via store2.
    state_ok, actor_ok, wf_ok = _seed_ready_for_evaluation(store1)
    _install_eval_fakes(monkeypatch, state_ok)
    bytes_1 = b'{"first":1}'
    bytes_2 = b'{"second":2}'

    def eval_multi_staged(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        staging_dir = Path(inp.evaluation_context["staging_dir"])
        staging_prefix = inp.evaluation_context["staging_prefix"]
        (staging_dir / "first.json").write_bytes(bytes_1)
        (staging_dir / "second.json").write_bytes(bytes_2)
        return EvaluationOutput(
            metrics={"accuracy": 0.97},
            summary="multi-artifact staged batch",
            artifacts=(
                ArtifactDescriptor(
                    artifact_ref=f"{staging_prefix}/first.json",
                    artifact_hash=_sha256_bytes(bytes_1),
                    metadata={"order": 1},
                ),
                ArtifactDescriptor(
                    artifact_ref=f"{staging_prefix}/second.json",
                    artifact_hash=None,
                    metadata={"order": 2},
                ),
            ),
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", eval_multi_staged)
    outcome_ok = ModelEvaluationCoordinator(_sessions(state_ok), store1).execute_evaluation(
        wf_ok, actor_ok
    )
    assert isinstance(outcome_ok, EvaluationExecutionOutcome)
    assert outcome_ok.evaluation_run is not None
    assert outcome_ok.evaluation_run.status is EvaluationRunStatus.SUCCEEDED
    assert outcome_ok.evaluation_result is not None
    refs = outcome_ok.evaluation_result.artifact_refs
    assert len(refs) == 2
    assert refs[0].artifact_ref.endswith("/first.json")
    assert refs[0].artifact_hash == _sha256_bytes(bytes_1)
    assert refs[1].artifact_ref.endswith("/second.json")
    assert refs[1].artifact_hash == _sha256_bytes(bytes_2)
    for item in refs:
        assert item.artifact_hash is not None
        assert store2.exists(item.artifact_ref) is True
        assert store2.verify(item.artifact_ref, item.artifact_hash) is True


def test_w2a_missing_root_before_phase0_fails_readonly_without_recreating_root(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "artifacts"
    store = LocalArtifactStore(root)
    state, actor, wf_id = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, state)

    def eval_delete_root(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        staging_prefix = inp.evaluation_context["staging_prefix"]
        shutil.rmtree(root)
        assert not root.exists()
        return EvaluationOutput(
            metrics={"accuracy": 0.96},
            summary="root disappeared before phase 0",
            artifacts=(ArtifactDescriptor(artifact_ref=f"{staging_prefix}/report.json"),),
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", eval_delete_root)
    outcome = ModelEvaluationCoordinator(_sessions(state), store).execute_evaluation(wf_id, actor)

    assert isinstance(outcome, EvaluationExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.evaluation_run is not None
    assert outcome.evaluation_run.status is EvaluationRunStatus.FAILED
    assert outcome.evaluation_run.error_info is not None
    assert outcome.evaluation_run.error_info.code is EvaluationFailureCode.ARTIFACT_INVALID
    assert outcome.evaluation_result is None
    assert state.eval_results == {}
    assert not root.exists()


def test_w2a_output_invalid_precedes_artifact_invalid_and_batch_atomicity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 1. Batch (valid_staged_1, non_descriptor) -> OUTPUT_INVALID, zero files under evaluations/.
    store1 = LocalArtifactStore(tmp_path / "artifacts-output-invalid")
    s1, a1, w1 = _seed_ready_for_evaluation(store1)
    _install_eval_fakes(monkeypatch, s1)

    def eval_bad_type(self: LocalPreprocessingDemoPlugin, inp: EvaluationInput) -> EvaluationOutput:
        staging_dir = Path(inp.evaluation_context["staging_dir"])
        staging_prefix = inp.evaluation_context["staging_prefix"]
        (staging_dir / "valid.json").write_bytes(b"valid")
        return EvaluationOutput.model_construct(
            metrics={"accuracy": 0.95},
            summary="non-descriptor in batch",
            artifacts=cast(
                Any,
                (
                    ArtifactDescriptor(artifact_ref=f"{staging_prefix}/valid.json"),
                    "not-an-artifact-descriptor",
                ),
            ),
            output_metadata={},
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", eval_bad_type)
    o1 = ModelEvaluationCoordinator(_sessions(s1), store1).execute_evaluation(w1, a1)
    assert isinstance(o1, EvaluationExecutionOutcome)
    assert o1.workflow.state is WorkflowState.FAILED
    assert o1.evaluation_run is not None and o1.evaluation_run.error_info is not None
    assert o1.evaluation_run.error_info.code is EvaluationFailureCode.OUTPUT_INVALID
    assert o1.evaluation_result is None
    assert not (store1.root / "evaluations").exists()
    monkeypatch.undo()

    # 2. Batch (valid_staged_1, hash_mismatch_2) -> ARTIFACT_INVALID, zero published or .seal files.
    store2 = LocalArtifactStore(tmp_path / "artifacts-hash-mismatch")
    s2, a2, w2 = _seed_ready_for_evaluation(store2)
    _install_eval_fakes(monkeypatch, s2)

    def eval_hash_mismatch(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        staging_dir = Path(inp.evaluation_context["staging_dir"])
        staging_prefix = inp.evaluation_context["staging_prefix"]
        (staging_dir / "ok.json").write_bytes(b"ok-bytes")
        (staging_dir / "bad.json").write_bytes(b"bad-bytes")
        return EvaluationOutput(
            metrics={"accuracy": 0.95},
            summary="hash mismatch on item 2",
            artifacts=(
                ArtifactDescriptor(
                    artifact_ref=f"{staging_prefix}/ok.json",
                    artifact_hash=_sha256_bytes(b"ok-bytes"),
                ),
                ArtifactDescriptor(
                    artifact_ref=f"{staging_prefix}/bad.json",
                    artifact_hash="sha256:" + "f" * 64,
                ),
            ),
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", eval_hash_mismatch)
    o2 = ModelEvaluationCoordinator(_sessions(s2), store2).execute_evaluation(w2, a2)
    assert isinstance(o2, EvaluationExecutionOutcome)
    assert o2.workflow.state is WorkflowState.FAILED
    assert o2.evaluation_run is not None and o2.evaluation_run.error_info is not None
    assert o2.evaluation_run.error_info.code is EvaluationFailureCode.ARTIFACT_INVALID
    assert o2.evaluation_result is None
    eval_dir2 = store2.root / "evaluations" / str(w2) / str(o2.evaluation_run.id)
    assert list(eval_dir2.rglob("*")) == []


def test_w2a_phase1_first_item_sync_failure_o_excl_collision_and_phase2_rollback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 1. First-item Phase 1 post-mkdir sync failure over pre-existing empty run_eval_dir.
    store1 = LocalArtifactStore(tmp_path / "artifacts-first-sync")
    s1, a1, w1 = _seed_ready_for_evaluation(store1)
    _install_eval_fakes(monkeypatch, s1)
    run_eval_dirs: list[Path] = []
    pub_dirs_created: list[Path] = []
    real_mkdir = os.mkdir

    def eval_first_sync(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        staging_dir = Path(inp.evaluation_context["staging_dir"])
        staging_prefix = inp.evaluation_context["staging_prefix"]
        (staging_dir / "first.json").write_bytes(b"first")
        run_eval_dir = (
            store1.root / "evaluations" / str(w1) / str(inp.evaluation_context["evaluation_run_id"])
        )
        run_eval_dir.mkdir(parents=True, exist_ok=False)
        run_eval_dirs.append(run_eval_dir)

        def spy_mkdir(path: Any, mode: int = 0o777) -> None:
            real_mkdir(path, mode)
            if Path(path).parent == run_eval_dir:
                pub_dirs_created.append(Path(path))

        monkeypatch.setattr(os, "mkdir", spy_mkdir)
        monkeypatch.setattr(
            store_module,
            "_sync_directory_required",
            lambda _d: (_ for _ in ()).throw(ArtifactStorageIOError("first-item sync error")),
        )
        return EvaluationOutput(
            metrics={"accuracy": 0.95},
            summary="first-item sync error",
            artifacts=(ArtifactDescriptor(artifact_ref=f"{staging_prefix}/first.json"),),
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", eval_first_sync)
    o1 = ModelEvaluationCoordinator(_sessions(s1), store1).execute_evaluation(w1, a1)
    monkeypatch.undo()
    assert isinstance(o1, EvaluationExecutionOutcome)
    assert o1.workflow.state is WorkflowState.FAILED
    assert o1.evaluation_run is not None and o1.evaluation_run.error_info is not None
    assert o1.evaluation_run.error_info.code is EvaluationFailureCode.ARTIFACT_INVALID
    assert o1.evaluation_result is None
    assert len(pub_dirs_created) == 1
    assert not pub_dirs_created[0].exists()
    assert run_eval_dirs[0].is_dir()
    assert list(run_eval_dirs[0].iterdir()) == []

    # 2. Phase 1 O_EXCL seal collision preserves pre-existing sentinel file & rolls back item 1.
    store2 = LocalArtifactStore(tmp_path / "artifacts-seal-collision")
    s2, a2, w2 = _seed_ready_for_evaluation(store2)
    _install_eval_fakes(monkeypatch, s2)
    sentinel_bytes = b"SENTINEL-COORDINATOR"
    sentinel_paths: list[Path] = []
    real_open = os.open

    def eval_seal_collision(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        staging_dir = Path(inp.evaluation_context["staging_dir"])
        staging_prefix = inp.evaluation_context["staging_prefix"]
        (staging_dir / "one.json").write_bytes(b"one")
        (staging_dir / "two.json").write_bytes(b"two")
        seal_opens = 0

        def colliding_open(path: Any, flags: int, mode: int = 0o777) -> int:
            nonlocal seal_opens
            p = Path(path)
            if p.name.startswith(".seal.") and (flags & os.O_EXCL):
                seal_opens += 1
                if seal_opens == 2:
                    p.write_bytes(sentinel_bytes)
                    sentinel_paths.append(p)
            return real_open(path, flags, mode)

        monkeypatch.setattr(os, "open", colliding_open)
        return EvaluationOutput(
            metrics={"accuracy": 0.95},
            summary="seal collision",
            artifacts=(
                ArtifactDescriptor(artifact_ref=f"{staging_prefix}/one.json"),
                ArtifactDescriptor(artifact_ref=f"{staging_prefix}/two.json"),
            ),
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", eval_seal_collision)
    o2 = ModelEvaluationCoordinator(_sessions(s2), store2).execute_evaluation(w2, a2)
    monkeypatch.undo()
    assert isinstance(o2, EvaluationExecutionOutcome)
    assert o2.workflow.state is WorkflowState.FAILED
    assert o2.evaluation_run is not None and o2.evaluation_run.error_info is not None
    assert o2.evaluation_run.error_info.code is EvaluationFailureCode.ARTIFACT_INVALID
    assert o2.evaluation_result is None
    assert len(sentinel_paths) == 1
    assert sentinel_paths[0].read_bytes() == sentinel_bytes

    # 3. Phase 2 post-publish rollback preserves pre-existing sibling artifact byte-for-byte.
    store3 = LocalArtifactStore(tmp_path / "artifacts-phase2-rollback")
    s3, a3, w3 = _seed_ready_for_evaluation(store3)
    _install_eval_fakes(monkeypatch, s3)
    prior_files: list[Path] = []

    def eval_phase2_fail(
        self: LocalPreprocessingDemoPlugin, inp: EvaluationInput
    ) -> EvaluationOutput:
        staging_dir = Path(inp.evaluation_context["staging_dir"])
        staging_prefix = inp.evaluation_context["staging_prefix"]
        (staging_dir / "a.json").write_bytes(b"a-bytes")
        (staging_dir / "b.json").write_bytes(b"b-bytes")
        prior_dir = (
            store3.root
            / "evaluations"
            / str(w3)
            / str(inp.evaluation_context["evaluation_run_id"])
            / str(uuid.uuid4())
        )
        prior_dir.mkdir(parents=True, exist_ok=False)
        prior_file = prior_dir / "prior.json"
        prior_file.write_bytes(b"KEEP-SIBLING")
        prior_files.append(prior_file)

        calls = 0
        real_verify_pub = LocalArtifactStore._verify_published_evaluation_file

        def fail_on_second(final_path: Path, expected_hash: str, expected_size: int) -> None:
            nonlocal calls
            calls += 1
            if calls == 2:
                raise ArtifactIntegrityError("phase2 readback failure")
            real_verify_pub(final_path, expected_hash, expected_size)

        monkeypatch.setattr(
            LocalArtifactStore,
            "_verify_published_evaluation_file",
            staticmethod(fail_on_second),
        )
        return EvaluationOutput(
            metrics={"accuracy": 0.95},
            summary="phase2 rollback",
            artifacts=(
                ArtifactDescriptor(artifact_ref=f"{staging_prefix}/a.json"),
                ArtifactDescriptor(artifact_ref=f"{staging_prefix}/b.json"),
            ),
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", eval_phase2_fail)
    o3 = ModelEvaluationCoordinator(_sessions(s3), store3).execute_evaluation(w3, a3)
    monkeypatch.undo()
    assert isinstance(o3, EvaluationExecutionOutcome)
    assert o3.workflow.state is WorkflowState.FAILED
    assert o3.evaluation_run is not None and o3.evaluation_run.error_info is not None
    assert o3.evaluation_run.error_info.code is EvaluationFailureCode.ARTIFACT_INVALID
    assert o3.evaluation_result is None
    assert len(prior_files) == 1
    assert prior_files[0].read_bytes() == b"KEEP-SIBLING"
    assert list(prior_files[0].parent.parent.iterdir()) == [prior_files[0].parent]


@pytest.mark.parametrize(
    "bad_case",
    [
        "invalid_leaf_dotdot",
        "invalid_leaf_con",
        "invalid_leaf_seal",
        "invalid_leaf_part",
        "missing_staged",
        "dir_staged",
        "lstat_symlink_phase0",
        "lstat_permission_phase0",
        "lstat_permission_phase2",
        "posix_phase2_sync_error",
    ],
)
def test_w2a_coordinator_rejects_bad_leaves_lstat_links_and_io_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bad_case: str
) -> None:
    store = LocalArtifactStore(tmp_path / f"artifacts-{bad_case}")
    state, actor, wf_id = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, state)
    prior_files: list[Path] = []
    real_lstat = os.lstat

    def eval_bad_case(self: LocalPreprocessingDemoPlugin, inp: EvaluationInput) -> EvaluationOutput:
        staging_dir = Path(inp.evaluation_context["staging_dir"])
        staging_prefix = inp.evaluation_context["staging_prefix"]
        (staging_dir / "good.json").write_bytes(b"good")

        if bad_case in {"lstat_permission_phase2", "posix_phase2_sync_error"}:
            prior_dir = (
                store.root
                / "evaluations"
                / str(wf_id)
                / str(inp.evaluation_context["evaluation_run_id"])
                / str(uuid.uuid4())
            )
            prior_dir.mkdir(parents=True, exist_ok=False)
            prior_file = prior_dir / "prior.json"
            prior_file.write_bytes(b"PRIOR-KEEP")
            prior_files.append(prior_file)

        if bad_case == "invalid_leaf_dotdot":
            second_ref = f"{staging_prefix}/../escape.json"
        elif bad_case == "invalid_leaf_con":
            second_ref = f"{staging_prefix}/CON"
        elif bad_case == "invalid_leaf_seal":
            second_ref = f"{staging_prefix}/.seal.abc.bin"
        elif bad_case == "invalid_leaf_part":
            second_ref = f"{staging_prefix}/report.part"
        elif bad_case == "missing_staged":
            second_ref = f"{staging_prefix}/missing.json"
        elif bad_case == "dir_staged":
            (staging_dir / "as_dir").mkdir()
            second_ref = f"{staging_prefix}/as_dir"
        elif bad_case == "lstat_symlink_phase0":
            (staging_dir / "linked.json").write_bytes(b"linked")
            second_ref = f"{staging_prefix}/linked.json"

            def link_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
                if Path(path) == staging_dir / "linked.json":
                    return _fake_link_stat()
                return real_lstat(path, *args, **kwargs)

            monkeypatch.setattr(os, "lstat", link_lstat)
        elif bad_case == "lstat_permission_phase0":
            (staging_dir / "secret.json").write_bytes(b"secret")
            second_ref = f"{staging_prefix}/secret.json"

            def perm_phase0_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
                if Path(path) == staging_dir / "secret.json":
                    raise PermissionError("phase0 lstat denied")
                return real_lstat(path, *args, **kwargs)

            monkeypatch.setattr(os, "lstat", perm_phase0_lstat)
        elif bad_case == "lstat_permission_phase2":
            (staging_dir / "two.json").write_bytes(b"two")
            second_ref = f"{staging_prefix}/two.json"
            triggered = False

            def perm_phase2_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
                nonlocal triggered
                p = Path(path)
                if (
                    not triggered
                    and p.name == "two.json"
                    and "evaluations" in p.parts
                    and any(p.parent.glob(".seal.*.bin"))
                ):
                    triggered = True
                    raise PermissionError("phase2 lstat denied")
                return real_lstat(path, *args, **kwargs)

            monkeypatch.setattr(os, "lstat", perm_phase2_lstat)
        else:
            (staging_dir / "two.json").write_bytes(b"two")
            second_ref = f"{staging_prefix}/two.json"
            run_eval_dir = (
                store.root
                / "evaluations"
                / str(wf_id)
                / str(inp.evaluation_context["evaluation_run_id"])
            )
            monkeypatch.setattr(store_module, "_is_windows_platform", lambda: False)

            def fail_phase2_sync(directory: Path) -> None:
                if directory != run_eval_dir:
                    raise ArtifactStorageIOError("phase2 sync failed")

            monkeypatch.setattr(store_module, "_sync_directory_required", fail_phase2_sync)

        return EvaluationOutput(
            metrics={"accuracy": 0.96},
            summary=f"case {bad_case}",
            artifacts=(
                ArtifactDescriptor(artifact_ref=f"{staging_prefix}/good.json"),
                ArtifactDescriptor(artifact_ref=second_ref),
            ),
        )

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", eval_bad_case)
    outcome = ModelEvaluationCoordinator(_sessions(state), store).execute_evaluation(wf_id, actor)
    monkeypatch.undo()

    assert isinstance(outcome, EvaluationExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.evaluation_run is not None
    assert outcome.evaluation_run.status is EvaluationRunStatus.FAILED
    assert outcome.evaluation_run.error_info is not None
    assert outcome.evaluation_run.error_info.code is EvaluationFailureCode.ARTIFACT_INVALID
    assert outcome.evaluation_result is None
    assert state.eval_results == {}
    if prior_files:
        assert prior_files[0].read_bytes() == b"PRIOR-KEEP"
        assert list(prior_files[0].parent.parent.iterdir()) == [prior_files[0].parent]
    else:
        assert not (store.root / "evaluations").exists()


def test_missing_local_eval_manifest_fails_input_unavailable_and_emits_atomic_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_lifecycle.audit_provenance.events import AuditEventType

    store = LocalArtifactStore(tmp_path / "artifacts_missing_manifest")
    state, actor, wf_id = _seed_ready_for_evaluation(
        store,
        eval_manifest_ref="local://datasets/demo/v1/missing_eval.json",
        materialize_eval_manifest=False,
    )
    _install_eval_fakes(monkeypatch, state)
    invoked = False

    def forbidden_eval(self: Any, inp: EvaluationInput) -> EvaluationOutput:
        nonlocal invoked
        invoked = True
        return EvaluationOutput(metrics={"accuracy": 1.0}, summary="should not run")

    monkeypatch.setattr(LocalPreprocessingDemoPlugin, "evaluate", forbidden_eval)
    outcome = ModelEvaluationCoordinator(_sessions(state), store).execute_evaluation(wf_id, actor)

    assert invoked is False
    assert isinstance(outcome, EvaluationExecutionOutcome)
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.evaluation_run is not None
    assert outcome.evaluation_run.status is EvaluationRunStatus.FAILED
    assert outcome.evaluation_run.error_info is not None
    assert outcome.evaluation_run.error_info.code is EvaluationFailureCode.INPUT_UNAVAILABLE
    assert [e.event_type for e in state.audit_events] == [AuditEventType.EVALUATION_FAILED]


def test_evaluation_and_gate_atomic_audit_events_and_rollback_discard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_lifecycle.audit_provenance.events import AuditEventType

    store = LocalArtifactStore(tmp_path / "artifacts_audit")
    state, actor, wf_id = _seed_ready_for_evaluation(store)
    _install_eval_fakes(monkeypatch, state)
    monkeypatch.setattr(
        LocalPreprocessingDemoPlugin,
        "evaluate",
        lambda self, inp: EvaluationOutput(metrics={"accuracy": 0.95}, summary="ok"),
    )
    outcome = ModelEvaluationCoordinator(_sessions(state), store).execute_evaluation_and_gate(
        wf_id, actor
    )
    assert isinstance(outcome, QualityGateExecutionOutcome)
    assert [e.event_type for e in state.audit_events] == [
        AuditEventType.EVALUATION_STARTED,
        AuditEventType.EVALUATION_COMPLETED,
        AuditEventType.QUALITY_GATE_EVALUATED,
    ]
    assert all(e.target_type == "workflow" and e.target_id == wf_id for e in state.audit_events)

    # Gate commit rollback discards QUALITY_GATE_EVALUATED while preserving evaluation events.
    store2 = LocalArtifactStore(tmp_path / "artifacts_audit_rb")
    state2, actor2, wf_id2 = _seed_ready_for_evaluation(store2)
    _install_eval_fakes(monkeypatch, state2)
    state2.on_commit = lambda tx_idx: (
        (_ for _ in ()).throw(SQLAlchemyError("tx4 gate rollback")) if tx_idx == 4 else None
    )
    with pytest.raises(SQLAlchemyError, match="tx4 gate rollback"):
        ModelEvaluationCoordinator(_sessions(state2), store2).execute_evaluation_and_gate(
            wf_id2, actor2
        )
    assert state2.gate_results == {}
    assert [e.event_type for e in state2.audit_events] == [
        AuditEventType.EVALUATION_STARTED,
        AuditEventType.EVALUATION_COMPLETED,
    ]
