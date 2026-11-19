"""Public command and query services for the Model Lifecycle module."""

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.dataset import PreprocessingStatus
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.model_lifecycle.contracts import (
    TrainingCompletionEnvelope,
    TrainingErrorInfo,
    TrainingFailureCode,
    TrainingRunStatus,
    published_model_identity,
)
from ai_lifecycle.model_lifecycle.errors import (
    DuplicateModelVersionError,
    ModelRegistrationNotEligibleError,
    ModelVersionNotFoundError,
    TrainingConflictError,
    TrainingInputProvenanceError,
    TrainingRunNotFoundError,
)
from ai_lifecycle.model_lifecycle.models import ModelVersion, TrainingRun
from ai_lifecycle.model_lifecycle.repository import ModelVersionRepository, TrainingRunRepository
from ai_lifecycle.model_lifecycle.schemas import (
    CompleteTrainingRunCommand,
    CreateTrainingRunCommand,
    FailTrainingRunCommand,
    MarkTrainingRunningCommand,
    RegisterModelVersionCommand,
)
from ai_lifecycle.model_lifecycle.snapshots import ModelVersionSnapshot, TrainingRunSnapshot
from ai_lifecycle.plugin_management.service import PluginRegistryQueryService


def _to_training_run_snapshot(training_run: TrainingRun) -> TrainingRunSnapshot:
    completion = (
        TrainingCompletionEnvelope.model_validate(training_run.metadata_.get("completion"))
        if training_run.status == TrainingRunStatus.SUCCEEDED
        else None
    )
    return TrainingRunSnapshot(
        id=training_run.id,
        workflow_id=training_run.workflow_id,
        source_dataset_version_id=training_run.source_dataset_version_id,
        prepared_data_artifact_id=training_run.prepared_data_artifact_id,
        plugin_registration_id=training_run.plugin_registration_id,
        training_config=training_run.training_config,
        status=training_run.status,
        started_at=training_run.started_at,
        completed_at=training_run.completed_at,
        error_info=TrainingErrorInfo.model_validate(training_run.error_info)
        if training_run.error_info is not None
        else None,
        metadata=training_run.metadata_,
        training_summary=completion.training_summary if completion else None,
        training_metrics=completion.training_metrics if completion else None,
        output_metadata=completion.output_metadata if completion else None,
        produced_model_artifact=completion.produced_model_artifact if completion else None,
    )


def _to_model_version_snapshot(model_version: ModelVersion) -> ModelVersionSnapshot:
    return ModelVersionSnapshot(
        id=model_version.id,
        training_run_id=model_version.training_run_id,
        model_artifact_ref=model_version.model_artifact_ref,
        model_artifact_hash=model_version.model_artifact_hash,
        created_at=model_version.created_at,
        metadata=model_version.metadata_,
    )


class ModelLifecycleCommandService:
    """Flush-only training and model-registration commands; callers own commit/rollback.

    Callers (such as ModelTrainingCoordinator) own Workflow state checks, actor
    authorization, Workflow-before-TrainingRun lock ordering, and detached plugin
    and LocalArtifactStore execution outside ordinary database transactions.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._run_repo = TrainingRunRepository(session)
        self._version_repo = ModelVersionRepository(session)
        self._dataset_query = DatasetQueryService(session)
        self._plugin_query = PluginRegistryQueryService(session)

    def create_training_run(self, command: CreateTrainingRunCommand) -> TrainingRunSnapshot:
        command = CreateTrainingRunCommand.model_validate(command)
        if self._run_repo.find_by_workflow(command.workflow_id) is not None:
            raise TrainingConflictError(
                f"Workflow already has a TrainingRun: {command.workflow_id}"
            )

        self._dataset_query.require_dataset_version(command.source_dataset_version_id)
        self._plugin_query.require_registration(command.plugin_registration_id)

        if command.prepared_data_artifact_id is not None:
            artifact = self._dataset_query.get_prepared_data_artifact(
                command.prepared_data_artifact_id
            )
            if artifact is None:
                raise TrainingInputProvenanceError(
                    f"PreparedDataArtifact not found: {command.prepared_data_artifact_id}"
                )
            operation = self._dataset_query.get_preprocessing_operation(
                artifact.preprocessing_operation_id
            )
            if (
                operation is None
                or operation.status is not PreprocessingStatus.SUCCEEDED
                or operation.source_dataset_version_id != command.source_dataset_version_id
            ):
                raise TrainingInputProvenanceError(
                    "PreparedDataArtifact does not trace to a SUCCEEDED operation on "
                    "the exact source_dataset_version_id"
                )

        training_run = TrainingRun(
            id=uuid.uuid4(),
            workflow_id=command.workflow_id,
            source_dataset_version_id=command.source_dataset_version_id,
            prepared_data_artifact_id=command.prepared_data_artifact_id,
            plugin_registration_id=command.plugin_registration_id,
            training_config=json_object_value(command.training_config),
            status=TrainingRunStatus.CREATED,
            started_at=None,
            completed_at=None,
            error_info=None,
            metadata_=json_object_value(command.metadata),
        )
        self._run_repo.add(training_run)
        self._session.flush()
        return _to_training_run_snapshot(training_run)

    def _locked_training_run(
        self, training_run_id: uuid.UUID, allowed: set[TrainingRunStatus]
    ) -> TrainingRun:
        training_run = self._run_repo.get_for_update(training_run_id)
        if training_run is None:
            raise TrainingRunNotFoundError(training_run_id)
        if training_run.status not in allowed:
            raise TrainingConflictError("TrainingRun transition conflicts with current status")
        _to_training_run_snapshot(training_run)
        if self._version_repo.find_by_training_run(training_run_id) is not None:
            raise ValueError("Unfinished TrainingRun cannot already have a ModelVersion")
        return training_run

    def mark_training_running(
        self, command: MarkTrainingRunningCommand | uuid.UUID
    ) -> TrainingRunSnapshot:
        checked = (
            MarkTrainingRunningCommand(training_run_id=command)
            if isinstance(command, uuid.UUID)
            else MarkTrainingRunningCommand.model_validate(command)
        )
        training_run = self._locked_training_run(
            checked.training_run_id, {TrainingRunStatus.CREATED}
        )
        training_run.status = TrainingRunStatus.RUNNING
        training_run.started_at = datetime.now(UTC)
        self._session.flush()
        return _to_training_run_snapshot(training_run)

    def complete_training_run(self, command: CompleteTrainingRunCommand) -> TrainingRunSnapshot:
        command = CompleteTrainingRunCommand.model_validate(command)
        training_run = self._locked_training_run(
            command.training_run_id, {TrainingRunStatus.RUNNING}
        )
        envelope = command.to_envelope()
        now = datetime.now(UTC)
        completed_at = (
            max(now, training_run.started_at) if training_run.started_at is not None else now
        )
        metadata = json_object_value(training_run.metadata_)
        metadata["completion"] = envelope.model_dump(mode="json")
        TrainingRunSnapshot.model_validate(
            _to_training_run_snapshot(training_run).model_copy(
                update={
                    "status": TrainingRunStatus.SUCCEEDED,
                    "completed_at": completed_at,
                    "metadata": metadata,
                    "training_summary": envelope.training_summary,
                    "training_metrics": envelope.training_metrics,
                    "output_metadata": envelope.output_metadata,
                    "produced_model_artifact": envelope.produced_model_artifact,
                }
            )
        )
        training_run.status = TrainingRunStatus.SUCCEEDED
        training_run.completed_at = completed_at
        training_run.metadata_ = metadata
        self._session.flush()
        return _to_training_run_snapshot(training_run)

    def fail_training_run(self, command: FailTrainingRunCommand) -> TrainingRunSnapshot:
        command = FailTrainingRunCommand.model_validate(command)
        training_run = self._locked_training_run(
            command.training_run_id,
            {TrainingRunStatus.CREATED, TrainingRunStatus.RUNNING},
        )
        preparation_codes = {
            TrainingFailureCode.INPUT_UNAVAILABLE,
            TrainingFailureCode.PLUGIN_UNAVAILABLE,
            TrainingFailureCode.CONTEXT_INVALID,
            TrainingFailureCode.PREPARATION_FAILED,
        }
        if (
            training_run.status is TrainingRunStatus.CREATED
            and command.error_info.code not in preparation_codes
        ):
            raise TrainingConflictError(
                "Unadmitted TrainingRun requires a preparation failure code"
            )
        now = datetime.now(UTC)
        completed_at = (
            max(now, training_run.started_at) if training_run.started_at is not None else now
        )
        TrainingRunSnapshot.model_validate(
            _to_training_run_snapshot(training_run).model_copy(
                update={
                    "status": TrainingRunStatus.FAILED,
                    "completed_at": completed_at,
                    "error_info": command.error_info,
                }
            )
        )
        training_run.status = TrainingRunStatus.FAILED
        training_run.completed_at = completed_at
        training_run.error_info = command.error_info.model_dump(mode="json")
        self._session.flush()
        return _to_training_run_snapshot(training_run)

    def register_model_version(self, command: RegisterModelVersionCommand) -> ModelVersionSnapshot:
        command = RegisterModelVersionCommand.model_validate(command)
        training_run = self._run_repo.get_for_update(command.training_run_id)
        if training_run is None:
            raise TrainingRunNotFoundError(command.training_run_id)
        _to_training_run_snapshot(training_run)
        if training_run.status is not TrainingRunStatus.SUCCEEDED:
            raise ModelRegistrationNotEligibleError(
                f"ModelVersion registration requires SUCCEEDED TrainingRun, got "
                f"{training_run.status.value}"
            )
        if self._version_repo.find_by_training_run(training_run.id) is not None:
            raise DuplicateModelVersionError(training_run.id)

        ref_workflow_id, ref_run_id, _ = published_model_identity(command.model_artifact_ref)
        if ref_workflow_id != training_run.workflow_id or ref_run_id != training_run.id:
            raise ModelRegistrationNotEligibleError(
                "Published model artifact reference does not match TrainingRun workflow provenance"
            )

        model_version = ModelVersion(
            id=uuid.uuid4(),
            training_run_id=training_run.id,
            model_artifact_ref=command.model_artifact_ref,
            model_artifact_hash=command.model_artifact_hash,
            created_at=datetime.now(UTC),
            metadata_=json_object_value(command.metadata),
        )
        snapshot = _to_model_version_snapshot(model_version)
        self._version_repo.add(model_version)
        self._session.flush()
        return snapshot


class ModelLifecycleQueryService:
    def __init__(self, session: Session) -> None:
        self._run_repo = TrainingRunRepository(session)
        self._version_repo = ModelVersionRepository(session)

    def _validated_model_version(self, model_version: ModelVersion) -> ModelVersionSnapshot:
        snapshot = _to_model_version_snapshot(model_version)
        run_row = self._run_repo.get(snapshot.training_run_id)
        if run_row is None:
            raise ValueError("ModelVersion is missing its producing TrainingRun")
        run_snapshot = _to_training_run_snapshot(run_row)
        if run_snapshot.status is not TrainingRunStatus.SUCCEEDED:
            raise ValueError("ModelVersion cannot belong to a non-SUCCEEDED TrainingRun")
        ref_workflow_id, ref_run_id, _ = published_model_identity(snapshot.model_artifact_ref)
        if ref_workflow_id != run_snapshot.workflow_id or ref_run_id != run_snapshot.id:
            raise ValueError(
                "ModelVersion artifact reference disagrees with TrainingRun provenance"
            )
        return snapshot

    def get_training_run(self, training_run_id: uuid.UUID) -> TrainingRunSnapshot | None:
        row = self._run_repo.get(training_run_id)
        return None if row is None else _to_training_run_snapshot(row)

    def require_training_run(self, training_run_id: uuid.UUID) -> TrainingRunSnapshot:
        snapshot = self.get_training_run(training_run_id)
        if snapshot is None:
            raise TrainingRunNotFoundError(training_run_id)
        return snapshot

    def find_training_run_by_workflow(self, workflow_id: uuid.UUID) -> TrainingRunSnapshot | None:
        row = self._run_repo.find_by_workflow(workflow_id)
        return None if row is None else _to_training_run_snapshot(row)

    def get_model_version(self, model_version_id: uuid.UUID) -> ModelVersionSnapshot | None:
        row = self._version_repo.get(model_version_id)
        return None if row is None else self._validated_model_version(row)

    def require_model_version(self, model_version_id: uuid.UUID) -> ModelVersionSnapshot:
        snapshot = self.get_model_version(model_version_id)
        if snapshot is None:
            raise ModelVersionNotFoundError(model_version_id)
        return snapshot

    def find_model_version_by_training_run(
        self, training_run_id: uuid.UUID
    ) -> ModelVersionSnapshot | None:
        row = self._version_repo.find_by_training_run(training_run_id)
        return None if row is None else self._validated_model_version(row)
