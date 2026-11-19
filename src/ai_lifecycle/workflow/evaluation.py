"""P0 Model Evaluation and Core Quality Gate coordination with short Tx1-Tx4 boundaries."""

from __future__ import annotations

import re
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.dataset import PreparedDataArtifactSnapshot, PreprocessingStatus
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    EvaluationCapability,
    EvaluationInput,
    EvaluationOutput,
    PluginCapability,
)
from ai_lifecycle.evaluation import (
    CompleteEvaluationCommand,
    CreateEvaluationRunCommand,
    DuplicateQualityGateResultError,
    EvaluateQualityGateCommand,
    EvaluationCommandService,
    EvaluationConflictError,
    EvaluationError,
    EvaluationErrorInfo,
    EvaluationFailureCode,
    EvaluationInputProvenanceError,
    EvaluationQueryService,
    EvaluationResultNotFoundError,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    FailEvaluationCommand,
    MarkEvaluationRunningCommand,
    QualityGateDecision,
    QualityGateErrorInfo,
    QualityGateFailureCode,
    QualityGateMissingMetricError,
    QualityGatePolicyDisabledError,
    QualityGatePolicyNotFoundError,
    QualityGateTechnicalError,
)
from ai_lifecycle.evaluation.contracts import _validate_metrics_map
from ai_lifecycle.infrastructure import (
    ArtifactStoreError,
    LocalArtifactStore,
)
from ai_lifecycle.model_lifecycle import (
    ModelLifecycleQueryService,
    ModelVersionSnapshot,
    TrainingRunStatus,
)
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    PluginRegistrationSnapshot,
    ResolvedCapability,
    ResolvePluginCapabilityCommand,
    verify_capability_snapshot,
)
from ai_lifecycle.plugin_management.errors import (
    PluginManagementError,
    PluginRegistrationNotFoundError,
)
from ai_lifecycle.plugin_management.service import PluginRegistryQueryService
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
from ai_lifecycle.workflow.evaluation_contracts import (
    EvaluationExecutionOutcome,
    EvaluationInvalidConfigurationOutcome,
    EvaluationStageOutcome,
    QualityGateExecutionOutcome,
    _same_json_value,
)
from ai_lifecycle.workflow.models import Workflow
from ai_lifecycle.workflow.repository import ValidationResultRepository, WorkflowRepository
from ai_lifecycle.workflow.schemas import (
    LifecycleConfig,
    ValidationResultSnapshot,
    WorkflowFailureReason,
    WorkflowSnapshot,
)
from ai_lifecycle.workflow.service import _to_snapshot, _validation_to_snapshot
from ai_lifecycle.workflow.state import WorkflowState, require_transition

_SHA256_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")


class _EvaluationInvocationGuard:
    """Reject overlapping evaluation/gate executions per Workflow with bounded memory."""

    def __init__(self, capacity: int = 128) -> None:
        self._capacity = capacity
        self._active: set[uuid.UUID] = set()
        self._lock = Lock()

    @contextmanager
    def claim(self, workflow_id: uuid.UUID) -> Iterator[None]:
        with self._lock:
            if workflow_id in self._active:
                raise EvaluationInProgressError(f"Evaluation already executing: {workflow_id}")
            if len(self._active) >= self._capacity:
                raise EvaluationCapacityError("Evaluation execution capacity exhausted")
            self._active.add(workflow_id)
        try:
            yield
        finally:
            with self._lock:
                self._active.remove(workflow_id)


_INVOCATIONS = _EvaluationInvocationGuard()


def _fail_workflow_evaluation(
    session: Session,
    workflow: Workflow,
    code: EvaluationFailureCode,
    *,
    required_capability: PluginCapability | None = None,
) -> WorkflowSnapshot:
    require_transition(workflow.state, WorkflowState.FAILED)
    info = EvaluationErrorInfo.for_code(code)
    reason = WorkflowFailureReason(
        code=code,
        stage="EVALUATION",
        message=info.message,
        required_capability=required_capability,
    )
    workflow.state = WorkflowState.FAILED
    workflow.completed_at = datetime.now(UTC)
    workflow.failure_reason = reason.model_dump(mode="json")
    session.flush()
    return _to_snapshot(workflow)


def _fail_workflow_quality_gate(
    session: Session,
    workflow: Workflow,
    code: QualityGateFailureCode,
) -> WorkflowSnapshot:
    require_transition(workflow.state, WorkflowState.FAILED)
    info = QualityGateErrorInfo.for_code(code)
    reason = WorkflowFailureReason(
        code=code,
        stage="QUALITY_GATE",
        message=info.message,
    )
    workflow.state = WorkflowState.FAILED
    workflow.completed_at = datetime.now(UTC)
    workflow.failure_reason = reason.model_dump(mode="json")
    session.flush()
    return _to_snapshot(workflow)


def _require_eligible_workflow_and_validation(
    session: Session,
    workflow_id: uuid.UUID,
    actor: ActorContext,
    *,
    require_no_run: bool = False,
) -> tuple[Workflow, ValidationResultSnapshot]:
    workflow = WorkflowRepository(session).get_for_update(workflow_id)
    if workflow is None:
        raise WorkflowNotFoundError(workflow_id)
    if workflow.initiated_by != actor.actor_id:
        raise WorkflowOwnershipError(workflow_id)
    if (
        require_no_run
        and EvaluationQueryService(session).find_evaluation_run_by_workflow(workflow_id) is not None
    ):
        raise EvaluationAlreadyRecordedError(
            f"Evaluation already recorded for Workflow: {workflow_id}"
        )
    if workflow.state is not WorkflowState.IN_PROGRESS:
        raise EvaluationNotAllowedError(f"Evaluation requires IN_PROGRESS, got {workflow.state}")
    validation = ValidationResultRepository(session).find_by_workflow(workflow_id)
    if validation is None or not validation.valid:
        raise EvaluationNotAllowedError("Evaluation requires a committed valid ValidationResult")
    return workflow, _validation_to_snapshot(validation)


def _same_dataset_snapshot(left: DatasetVersionSnapshot, right: DatasetVersionSnapshot) -> bool:
    return (
        left.id == right.id
        and left.dataset_id == right.dataset_id
        and left.version == right.version
        and left.manifest_ref == right.manifest_ref
        and left.content_identity == right.content_identity
        and left.created_at == right.created_at
        and left.created_by == right.created_by
        and _same_json_value(left.metadata, right.metadata)
    )


def _same_release_identity(
    registration: PluginRegistrationSnapshot, basis: PluginCapabilityVerificationInput
) -> bool:
    return (
        registration.id == basis.plugin_registration_id
        and registration.plugin_id == basis.plugin_id
        and registration.version == basis.version
        and registration.name == basis.name
        and registration.domain_type == basis.domain_type
        and registration.artifact_ref == basis.artifact_ref
        and registration.artifact_hash == basis.artifact_hash
        and _same_json_value(registration.registration_metadata, basis.registration_metadata)
    )


def _allocate_evaluation_staging(
    store: LocalArtifactStore,
    workflow_id: uuid.UUID,
    evaluation_run_id: uuid.UUID,
) -> tuple[str, Path]:
    candidate_id = uuid.uuid4()
    base = store.root if store.root.is_absolute() else Path.cwd() / store.root
    if ".." in base.parts:
        raise ArtifactStoreError("Artifact root must not contain '..' segments")
    staging_dir = base / "staging" / str(workflow_id) / str(evaluation_run_id) / str(candidate_id)
    try:
        staging_dir.mkdir(parents=True, exist_ok=False)
    except OSError as exc:
        raise ArtifactStoreError("Failed to allocate evaluation staging directory") from exc
    prefix = f"local://staging/{workflow_id}/{evaluation_run_id}/{candidate_id}"
    return prefix, staging_dir


def _build_evaluation_input(
    pinned_workflow: WorkflowSnapshot,
    pinned_model: ModelVersionSnapshot,
    pinned_eval_dataset: DatasetVersionSnapshot,
    pinned_prepared: PreparedDataArtifactSnapshot | None,
    pinned_registration: PluginRegistrationSnapshot,
    created_run: EvaluationRunSnapshot,
    config: LifecycleConfig,
    *,
    model_local_path: Path,
    eval_local_path: Path | None,
    staging_prefix: str,
    staging_dir: Path,
) -> EvaluationInput:
    model_payload = pinned_model.model_dump(mode="json")
    dataset_payload = pinned_eval_dataset.model_dump(mode="json")
    workflow_payload = pinned_workflow.model_dump(mode="json")
    config_payload = config.model_dump(mode="json")

    if pinned_prepared is not None:
        prepared_payload = pinned_prepared.model_dump(mode="json")
        evaluation_data_ref = ArtifactDescriptor(
            artifact_ref=pinned_prepared.artifact_ref,
            artifact_hash=pinned_prepared.artifact_hash,
            metadata=prepared_payload["metadata"],
        )
    else:
        evaluation_data_ref = ArtifactDescriptor(
            artifact_ref=pinned_eval_dataset.manifest_ref,
            metadata=dataset_payload["metadata"],
        )

    return EvaluationInput(
        model_ref=ArtifactDescriptor(
            artifact_ref=pinned_model.model_artifact_ref,
            artifact_hash=pinned_model.model_artifact_hash,
            metadata=model_payload["metadata"],
        ),
        evaluation_data_ref=evaluation_data_ref,
        evaluation_config=config_payload["evaluation_config"],
        evaluation_context={
            "workflow_id": str(pinned_workflow.id),
            "evaluation_run_id": str(created_run.id),
            "model_version_id": str(pinned_model.id),
            "evaluation_dataset_version_id": str(pinned_eval_dataset.id),
            "dataset_id": str(pinned_eval_dataset.dataset_id),
            "dataset_version": pinned_eval_dataset.version,
            "content_identity": pinned_eval_dataset.content_identity,
            "prepared_data_artifact_id": (
                str(pinned_prepared.id) if pinned_prepared is not None else None
            ),
            "plugin_registration_id": str(pinned_registration.id),
            "plugin_id": pinned_registration.plugin_id,
            "plugin_version": pinned_registration.version,
            "workflow_metadata": workflow_payload["metadata"],
            "model_local_path": str(model_local_path),
            "evaluation_data_local_path": (
                str(eval_local_path) if eval_local_path is not None else None
            ),
            "staging_prefix": staging_prefix,
            "staging_dir": str(staging_dir),
        },
    )


class _CompletedEvaluationPayload:
    def __init__(
        self,
        *,
        metrics: dict[str, float],
        summary: str,
        artifact_refs: tuple[ArtifactDescriptor, ...],
        output_metadata: dict[str, Any],
    ) -> None:
        self.metrics = metrics
        self.summary = summary
        self.artifact_refs = artifact_refs
        self.output_metadata = output_metadata


class ModelEvaluationCoordinator:
    """Coordinate P0 model evaluation and Quality Gate across short Tx1-Tx4 boundaries."""

    def __init__(
        self,
        session_factory: Callable[[], Session],
        artifact_store: LocalArtifactStore,
        *,
        capability_verifier: Callable[
            [PluginCapabilityVerificationInput], ResolvedCapability
        ] = verify_capability_snapshot,
        invocation_capacity: int = 128,
    ) -> None:
        self._sessions = session_factory
        self._artifact_store = artifact_store
        self._verifier = capability_verifier
        self._invocation_guard = (
            _INVOCATIONS
            if invocation_capacity == 128
            else _EvaluationInvocationGuard(invocation_capacity)
        )

    def execute_evaluation(
        self, workflow_id: uuid.UUID, actor: ActorContext
    ) -> EvaluationStageOutcome:
        require_role(actor, Role.ML_ENGINEER)
        with self._invocation_guard.claim(workflow_id):
            return self._run_evaluation_unlocked(workflow_id, actor)

    def execute_quality_gate(
        self, workflow_id: uuid.UUID, actor: ActorContext
    ) -> QualityGateExecutionOutcome:
        require_role(actor, Role.ML_ENGINEER)
        with self._invocation_guard.claim(workflow_id):
            return self._run_quality_gate_unlocked(workflow_id, actor)

    def execute_evaluation_and_gate(
        self, workflow_id: uuid.UUID, actor: ActorContext
    ) -> EvaluationStageOutcome | QualityGateExecutionOutcome:
        eval_outcome = self.execute_evaluation(workflow_id, actor)
        if isinstance(eval_outcome, EvaluationInvalidConfigurationOutcome):
            return eval_outcome
        if eval_outcome.evaluation_result is None:
            return eval_outcome
        return self.execute_quality_gate(workflow_id, actor)

    def _run_evaluation_unlocked(
        self, workflow_id: uuid.UUID, actor: ActorContext
    ) -> EvaluationStageOutcome:
        # Tx1: lock Workflow, check prerequisites, resolve eval input, create CREATED run.
        with self._sessions() as session, session.begin():
            workflow, pinned_validation = _require_eligible_workflow_and_validation(
                session, workflow_id, actor, require_no_run=True
            )
            try:
                config = LifecycleConfig.model_validate(workflow.lifecycle_config)
            except (ValidationError, ValueError, TypeError):
                failed_workflow = _fail_workflow_evaluation(
                    session, workflow, EvaluationFailureCode.CONTEXT_INVALID
                )
                return EvaluationInvalidConfigurationOutcome(workflow=failed_workflow)

            model_query = ModelLifecycleQueryService(session)
            training_run = model_query.find_training_run_by_workflow(workflow.id)
            if training_run is None or training_run.status is not TrainingRunStatus.SUCCEEDED:
                raise EvaluationNotAllowedError(
                    "Evaluation requires a SUCCEEDED TrainingRun for the Workflow"
                )
            pinned_model = model_query.find_model_version_by_training_run(training_run.id)
            if pinned_model is None:
                raise EvaluationNotAllowedError(
                    "Evaluation requires a registered ModelVersion from the TrainingRun"
                )

            if (
                training_run.source_dataset_version_id != workflow.source_dataset_version_id
                or training_run.plugin_registration_id != workflow.plugin_registration_id
            ):
                return EvaluationExecutionOutcome(
                    workflow=_fail_workflow_evaluation(
                        session, workflow, EvaluationFailureCode.CONTEXT_INVALID
                    ),
                    evaluation_run=None,
                    evaluation_result=None,
                )

            dataset_query = DatasetQueryService(session)
            pinned_prepared: PreparedDataArtifactSnapshot | None = None
            if (
                workflow.source_dataset_version_id == workflow.evaluation_dataset_version_id
                and config.preprocessing_enabled
            ):
                prep_op = dataset_query.find_preprocessing_operation_by_workflow(workflow.id)
                if prep_op is None or prep_op.status is not PreprocessingStatus.SUCCEEDED:
                    raise EvaluationNotAllowedError(
                        "Same-dataset evaluation with preprocessing enabled requires a "
                        "SUCCEEDED PreprocessingOperation"
                    )
                pinned_prepared = dataset_query.find_prepared_data_artifact_by_operation(prep_op.id)
                if (
                    pinned_prepared is None
                    or prep_op.source_dataset_version_id != workflow.evaluation_dataset_version_id
                ):
                    return EvaluationExecutionOutcome(
                        workflow=_fail_workflow_evaluation(
                            session, workflow, EvaluationFailureCode.INPUT_UNAVAILABLE
                        ),
                        evaluation_run=None,
                        evaluation_result=None,
                    )

            try:
                pinned_eval_dataset = dataset_query.require_dataset_version(
                    workflow.evaluation_dataset_version_id
                )
            except DatasetVersionNotFoundError:
                return EvaluationExecutionOutcome(
                    workflow=_fail_workflow_evaluation(
                        session, workflow, EvaluationFailureCode.INPUT_UNAVAILABLE
                    ),
                    evaluation_run=None,
                    evaluation_result=None,
                )

            try:
                pinned_registration = PluginRegistryQueryService(session).require_registration(
                    workflow.plugin_registration_id
                )
            except PluginRegistrationNotFoundError:
                return EvaluationExecutionOutcome(
                    workflow=_fail_workflow_evaluation(
                        session,
                        workflow,
                        EvaluationFailureCode.PLUGIN_UNAVAILABLE,
                        required_capability=PluginCapability.EVALUATION,
                    ),
                    evaluation_run=None,
                    evaluation_result=None,
                )

            if (
                pinned_eval_dataset.id != workflow.evaluation_dataset_version_id
                or pinned_registration.id != workflow.plugin_registration_id
            ):
                return EvaluationExecutionOutcome(
                    workflow=_fail_workflow_evaluation(
                        session, workflow, EvaluationFailureCode.CONTEXT_INVALID
                    ),
                    evaluation_run=None,
                    evaluation_result=None,
                )

            try:
                created_run = EvaluationCommandService(session).create_evaluation_run(
                    CreateEvaluationRunCommand(
                        workflow_id=workflow.id,
                        model_version_id=pinned_model.id,
                        evaluation_dataset_version_id=pinned_eval_dataset.id,
                        prepared_data_artifact_id=(
                            pinned_prepared.id if pinned_prepared is not None else None
                        ),
                        plugin_registration_id=pinned_registration.id,
                        evaluation_config=json_object_value(config.evaluation_config),
                    )
                )
            except EvaluationInputProvenanceError:
                return EvaluationExecutionOutcome(
                    workflow=_fail_workflow_evaluation(
                        session, workflow, EvaluationFailureCode.CONTEXT_INVALID
                    ),
                    evaluation_run=None,
                    evaluation_result=None,
                )

            effective_data_ref = (
                pinned_prepared.artifact_ref
                if pinned_prepared is not None
                else pinned_eval_dataset.manifest_ref
            )
            if not effective_data_ref.strip():
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    EvaluationFailureCode.INPUT_UNAVAILABLE,
                )

            if not pinned_model.model_artifact_ref.strip():
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    EvaluationFailureCode.MODEL_UNAVAILABLE,
                )

            if (
                pinned_registration.status.value != "ACTIVE"
                or pinned_registration.validation_status.value != "VALID"
                or PluginCapability.EVALUATION not in pinned_registration.capabilities
            ):
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    EvaluationFailureCode.PLUGIN_UNAVAILABLE,
                    required_capability=PluginCapability.EVALUATION,
                )

            try:
                verification_input = PluginCapabilityVerificationInput.from_registration(
                    pinned_registration,
                    ResolvePluginCapabilityCommand(
                        plugin_id=pinned_registration.plugin_id,
                        version=pinned_registration.version,
                        required_capability=PluginCapability.EVALUATION,
                    ),
                )
            except ValueError:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    EvaluationFailureCode.CONTEXT_INVALID,
                    required_capability=PluginCapability.EVALUATION,
                )

            pinned_workflow = _to_snapshot(workflow)

        # Detached preparation (outside DB sessions, transactions, and row locks).
        try:
            model_local_path = self._artifact_store.get(pinned_model.model_artifact_ref)
            if not self._artifact_store.verify(
                pinned_model.model_artifact_ref, pinned_model.model_artifact_hash
            ):
                return self._record_preparation_failure(
                    pinned_workflow,
                    pinned_validation,
                    created_run,
                    actor,
                    EvaluationFailureCode.MODEL_UNAVAILABLE,
                )
        except ArtifactStoreError:
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_run,
                actor,
                EvaluationFailureCode.MODEL_UNAVAILABLE,
            )

        eval_local_path: Path | None = None
        try:
            if pinned_prepared is not None:
                eval_local_path = self._artifact_store.get(pinned_prepared.artifact_ref)
                if not self._artifact_store.verify(
                    pinned_prepared.artifact_ref, pinned_prepared.artifact_hash
                ):
                    return self._record_preparation_failure(
                        pinned_workflow,
                        pinned_validation,
                        created_run,
                        actor,
                        EvaluationFailureCode.INPUT_UNAVAILABLE,
                    )
            elif pinned_eval_dataset.manifest_ref.startswith("local://"):
                if self._artifact_store.exists(pinned_eval_dataset.manifest_ref):
                    eval_local_path = self._artifact_store.get(pinned_eval_dataset.manifest_ref)
        except ArtifactStoreError:
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_run,
                actor,
                EvaluationFailureCode.INPUT_UNAVAILABLE,
            )

        try:
            staging_prefix, staging_dir = _allocate_evaluation_staging(
                self._artifact_store, workflow_id, created_run.id
            )
        except ArtifactStoreError:
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_run,
                actor,
                EvaluationFailureCode.PREPARATION_FAILED,
            )

        try:
            resolved = self._verifier(verification_input)
        except PluginManagementError:
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_run,
                actor,
                EvaluationFailureCode.PLUGIN_UNAVAILABLE,
                required_capability=PluginCapability.EVALUATION,
            )

        if (
            resolved.plugin_registration_id != pinned_registration.id
            or resolved.plugin_id != pinned_registration.plugin_id
            or resolved.version != pinned_registration.version
            or resolved.capability_type is not PluginCapability.EVALUATION
            or not isinstance(resolved.handle, EvaluationCapability)
        ):
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_run,
                actor,
                EvaluationFailureCode.CONTEXT_INVALID,
                required_capability=PluginCapability.EVALUATION,
            )

        eval_input = _build_evaluation_input(
            pinned_workflow,
            pinned_model,
            pinned_eval_dataset,
            pinned_prepared,
            pinned_registration,
            created_run,
            config,
            model_local_path=model_local_path,
            eval_local_path=eval_local_path,
            staging_prefix=staging_prefix,
            staging_dir=staging_dir,
        )

        # Tx2: fresh locked admission transaction (Workflow before EvaluationRun).
        admitted_run = self._admit_running(
            pinned_workflow,
            pinned_validation,
            pinned_model,
            pinned_eval_dataset,
            pinned_prepared,
            created_run,
            verification_input,
            actor,
        )
        if isinstance(admitted_run, EvaluationExecutionOutcome):
            return admitted_run

        # Detached plugin invocation and optional evaluation artifact sealing.
        execution_result = self._execute_and_seal(
            resolved.handle,
            eval_input,
            workflow_id=pinned_workflow.id,
            evaluation_run_id=admitted_run.id,
            staging_prefix=staging_prefix,
            staging_dir=staging_dir,
        )

        # Tx3: fresh atomic completion or failure transaction (Workflow before EvaluationRun).
        return self._complete_or_fail_running(
            pinned_workflow,
            pinned_validation,
            admitted_run,
            actor,
            execution_result,
        )

    @staticmethod
    def _fail_both_in_tx(
        session: Session,
        workflow: Workflow,
        evaluation_run_id: uuid.UUID,
        code: EvaluationFailureCode,
        *,
        required_capability: PluginCapability | None = None,
    ) -> EvaluationExecutionOutcome:
        failed_run = EvaluationCommandService(session).fail_evaluation(
            FailEvaluationCommand(
                evaluation_run_id=evaluation_run_id,
                error_info=EvaluationErrorInfo.for_code(code),
            )
        )
        failed_workflow = _fail_workflow_evaluation(
            session,
            workflow,
            code,
            required_capability=required_capability,
        )
        return EvaluationExecutionOutcome(
            workflow=failed_workflow,
            evaluation_run=failed_run,
            evaluation_result=None,
        )

    def _record_preparation_failure(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        created_run: EvaluationRunSnapshot,
        actor: ActorContext,
        code: EvaluationFailureCode,
        *,
        required_capability: PluginCapability | None = None,
    ) -> EvaluationExecutionOutcome:
        with self._sessions() as session, session.begin():
            workflow, validation = _require_eligible_workflow_and_validation(
                session, pinned_workflow.id, actor
            )
            if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                raise EvaluationContextChangedError(
                    "Workflow context changed before recording evaluation preparation failure"
                )
            current_run = EvaluationQueryService(session).find_evaluation_run_by_workflow(
                pinned_workflow.id
            )
            if (
                current_run is None
                or current_run.id != created_run.id
                or current_run.status is not EvaluationRunStatus.CREATED
            ):
                raise EvaluationConflictError(
                    "EvaluationRun state changed before recording preparation failure"
                )
            return self._fail_both_in_tx(
                session,
                workflow,
                created_run.id,
                code,
                required_capability=required_capability,
            )

    def _admit_running(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        pinned_model: ModelVersionSnapshot,
        pinned_eval_dataset: DatasetVersionSnapshot,
        pinned_prepared: PreparedDataArtifactSnapshot | None,
        created_run: EvaluationRunSnapshot,
        verification_input: PluginCapabilityVerificationInput,
        actor: ActorContext,
    ) -> EvaluationRunSnapshot | EvaluationExecutionOutcome:
        with self._sessions() as session, session.begin():
            workflow, validation = _require_eligible_workflow_and_validation(
                session, pinned_workflow.id, actor
            )
            if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                raise EvaluationContextChangedError(
                    "Workflow or validation context changed during evaluation preparation"
                )

            current_run = EvaluationQueryService(session).find_evaluation_run_by_workflow(
                pinned_workflow.id
            )
            if (
                current_run is None
                or current_run.id != created_run.id
                or current_run.status is not EvaluationRunStatus.CREATED
                or current_run != created_run
            ):
                raise EvaluationConflictError("EvaluationRun is no longer eligible for admission")

            current_model = ModelLifecycleQueryService(session).get_model_version(pinned_model.id)
            if current_model is None:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    EvaluationFailureCode.MODEL_UNAVAILABLE,
                )
            if current_model != pinned_model:
                raise EvaluationContextChangedError(
                    "Pinned ModelVersion changed during evaluation preparation"
                )

            dataset_query = DatasetQueryService(session)
            eval_dataset = dataset_query.get_dataset_version(
                pinned_workflow.evaluation_dataset_version_id
            )
            if eval_dataset is None:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    EvaluationFailureCode.INPUT_UNAVAILABLE,
                )
            if not _same_dataset_snapshot(eval_dataset, pinned_eval_dataset):
                raise EvaluationContextChangedError(
                    "Pinned evaluation DatasetVersion changed during evaluation preparation"
                )

            if pinned_prepared is not None:
                current_prepared = dataset_query.get_prepared_data_artifact(pinned_prepared.id)
                if current_prepared is None or not current_prepared.artifact_ref.strip():
                    return self._fail_both_in_tx(
                        session,
                        workflow,
                        created_run.id,
                        EvaluationFailureCode.INPUT_UNAVAILABLE,
                    )
                if current_prepared != pinned_prepared:
                    raise EvaluationContextChangedError(
                        "Pinned PreparedDataArtifact changed during evaluation preparation"
                    )
            elif not eval_dataset.manifest_ref.strip():
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    EvaluationFailureCode.INPUT_UNAVAILABLE,
                )

            registration = PluginRegistryQueryService(session).get_registration(
                pinned_workflow.plugin_registration_id
            )
            if registration is None:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    EvaluationFailureCode.PLUGIN_UNAVAILABLE,
                    required_capability=PluginCapability.EVALUATION,
                )
            if not _same_release_identity(registration, verification_input):
                raise EvaluationContextChangedError(
                    "Pinned plugin registration release changed during evaluation preparation"
                )
            if (
                registration.status.value != "ACTIVE"
                or registration.validation_status.value != "VALID"
                or PluginCapability.EVALUATION not in registration.capabilities
            ):
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    EvaluationFailureCode.PLUGIN_UNAVAILABLE,
                    required_capability=PluginCapability.EVALUATION,
                )

            return EvaluationCommandService(session).mark_evaluation_running(
                MarkEvaluationRunningCommand(evaluation_run_id=created_run.id)
            )

    def _execute_and_seal(
        self,
        handle: EvaluationCapability,
        eval_input: EvaluationInput,
        *,
        workflow_id: uuid.UUID,
        evaluation_run_id: uuid.UUID,
        staging_prefix: str,
        staging_dir: Path,
    ) -> tuple[
        _CompletedEvaluationPayload | None,
        EvaluationFailureCode | None,
        PluginCapability | None,
    ]:
        try:
            output = handle.evaluate(eval_input)
        except SQLAlchemyError:
            raise
        except Exception:
            return None, EvaluationFailureCode.EXECUTION_FAILED, PluginCapability.EVALUATION

        if not isinstance(output, EvaluationOutput):
            return None, EvaluationFailureCode.OUTPUT_INVALID, None

        if not isinstance(output.summary, str) or not isinstance(output.artifacts, (tuple, list)):
            return None, EvaluationFailureCode.OUTPUT_INVALID, None

        try:
            validated_metrics = _validate_metrics_map(output.metrics)
            detached_output_meta = json_object_value(output.output_metadata)
            if not isinstance(detached_output_meta, dict):
                return None, EvaluationFailureCode.OUTPUT_INVALID, None
        except (ValidationError, ValueError, TypeError):
            return None, EvaluationFailureCode.OUTPUT_INVALID, None

        sealed_descriptors: list[ArtifactDescriptor] = []
        for item in output.artifacts:
            if not isinstance(item, ArtifactDescriptor):
                return None, EvaluationFailureCode.OUTPUT_INVALID, None
            try:
                detached_item_meta = json_object_value(item.metadata)
            except (ValidationError, ValueError, TypeError):
                return None, EvaluationFailureCode.ARTIFACT_INVALID, None
            if not isinstance(detached_item_meta, dict) or not isinstance(item.artifact_ref, str):
                return None, EvaluationFailureCode.ARTIFACT_INVALID, None

            ref = item.artifact_ref
            if not ref.strip():
                return None, EvaluationFailureCode.ARTIFACT_INVALID, None
            if item.artifact_hash is not None and (
                not isinstance(item.artifact_hash, str)
                or _SHA256_PATTERN.fullmatch(item.artifact_hash) is None
            ):
                return None, EvaluationFailureCode.ARTIFACT_INVALID, None

            if ref.startswith(staging_prefix + "/"):
                leaf = ref.removeprefix(staging_prefix + "/")
                if (
                    not leaf
                    or "/" in leaf
                    or "\\" in leaf
                    or leaf in {".", ".."}
                    or leaf.startswith(".seal.")
                    or leaf.endswith(".part")
                ):
                    return None, EvaluationFailureCode.ARTIFACT_INVALID, None
                staged_path = staging_dir / leaf
                logical_key = f"evaluations/{workflow_id}/{evaluation_run_id}/{uuid.uuid4()}/{leaf}"
                try:
                    sealed = self._artifact_store.put(
                        staged_path,
                        logical_key,
                        metadata=detached_item_meta,
                    )
                except ArtifactStoreError:
                    return None, EvaluationFailureCode.ARTIFACT_INVALID, None
                if item.artifact_hash is not None and sealed.artifact_hash != item.artifact_hash:
                    return None, EvaluationFailureCode.ARTIFACT_INVALID, None
                sealed_descriptors.append(sealed)
            elif ref.startswith("local://"):
                expected_eval_prefix = f"local://evaluations/{workflow_id}/{evaluation_run_id}/"
                if not ref.startswith(expected_eval_prefix):
                    return None, EvaluationFailureCode.ARTIFACT_INVALID, None
                try:
                    if not self._artifact_store.exists(ref):
                        return None, EvaluationFailureCode.ARTIFACT_INVALID, None
                    if item.artifact_hash is not None and not self._artifact_store.verify(
                        ref, item.artifact_hash
                    ):
                        return None, EvaluationFailureCode.ARTIFACT_INVALID, None
                    self._artifact_store.get(ref)
                except ArtifactStoreError:
                    return None, EvaluationFailureCode.ARTIFACT_INVALID, None
                sealed_descriptors.append(
                    ArtifactDescriptor(
                        artifact_ref=ref,
                        artifact_hash=item.artifact_hash,
                        metadata=detached_item_meta,
                    )
                )
            elif ref.startswith("fake://") and len(ref) > len("fake://"):
                sealed_descriptors.append(
                    ArtifactDescriptor(
                        artifact_ref=ref,
                        artifact_hash=item.artifact_hash,
                        metadata=detached_item_meta,
                    )
                )
            else:
                return None, EvaluationFailureCode.ARTIFACT_INVALID, None

        payload = _CompletedEvaluationPayload(
            metrics={str(k): float(v) for k, v in validated_metrics.items()},
            summary=output.summary,
            artifact_refs=tuple(sealed_descriptors),
            output_metadata=detached_output_meta,
        )
        return payload, None, None

    def _complete_or_fail_running(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        admitted_run: EvaluationRunSnapshot,
        actor: ActorContext,
        execution_result: tuple[
            _CompletedEvaluationPayload | None,
            EvaluationFailureCode | None,
            PluginCapability | None,
        ],
    ) -> EvaluationExecutionOutcome:
        payload, failure_code, failure_capability = execution_result
        try:
            with self._sessions() as session, session.begin():
                workflow, validation = _require_eligible_workflow_and_validation(
                    session, pinned_workflow.id, actor
                )
                if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                    raise EvaluationContextChangedError(
                        "Workflow context changed during evaluation execution"
                    )
                current_run = EvaluationQueryService(session).find_evaluation_run_by_workflow(
                    pinned_workflow.id
                )
                if (
                    current_run is None
                    or current_run.id != admitted_run.id
                    or current_run.status is not EvaluationRunStatus.RUNNING
                    or current_run != admitted_run
                ):
                    raise EvaluationConflictError(
                        "EvaluationRun state changed during evaluation execution"
                    )

                if failure_code is not None:
                    return self._fail_both_in_tx(
                        session,
                        workflow,
                        admitted_run.id,
                        failure_code,
                        required_capability=failure_capability,
                    )

                assert payload is not None
                completion = EvaluationCommandService(session).complete_evaluation(
                    CompleteEvaluationCommand(
                        evaluation_run_id=admitted_run.id,
                        metrics=payload.metrics,
                        summary=payload.summary,
                        artifact_refs=payload.artifact_refs,
                        output_metadata=payload.output_metadata,
                    )
                )
                return EvaluationExecutionOutcome(
                    workflow=_to_snapshot(workflow),
                    evaluation_run=completion.evaluation_run,
                    evaluation_result=completion.evaluation_result,
                )
        except (EvaluationConflictError, EvaluationContextChangedError):
            raise
        except (EvaluationError, ValidationError, ValueError, TypeError):
            if failure_code is not None:
                raise
            return self._record_running_failure(
                pinned_workflow,
                pinned_validation,
                admitted_run,
                actor,
                EvaluationFailureCode.RESULT_PERSISTENCE_FAILED,
            )

    def _record_running_failure(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        admitted_run: EvaluationRunSnapshot,
        actor: ActorContext,
        code: EvaluationFailureCode,
    ) -> EvaluationExecutionOutcome:
        with self._sessions() as session, session.begin():
            workflow, validation = _require_eligible_workflow_and_validation(
                session, pinned_workflow.id, actor
            )
            if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                raise EvaluationContextChangedError(
                    "Workflow context changed before recording evaluation persistence failure"
                )
            current_run = EvaluationQueryService(session).find_evaluation_run_by_workflow(
                pinned_workflow.id
            )
            if (
                current_run is None
                or current_run.id != admitted_run.id
                or current_run.status is not EvaluationRunStatus.RUNNING
            ):
                raise EvaluationConflictError(
                    "EvaluationRun state changed before recording persistence failure"
                )
            return self._fail_both_in_tx(session, workflow, admitted_run.id, code)

    def _run_quality_gate_unlocked(
        self, workflow_id: uuid.UUID, actor: ActorContext
    ) -> QualityGateExecutionOutcome:
        # Tx4: lock Workflow, run deterministic Core Quality Gate, persist decision or FAILED.
        with self._sessions() as session, session.begin():
            workflow = WorkflowRepository(session).get_for_update(workflow_id)
            if workflow is None:
                raise WorkflowNotFoundError(workflow_id)
            if workflow.initiated_by != actor.actor_id:
                raise WorkflowOwnershipError(workflow_id)

            eval_query = EvaluationQueryService(session)
            try:
                eval_run = eval_query.find_evaluation_run_by_workflow(workflow_id)
            except (ValidationError, ValueError, TypeError):
                if workflow.state is not WorkflowState.IN_PROGRESS:
                    raise QualityGateNotAllowedError(
                        f"Quality Gate requires IN_PROGRESS, got {workflow.state}"
                    ) from None
                return QualityGateExecutionOutcome(
                    workflow=_fail_workflow_quality_gate(
                        session, workflow, QualityGateFailureCode.EVIDENCE_UNAVAILABLE
                    ),
                    evaluation_run=None,
                    evaluation_result=None,
                    quality_gate_result=None,
                )

            eval_result: EvaluationResultSnapshot | None = None
            if eval_run is not None and eval_run.status is EvaluationRunStatus.SUCCEEDED:
                try:
                    eval_result = eval_query.find_evaluation_result_by_run(eval_run.id)
                except (ValidationError, ValueError, TypeError):
                    eval_result = None

            if eval_result is not None:
                existing_gate = eval_query.find_quality_gate_result_by_evaluation_result(
                    eval_result.id
                )
                if existing_gate is not None:
                    raise QualityGateAlreadyRecordedError(
                        f"QualityGateResult already recorded for Workflow: {workflow_id}"
                    )

            if workflow.state is not WorkflowState.IN_PROGRESS:
                raise QualityGateNotAllowedError(
                    f"Quality Gate requires IN_PROGRESS, got {workflow.state}"
                )

            if eval_run is None or eval_run.status is not EvaluationRunStatus.SUCCEEDED:
                raise QualityGateNotAllowedError(
                    "Quality Gate requires a SUCCEEDED EvaluationRun for the Workflow"
                )

            if eval_result is None:
                return QualityGateExecutionOutcome(
                    workflow=_fail_workflow_quality_gate(
                        session, workflow, QualityGateFailureCode.EVIDENCE_UNAVAILABLE
                    ),
                    evaluation_run=eval_run,
                    evaluation_result=None,
                    quality_gate_result=None,
                )

            if (
                eval_run.workflow_id != workflow.id
                or eval_run.evaluation_dataset_version_id != workflow.evaluation_dataset_version_id
                or eval_run.plugin_registration_id != workflow.plugin_registration_id
            ):
                return QualityGateExecutionOutcome(
                    workflow=_fail_workflow_quality_gate(
                        session, workflow, QualityGateFailureCode.EVALUATION_INVALID
                    ),
                    evaluation_run=eval_run,
                    evaluation_result=eval_result,
                    quality_gate_result=None,
                )

            try:
                gate_evaluation = EvaluationCommandService(session).evaluate_quality_gate(
                    EvaluateQualityGateCommand(
                        evaluation_result_id=eval_result.id,
                        quality_gate_policy_id=workflow.quality_gate_policy_id,
                    )
                )
            except DuplicateQualityGateResultError as exc:
                raise QualityGateAlreadyRecordedError(
                    f"QualityGateResult already recorded for Workflow: {workflow_id}"
                ) from exc
            except (QualityGatePolicyNotFoundError, QualityGatePolicyDisabledError):
                return QualityGateExecutionOutcome(
                    workflow=_fail_workflow_quality_gate(
                        session, workflow, QualityGateFailureCode.POLICY_UNAVAILABLE
                    ),
                    evaluation_run=eval_run,
                    evaluation_result=eval_result,
                    quality_gate_result=None,
                )
            except EvaluationResultNotFoundError:
                return QualityGateExecutionOutcome(
                    workflow=_fail_workflow_quality_gate(
                        session, workflow, QualityGateFailureCode.EVIDENCE_UNAVAILABLE
                    ),
                    evaluation_run=eval_run,
                    evaluation_result=None,
                    quality_gate_result=None,
                )
            except QualityGateMissingMetricError:
                return QualityGateExecutionOutcome(
                    workflow=_fail_workflow_quality_gate(
                        session, workflow, QualityGateFailureCode.METRIC_MISSING
                    ),
                    evaluation_run=eval_run,
                    evaluation_result=eval_result,
                    quality_gate_result=None,
                )
            except (QualityGateTechnicalError, ValidationError, ValueError, TypeError):
                return QualityGateExecutionOutcome(
                    workflow=_fail_workflow_quality_gate(
                        session, workflow, QualityGateFailureCode.EVALUATION_INVALID
                    ),
                    evaluation_run=eval_run,
                    evaluation_result=eval_result,
                    quality_gate_result=None,
                )

            gate_result = gate_evaluation.quality_gate_result
            if gate_result.decision is QualityGateDecision.FAIL:
                require_transition(workflow.state, WorkflowState.GATE_FAILED)
                workflow.state = WorkflowState.GATE_FAILED
                workflow.completed_at = datetime.now(UTC)
                workflow.failure_reason = None
                session.flush()

            return QualityGateExecutionOutcome(
                workflow=_to_snapshot(workflow),
                evaluation_run=eval_run,
                evaluation_result=eval_result,
                quality_gate_result=gate_result,
            )
