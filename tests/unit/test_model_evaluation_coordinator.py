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
from ai_lifecycle.infrastructure import LocalArtifactStore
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

    monkeypatch.setattr(evaluation_module, "WorkflowRepository", FakeWorkflowRepo)
    monkeypatch.setattr(evaluation_module, "ValidationResultRepository", FakeValidationRepo)
    monkeypatch.setattr(evaluation_module, "DatasetQueryService", FakeDatasetQuery)
    monkeypatch.setattr(evaluation_module, "ModelLifecycleQueryService", FakeModelQuery)
    monkeypatch.setattr(evaluation_module, "PluginRegistryQueryService", FakePluginQuery)
    monkeypatch.setattr(evaluation_module, "EvaluationQueryService", FakeEvaluationQuery)
    monkeypatch.setattr(evaluation_module, "EvaluationCommandService", FakeEvaluationCommand)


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
    real_put = store.put

    def spy_get(ref: str) -> Path:
        observed_sessions.append(("store.get", state.active_sessions))
        return real_get(ref)

    def spy_verify(ref: str, expected_hash: str) -> bool:
        observed_sessions.append(("store.verify", state.active_sessions))
        return real_verify(ref, expected_hash)

    def spy_put(*args: Any, **kwargs: Any) -> ArtifactDescriptor:
        observed_sessions.append(("store.put", state.active_sessions))
        return real_put(*args, **kwargs)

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
    monkeypatch.setattr(store, "put", spy_put)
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
    assert "verify_capability_snapshot" in observed_names
    assert "plugin.evaluate" in observed_names
    assert "store.put" in observed_names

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
