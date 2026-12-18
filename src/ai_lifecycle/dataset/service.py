import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.events import AuditEventType, RecordAuditEventCommand
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.dataset.errors import (
    DatasetNotFoundError,
    DatasetVersionNotFoundError,
    PreparedDataArtifactNotFoundError,
    PreprocessingConflictError,
    PreprocessingOperationNotFoundError,
)
from ai_lifecycle.dataset.models import (
    Dataset,
    DatasetVersion,
    PreparedDataArtifact,
    PreprocessingOperation,
)
from ai_lifecycle.dataset.preprocessing_contracts import (
    CompletePreprocessingCommand,
    CreatePreprocessingOperationCommand,
    FailPreprocessingCommand,
    MarkPreprocessingRunningCommand,
    PreparedDataArtifactSnapshot,
    PreprocessingCompletion,
    PreprocessingFailureCode,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
)
from ai_lifecycle.dataset.preprocessing_snapshots import (
    to_prepared_data_artifact_snapshot,
    to_preprocessing_operation_snapshot,
)
from ai_lifecycle.dataset.repository import DatasetRepository
from ai_lifecycle.dataset.schemas import (
    CreateDatasetVersionCommand,
    DatasetSnapshot,
    DatasetVersionSnapshot,
    RegisterDatasetCommand,
)


def _to_dataset_snapshot(dataset: Dataset) -> DatasetSnapshot:
    return DatasetSnapshot(
        id=dataset.id,
        name=dataset.name,
        description=dataset.description,
        created_at=dataset.created_at,
        created_by=dataset.created_by,
        metadata=json_object_value(dataset.metadata_),
    )


def _to_dataset_version_snapshot(
    dataset_version: DatasetVersion,
) -> DatasetVersionSnapshot:
    return DatasetVersionSnapshot(
        id=dataset_version.id,
        dataset_id=dataset_version.dataset_id,
        version=dataset_version.version,
        manifest_ref=dataset_version.manifest_ref,
        content_identity=dataset_version.content_identity,
        created_at=dataset_version.created_at,
        created_by=dataset_version.created_by,
        metadata=json_object_value(dataset_version.metadata_),
    )


class DatasetCommandService:
    """Flush-only commands; callers own commit/rollback, including after exceptions.

    Preparation commands are trusted internal orchestration APIs. Before calling,
    the coordinator must authorize ML_ENGINEER/initiating owner, lock and refresh
    Workflow before operation, require committed valid validation evidence and
    exact Workflow/source/plugin/config pins and the expected attempt/phase.
    Dataset never reads foreign persistence or implements these Workflow guards.
    No ordinary transaction/row lock may span plugin execution or artifact I/O.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._repository = DatasetRepository(session)

    def create_preprocessing_operation(
        self, command: CreatePreprocessingOperationCommand
    ) -> PreprocessingOperationSnapshot:
        command = CreatePreprocessingOperationCommand.model_validate(command)
        if (
            self._repository.find_preprocessing_operation_by_workflow(command.workflow_id)
            is not None
        ):
            raise PreprocessingConflictError("Workflow already has a preprocessing operation")
        operation = PreprocessingOperation(
            workflow_id=command.workflow_id,
            source_dataset_version_id=command.source_dataset_version_id,
            plugin_registration_id=command.plugin_registration_id,
            preprocessing_config=json_object_value(command.preprocessing_config),
            metadata_=json_object_value(command.metadata),
            status=PreprocessingStatus.CREATED,
            started_at=None,
            completed_at=None,
            error_info=None,
        )
        self._repository.add_preprocessing_operation(operation)
        # UNIQUE/FK races remain persistence errors; never manufacture durable failure.
        self._session.flush()
        return to_preprocessing_operation_snapshot(operation)

    def _locked_preprocessing_operation(
        self, operation_id: uuid.UUID, allowed: set[PreprocessingStatus]
    ) -> PreprocessingOperation:
        operation = self._repository.get_preprocessing_operation(operation_id, for_update=True)
        if operation is None:
            raise PreprocessingOperationNotFoundError(operation_id)
        if operation.status not in allowed:
            raise PreprocessingConflictError(
                "Preprocessing transition conflicts with current state"
            )
        to_preprocessing_operation_snapshot(operation)
        if self._repository.find_prepared_data_artifact_by_operation(operation_id) is not None:
            raise ValueError("Unfinished preprocessing cannot have an official artifact")
        return operation

    def mark_preprocessing_running(
        self, command: MarkPreprocessingRunningCommand
    ) -> PreprocessingOperationSnapshot:
        command = MarkPreprocessingRunningCommand.model_validate(command)
        operation = self._locked_preprocessing_operation(
            command.preprocessing_operation_id, {PreprocessingStatus.CREATED}
        )
        started_at = datetime.now(UTC)
        operation.status = PreprocessingStatus.RUNNING
        operation.started_at = started_at
        self._session.flush()
        return to_preprocessing_operation_snapshot(operation)

    def fail_preprocessing(
        self, command: FailPreprocessingCommand
    ) -> PreprocessingOperationSnapshot:
        """Caller rechecks the expected phase; a stale preparation attempt must not fail RUNNING."""
        command = FailPreprocessingCommand.model_validate(command)
        operation = self._locked_preprocessing_operation(
            command.preprocessing_operation_id,
            {PreprocessingStatus.CREATED, PreprocessingStatus.RUNNING},
        )
        preparation_codes = {
            PreprocessingFailureCode.INPUT_UNAVAILABLE,
            PreprocessingFailureCode.PLUGIN_UNAVAILABLE,
            PreprocessingFailureCode.CONTEXT_INVALID,
            PreprocessingFailureCode.PREPARATION_FAILED,
        }
        if (
            operation.status == PreprocessingStatus.CREATED
            and command.error_info.code not in preparation_codes
        ):
            raise PreprocessingConflictError("Unadmitted operation requires a preparation failure")
        now = datetime.now(UTC)
        completed_at = max(now, operation.started_at) if operation.started_at is not None else now
        # Validate timestamps/evidence before mutating the identity-mapped row.
        PreprocessingOperationSnapshot.model_validate(
            to_preprocessing_operation_snapshot(operation).model_copy(
                update={
                    "status": PreprocessingStatus.FAILED,
                    "completed_at": completed_at,
                    "error_info": command.error_info,
                }
            )
        )
        operation.status = PreprocessingStatus.FAILED
        operation.completed_at = completed_at
        operation.error_info = command.error_info.model_dump(mode="json")
        self._session.flush()
        return to_preprocessing_operation_snapshot(operation)

    def complete_preprocessing(
        self, command: CompletePreprocessingCommand
    ) -> PreprocessingCompletion:
        """Atomically flush official completion; caller commits or rolls back.

        Trusted coordinator MUST have completed actual D1 sealed-byte/hash,
        no-overwrite and durable publication before calling, outside ordinary DB
        transactions. Descriptor syntax is not proof of those properties. The
        caller also owns authorization, committed prerequisite, exact pin/phase
        rechecks and Workflow-before-operation locking described on this service.
        This internal API performs no artifact/plugin I/O and exposes no user endpoint.
        A flush/commit failure requires caller rollback; it never records FAILED.
        """
        command = CompletePreprocessingCommand.model_validate(command)
        operation = self._locked_preprocessing_operation(
            command.preprocessing_operation_id, {PreprocessingStatus.RUNNING}
        )
        now = datetime.now(UTC)
        completed_at = max(now, operation.started_at) if operation.started_at is not None else now
        metadata = json_object_value(operation.metadata_)
        metadata["completion"] = command.completion.model_dump(mode="json")
        snapshot = PreprocessingOperationSnapshot.model_validate(
            to_preprocessing_operation_snapshot(operation).model_copy(
                update={
                    "status": PreprocessingStatus.SUCCEEDED,
                    "completed_at": completed_at,
                    "metadata": metadata,
                    "preprocessing_summary": command.completion.preprocessing_summary,
                    "applied_config": command.completion.applied_config,
                    "output_metadata": command.completion.output_metadata,
                }
            )
        )
        artifact = PreparedDataArtifact(
            id=uuid.uuid4(),
            preprocessing_operation_id=operation.id,
            artifact_ref=command.prepared_data_ref.artifact_ref,
            artifact_hash=command.prepared_data_ref.artifact_hash,
            created_at=completed_at,
            metadata_=json_object_value(command.prepared_data_ref.metadata),
        )
        # Reuse the accepted aggregate validator before any completion mutation.
        PreprocessingCompletion(
            operation=snapshot,
            prepared_data_artifact=to_prepared_data_artifact_snapshot(artifact),
        )
        operation.status = PreprocessingStatus.SUCCEEDED
        operation.completed_at = completed_at
        operation.metadata_ = metadata
        self._repository.add_prepared_data_artifact(artifact)
        self._session.flush()
        return PreprocessingCompletion(
            operation=to_preprocessing_operation_snapshot(operation),
            prepared_data_artifact=to_prepared_data_artifact_snapshot(artifact),
        )

    def register_dataset(
        self,
        command: RegisterDatasetCommand,
        actor: ActorContext,
    ) -> DatasetSnapshot:
        require_role(actor, Role.ML_ENGINEER)
        command = RegisterDatasetCommand.model_validate(command.model_dump(warnings=False))

        dataset = Dataset(
            name=command.name,
            description=command.description,
            created_by=actor.actor_id,
            metadata_=json_object_value(command.metadata),
        )

        self._repository.add_dataset(dataset)
        self._session.flush()
        AuditCommandService(self._session).record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.DATASET_REGISTERED,
                actor_id=actor.actor_id,
                target_type="dataset",
                target_id=dataset.id,
                details={"name": dataset.name},
            )
        )

        return _to_dataset_snapshot(dataset)

    def create_dataset_version(
        self,
        command: CreateDatasetVersionCommand,
        actor: ActorContext,
    ) -> DatasetVersionSnapshot:
        require_role(actor, Role.ML_ENGINEER)
        command = CreateDatasetVersionCommand.model_validate(command.model_dump(warnings=False))

        dataset = self._repository.get_dataset_for_update(command.dataset_id)

        if dataset is None:
            raise DatasetNotFoundError(command.dataset_id)

        version_number = self._repository.next_version_number(dataset.id)

        dataset_version = DatasetVersion(
            dataset_id=dataset.id,
            version=version_number,
            manifest_ref=command.manifest_ref,
            content_identity=command.content_identity,
            created_by=actor.actor_id,
            metadata_=json_object_value(command.metadata),
        )

        self._repository.add_dataset_version(dataset_version)
        self._session.flush()
        AuditCommandService(self._session).record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.DATASET_VERSION_CREATED,
                actor_id=actor.actor_id,
                target_type="dataset_version",
                target_id=dataset_version.id,
                details={
                    "dataset_id": str(dataset.id),
                    "version": dataset_version.version,
                    "content_identity": dataset_version.content_identity,
                },
            )
        )

        return _to_dataset_version_snapshot(dataset_version)


class DatasetQueryService:
    def __init__(self, session: Session) -> None:
        self._repository = DatasetRepository(session)

    def _validated_preprocessing_operation(
        self, row: PreprocessingOperation, artifact_row: PreparedDataArtifact | None
    ) -> tuple[PreprocessingOperationSnapshot, PreparedDataArtifactSnapshot | None]:
        operation = to_preprocessing_operation_snapshot(row)
        if artifact_row is None:
            if operation.status == PreprocessingStatus.SUCCEEDED:
                raise ValueError("Successful preprocessing is missing its artifact")
            return operation, None
        artifact = to_prepared_data_artifact_snapshot(artifact_row)
        # Validates status, exact producer and URI Workflow membership together.
        PreprocessingCompletion(operation=operation, prepared_data_artifact=artifact)
        return operation, artifact

    def get_preprocessing_operation(
        self, operation_id: uuid.UUID
    ) -> PreprocessingOperationSnapshot | None:
        pair = self._repository.get_preprocessing_evidence(operation_id=operation_id)
        return None if pair is None else self._validated_preprocessing_operation(*pair)[0]

    def require_preprocessing_operation(
        self, operation_id: uuid.UUID
    ) -> PreprocessingOperationSnapshot:
        result = self.get_preprocessing_operation(operation_id)
        if result is None:
            raise PreprocessingOperationNotFoundError(operation_id)
        return result

    def find_preprocessing_operation_by_workflow(
        self, workflow_id: uuid.UUID
    ) -> PreprocessingOperationSnapshot | None:
        pair = self._repository.get_preprocessing_evidence(workflow_id=workflow_id)
        return None if pair is None else self._validated_preprocessing_operation(*pair)[0]

    def get_prepared_data_artifact(
        self, artifact_id: uuid.UUID
    ) -> PreparedDataArtifactSnapshot | None:
        pair = self._repository.get_preprocessing_evidence(artifact_id=artifact_id)
        return None if pair is None else self._validated_preprocessing_operation(*pair)[1]

    def require_prepared_data_artifact(
        self, artifact_id: uuid.UUID
    ) -> PreparedDataArtifactSnapshot:
        result = self.get_prepared_data_artifact(artifact_id)
        if result is None:
            raise PreparedDataArtifactNotFoundError(artifact_id)
        return result

    def find_prepared_data_artifact_by_operation(
        self, operation_id: uuid.UUID
    ) -> PreparedDataArtifactSnapshot | None:
        pair = self._repository.get_preprocessing_evidence(operation_id=operation_id)
        return None if pair is None else self._validated_preprocessing_operation(*pair)[1]

    def get_dataset(
        self,
        dataset_id: uuid.UUID,
    ) -> DatasetSnapshot | None:
        dataset = self._repository.get_dataset(dataset_id)

        if dataset is None:
            return None

        return _to_dataset_snapshot(dataset)

    def list_datasets(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[DatasetSnapshot, ...]:
        if type(limit) is not int or not (1 <= limit <= 1000):
            raise ValueError("limit must be an integer between 1 and 1000")
        if type(offset) is not int or not (0 <= offset <= 2_147_483_647):
            raise ValueError("offset must be an integer between 0 and 2147483647")
        rows = self._repository.list_datasets(limit=limit, offset=offset)
        return tuple(_to_dataset_snapshot(row) for row in rows)

    def find_dataset_by_name(self, name: str) -> DatasetSnapshot | None:
        normalized = name.strip()
        if not normalized:
            raise ValueError("dataset name must be non-blank")
        dataset = self._repository.find_dataset_by_name(normalized)
        return None if dataset is None else _to_dataset_snapshot(dataset)

    def get_dataset_version(
        self,
        dataset_version_id: uuid.UUID,
    ) -> DatasetVersionSnapshot | None:
        dataset_version = self._repository.get_dataset_version(dataset_version_id)

        if dataset_version is None:
            return None

        return _to_dataset_version_snapshot(dataset_version)

    def list_dataset_versions(
        self,
        dataset_id: uuid.UUID,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[DatasetVersionSnapshot, ...]:
        """List immutable versions belonging to a registered dataset."""
        if type(limit) is not int or not (1 <= limit <= 1000):
            raise ValueError("limit must be an integer between 1 and 1000")
        if type(offset) is not int or not (0 <= offset <= 2_147_483_647):
            raise ValueError("offset must be an integer between 0 and 2147483647")
        if self._repository.get_dataset(dataset_id) is None:
            raise DatasetNotFoundError(dataset_id)
        rows = self._repository.list_dataset_versions(dataset_id, limit=limit, offset=offset)
        return tuple(_to_dataset_version_snapshot(row) for row in rows)

    def find_dataset_version_by_content(
        self,
        dataset_id: uuid.UUID,
        manifest_ref: str,
        content_identity: str,
    ) -> DatasetVersionSnapshot | None:
        normalized_manifest = manifest_ref.strip()
        normalized_identity = content_identity.strip()
        if not normalized_manifest:
            raise ValueError("manifest_ref must be non-blank")
        if not normalized_identity:
            raise ValueError("content_identity must be non-blank")
        dataset_version = self._repository.find_dataset_version_by_content(
            dataset_id,
            normalized_manifest,
            normalized_identity,
        )
        return None if dataset_version is None else _to_dataset_version_snapshot(dataset_version)

    def require_dataset_version(
        self,
        dataset_version_id: uuid.UUID,
    ) -> DatasetVersionSnapshot:
        dataset_version = self.get_dataset_version(dataset_version_id)

        if dataset_version is None:
            raise DatasetVersionNotFoundError(dataset_version_id)

        return dataset_version
