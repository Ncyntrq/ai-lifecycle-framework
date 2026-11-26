"""P0 model training and registration coordination across short Tx1-Tx4 boundaries."""

from __future__ import annotations

import hashlib
import os
import stat
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.events import AuditEventType, RecordAuditEventCommand
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.dataset import (
    PreparedDataArtifactSnapshot,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
)
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    PluginCapability,
    TrainingCapability,
    TrainingInput,
    TrainingOutput,
)
from ai_lifecycle.infrastructure import (
    ArtifactCollisionError,
    ArtifactConfinementError,
    ArtifactIntegrityError,
    ArtifactNotFoundError,
    ArtifactReferenceError,
    ArtifactStorageIOError,
    ArtifactStoreError,
    LocalArtifactStore,
)
from ai_lifecycle.model_lifecycle import (
    CompleteTrainingRunCommand,
    CreateTrainingRunCommand,
    FailTrainingRunCommand,
    MarkTrainingRunningCommand,
    ModelLifecycleCommandService,
    ModelLifecycleError,
    ModelLifecycleQueryService,
    ModelRegistrationErrorInfo,
    ModelRegistrationFailureCode,
    ModelVersionSnapshot,
    ProducedModelArtifactEvidence,
    PublishedModelArtifactDescriptor,
    RegisterModelVersionCommand,
    TrainingCompletionEnvelope,
    TrainingConflictError,
    TrainingErrorInfo,
    TrainingFailureCode,
    TrainingInputProvenanceError,
    TrainingRunSnapshot,
    TrainingRunStatus,
)
from ai_lifecycle.model_lifecycle.contracts import validate_sha256_digest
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
from ai_lifecycle.workflow._snapshot_identity import (
    same_dataset_version_snapshot,
    same_plugin_release_identity,
)
from ai_lifecycle.workflow.errors import (
    TrainingAlreadyRecordedError,
    TrainingCapacityError,
    TrainingContextChangedError,
    TrainingInProgressError,
    TrainingNotAllowedError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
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
from ai_lifecycle.workflow.training_contracts import (
    TrainingExecutionOutcome,
    TrainingInvalidConfigurationOutcome,
    TrainingStageOutcome,
)

_CHUNK_SIZE = 64 * 1024
_O_BINARY = getattr(os, "O_BINARY", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


@dataclass(frozen=True, slots=True)
class AssignedTrainingTarget:
    """Core-assigned staging target handed to TrainingCapability."""

    workflow_id: uuid.UUID
    training_run_id: uuid.UUID
    candidate_id: uuid.UUID
    artifact_ref: str
    local_path: Path

    def to_run_context_target(self) -> dict[str, str]:
        return {
            "artifact_ref": self.artifact_ref,
            "local_path": str(self.local_path),
        }


class _TrainingInvocationGuard:
    """Process-wide bounded in-process guard against overlapping same-Workflow runs."""

    def __init__(self, capacity: int = 128) -> None:
        if capacity < 1:
            raise ValueError("max_concurrent_invocations must be >= 1")
        self._capacity = capacity
        self._active: set[uuid.UUID] = set()
        self._lock = Lock()

    @contextmanager
    def claim(self, workflow_id: uuid.UUID) -> Iterator[None]:
        with self._lock:
            if workflow_id in self._active:
                raise TrainingInProgressError(f"Training already executing: {workflow_id}")
            if len(self._active) >= self._capacity:
                raise TrainingCapacityError("Training execution capacity exhausted")
            self._active.add(workflow_id)
        try:
            yield
        finally:
            with self._lock:
                self._active.remove(workflow_id)


_INVOCATIONS = _TrainingInvocationGuard()


def _is_link_or_junction(path: Path) -> bool:
    try:
        return path.is_symlink() or path.is_junction()
    except OSError:
        return False


def _hash_regular_file(path: Path) -> str:
    if _is_link_or_junction(path):
        raise ArtifactConfinementError("Model candidate file cannot be a symlink or junction")
    try:
        pre_info = path.lstat()
    except FileNotFoundError as exc:
        raise ArtifactIntegrityError("Model candidate output file is missing") from exc
    except OSError as exc:
        raise ArtifactStorageIOError("Failed to inspect model candidate file") from exc
    if not stat.S_ISREG(pre_info.st_mode):
        raise ArtifactIntegrityError("Model candidate output is not a regular file")

    try:
        fd = os.open(path, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW)
    except FileNotFoundError as exc:
        raise ArtifactIntegrityError("Model candidate file disappeared before open") from exc
    except OSError as exc:
        raise ArtifactIntegrityError("Model candidate file could not be opened safely") from exc

    digest = hashlib.sha256()
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ArtifactIntegrityError("Model candidate output is not a regular file")
        while True:
            chunk = os.read(fd, _CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    except ArtifactStoreError:
        raise
    except OSError as exc:
        raise ArtifactStorageIOError("Failed reading model candidate file") from exc
    finally:
        os.close(fd)
    return f"sha256:{digest.hexdigest()}"


def _fail_workflow_training(
    session: Session,
    workflow: Workflow,
    code: TrainingFailureCode,
    actor: ActorContext,
    *,
    training_run_id: uuid.UUID | None = None,
    required_capability: PluginCapability | None = None,
) -> WorkflowSnapshot:
    require_transition(workflow.state, WorkflowState.FAILED)
    info = TrainingErrorInfo.for_code(code)
    reason = WorkflowFailureReason(
        code=code,
        stage="TRAINING",
        message=info.message,
        required_capability=required_capability,
    )
    reason_payload = reason.model_dump(mode="json")
    workflow.state = WorkflowState.FAILED
    workflow.completed_at = datetime.now(UTC)
    workflow.failure_reason = reason_payload
    session.flush()
    details: dict[str, object] = {
        "workflow_state": workflow.state.value,
        "failure_reason": reason_payload,
    }
    if training_run_id is not None:
        details["training_run_id"] = str(training_run_id)
    AuditCommandService(session).record_event(
        RecordAuditEventCommand(
            event_type=AuditEventType.TRAINING_FAILED,
            actor_id=actor.actor_id,
            target_type="workflow",
            target_id=workflow.id,
            details=details,
        )
    )
    return _to_snapshot(workflow)


def _fail_workflow_registration(
    session: Session,
    workflow: Workflow,
    code: ModelRegistrationFailureCode,
    actor: ActorContext,
    *,
    training_run_id: uuid.UUID,
) -> WorkflowSnapshot:
    require_transition(workflow.state, WorkflowState.FAILED)
    info = ModelRegistrationErrorInfo.for_code(code)
    reason = WorkflowFailureReason(
        code=code,
        stage="MODEL_REGISTRATION",
        message=info.message,
        required_capability=None,
    )
    reason_payload = reason.model_dump(mode="json")
    workflow.state = WorkflowState.FAILED
    workflow.completed_at = datetime.now(UTC)
    workflow.failure_reason = reason_payload
    session.flush()
    AuditCommandService(session).record_event(
        RecordAuditEventCommand(
            event_type=AuditEventType.MODEL_REGISTRATION_FAILED,
            actor_id=actor.actor_id,
            target_type="workflow",
            target_id=workflow.id,
            details={
                "workflow_state": workflow.state.value,
                "training_run_id": str(training_run_id),
                "failure_reason": reason_payload,
            },
        )
    )
    return _to_snapshot(workflow)


def _require_eligible_workflow_and_validation(
    session: Session,
    workflow_id: uuid.UUID,
    actor: ActorContext,
    *,
    require_no_training_run: bool = False,
) -> tuple[Workflow, ValidationResultSnapshot]:
    workflow = WorkflowRepository(session).get_for_update(workflow_id)
    if workflow is None:
        raise WorkflowNotFoundError(workflow_id)
    if workflow.initiated_by != actor.actor_id:
        raise WorkflowOwnershipError(workflow_id)
    if (
        require_no_training_run
        and ModelLifecycleQueryService(session).find_training_run_by_workflow(workflow_id)
        is not None
    ):
        raise TrainingAlreadyRecordedError(f"Training already recorded for Workflow: {workflow_id}")
    if workflow.state is not WorkflowState.IN_PROGRESS:
        raise TrainingNotAllowedError(f"Training requires IN_PROGRESS, got {workflow.state}")
    validation = ValidationResultRepository(session).find_by_workflow(workflow_id)
    if validation is None or not validation.valid:
        raise TrainingNotAllowedError("Training requires a committed valid ValidationResult")
    return workflow, _validation_to_snapshot(validation)


def _build_training_input(
    pinned_workflow: WorkflowSnapshot,
    pinned_source: DatasetVersionSnapshot,
    pinned_prepared_artifact: PreparedDataArtifactSnapshot | None,
    pinned_registration: PluginRegistrationSnapshot,
    created_run: TrainingRunSnapshot,
    config: LifecycleConfig,
    assigned_target: AssignedTrainingTarget,
    resolved_input_path: Path | None,
) -> TrainingInput:
    source_payload = pinned_source.model_dump(mode="json")
    workflow_payload = pinned_workflow.model_dump(mode="json")
    config_payload = config.model_dump(mode="json")

    if pinned_prepared_artifact is not None:
        dataset_ref = None
        prepared_data_ref = ArtifactDescriptor(
            artifact_ref=pinned_prepared_artifact.artifact_ref,
            artifact_hash=pinned_prepared_artifact.artifact_hash,
            metadata=json_object_value(pinned_prepared_artifact.metadata),
        )
    else:
        dataset_ref = ArtifactDescriptor(
            artifact_ref=pinned_source.manifest_ref,
            metadata=source_payload["metadata"],
        )
        prepared_data_ref = None

    run_context: dict[str, object] = {
        "workflow_id": str(pinned_workflow.id),
        "training_run_id": str(created_run.id),
        "source_dataset_version_id": str(pinned_source.id),
        "dataset_id": str(pinned_source.dataset_id),
        "dataset_version": pinned_source.version,
        "content_identity": pinned_source.content_identity,
        "prepared_data_artifact_id": str(pinned_prepared_artifact.id)
        if pinned_prepared_artifact is not None
        else None,
        "plugin_registration_id": str(pinned_registration.id),
        "plugin_id": pinned_registration.plugin_id,
        "plugin_version": pinned_registration.version,
        "workflow_metadata": workflow_payload["metadata"],
        "output_target": assigned_target.to_run_context_target(),
        "input_local_path": str(resolved_input_path) if resolved_input_path is not None else None,
    }
    return TrainingInput(
        dataset_ref=dataset_ref,
        prepared_data_ref=prepared_data_ref,
        training_config=config_payload["training_config"],
        run_context=run_context,
        domain_parameters={},
    )


class ModelTrainingCoordinator:
    """Coordinate P0 model training and registration across independent short Tx1-Tx4 sessions."""

    def __init__(
        self,
        session_factory: Callable[[], Session],
        artifact_store: LocalArtifactStore,
        *,
        capability_verifier: Callable[
            [PluginCapabilityVerificationInput], ResolvedCapability
        ] = verify_capability_snapshot,
        max_concurrent_invocations: int = 128,
    ) -> None:
        self._sessions = session_factory
        self._artifact_store = artifact_store
        self._verifier = capability_verifier
        self._invocations = (
            _INVOCATIONS
            if max_concurrent_invocations == 128
            else _TrainingInvocationGuard(capacity=max_concurrent_invocations)
        )

    def allocate_training_staging(
        self,
        workflow_id: uuid.UUID,
        training_run_id: uuid.UUID,
        *,
        candidate_id: uuid.UUID | None = None,
    ) -> AssignedTrainingTarget:
        """Allocate confined staging/<workflow_id>/<training_run_id>/<cid>/model.bin."""
        if type(workflow_id) is not uuid.UUID or type(training_run_id) is not uuid.UUID:
            raise ArtifactReferenceError("Workflow and TrainingRun IDs must be UUID instances")
        cid = uuid.uuid4() if candidate_id is None else candidate_id
        if type(cid) is not uuid.UUID:
            raise ArtifactReferenceError("Candidate ID must be a UUID instance")

        configured_root = self._artifact_store.root
        base = configured_root if configured_root.is_absolute() else Path.cwd() / configured_root
        if ".." in base.parts:
            raise ArtifactConfinementError("Artifact root must not traverse parent directories")

        current = Path(base.anchor) if base.anchor else Path("/")
        segments = base.parts[1:] if base.anchor else base.parts
        for segment in segments:
            current = current / segment
            if _is_link_or_junction(current):
                raise ArtifactConfinementError(
                    "Artifact root path must not contain symlinks or junctions"
                )
        try:
            base.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to prepare artifact root directory") from exc
        if _is_link_or_junction(base) or not base.is_dir():
            raise ArtifactConfinementError("Artifact root must be an ordinary directory")
        resolved_root = base.resolve()

        parent_parts = ("staging", str(workflow_id), str(training_run_id), str(cid))
        cursor = resolved_root
        for idx, part in enumerate(parent_parts):
            cursor = cursor / part
            if _is_link_or_junction(cursor):
                raise ArtifactConfinementError(
                    "Staging path must not traverse symlinks or junctions"
                )
            is_last = idx == len(parent_parts) - 1
            if is_last:
                try:
                    os.mkdir(cursor, 0o700)
                except FileExistsError as exc:
                    raise ArtifactCollisionError(
                        "Exclusive training staging directory already exists"
                    ) from exc
                except OSError as exc:
                    raise ArtifactStorageIOError(
                        "Failed to create exclusive training staging directory"
                    ) from exc
            else:
                try:
                    cursor.mkdir(exist_ok=True)
                except FileExistsError as exc:
                    raise ArtifactConfinementError(
                        "Staging directory segment collides with non-directory"
                    ) from exc
                except OSError as exc:
                    raise ArtifactStorageIOError("Failed to create staging directory") from exc
            if _is_link_or_junction(cursor) or not cursor.is_dir():
                raise ArtifactConfinementError("Staging parent must remain an ordinary directory")

        leaf = cursor / "model.bin"
        if _is_link_or_junction(leaf):
            raise ArtifactConfinementError("Staging target cannot be a symlink or junction")
        if not leaf.resolve(strict=False).is_relative_to(resolved_root):
            raise ArtifactConfinementError("Staging target escapes artifact root")

        return AssignedTrainingTarget(
            workflow_id=workflow_id,
            training_run_id=training_run_id,
            candidate_id=cid,
            artifact_ref=f"local://staging/{workflow_id}/{training_run_id}/{cid}/model.bin",
            local_path=leaf,
        )

    def execute_training(self, workflow_id: uuid.UUID, actor: ActorContext) -> TrainingStageOutcome:
        require_role(actor, Role.ML_ENGINEER)

        with self._invocations.claim(workflow_id):
            return self._execute_claimed(workflow_id, actor)

    def _execute_claimed(self, workflow_id: uuid.UUID, actor: ActorContext) -> TrainingStageOutcome:
        # Tx1: lock Workflow, verify prerequisites & effective input, create TrainingRun(CREATED).
        with self._sessions() as session, session.begin():
            workflow, pinned_validation = _require_eligible_workflow_and_validation(
                session, workflow_id, actor, require_no_training_run=True
            )
            try:
                config = LifecycleConfig.model_validate(workflow.lifecycle_config)
            except (ValidationError, ValueError, TypeError):
                failed_workflow = _fail_workflow_training(
                    session, workflow, TrainingFailureCode.CONTEXT_INVALID, actor
                )
                return TrainingInvalidConfigurationOutcome(workflow=failed_workflow)

            dataset_queries = DatasetQueryService(session)
            prep_op = dataset_queries.find_preprocessing_operation_by_workflow(workflow.id)
            prepared_artifact: PreparedDataArtifactSnapshot | None = None
            if config.preprocessing_enabled:
                if prep_op is None or prep_op.status is not PreprocessingStatus.SUCCEEDED:
                    raise TrainingNotAllowedError(
                        "Training requires a SUCCEEDED PreprocessingOperation when "
                        "preprocessing_enabled is True"
                    )
                if prep_op.source_dataset_version_id != workflow.source_dataset_version_id:
                    return TrainingExecutionOutcome(
                        workflow=_fail_workflow_training(
                            session, workflow, TrainingFailureCode.CONTEXT_INVALID, actor
                        ),
                        training_run=None,
                        model_version=None,
                    )
                prepared_artifact = dataset_queries.find_prepared_data_artifact_by_operation(
                    prep_op.id
                )
                if prepared_artifact is None:
                    return TrainingExecutionOutcome(
                        workflow=_fail_workflow_training(
                            session, workflow, TrainingFailureCode.INPUT_UNAVAILABLE, actor
                        ),
                        training_run=None,
                        model_version=None,
                    )
            elif prep_op is not None:
                return TrainingExecutionOutcome(
                    workflow=_fail_workflow_training(
                        session, workflow, TrainingFailureCode.CONTEXT_INVALID, actor
                    ),
                    training_run=None,
                    model_version=None,
                )

            try:
                source = dataset_queries.require_dataset_version(workflow.source_dataset_version_id)
            except DatasetVersionNotFoundError:
                return TrainingExecutionOutcome(
                    workflow=_fail_workflow_training(
                        session, workflow, TrainingFailureCode.INPUT_UNAVAILABLE, actor
                    ),
                    training_run=None,
                    model_version=None,
                )

            try:
                registration = PluginRegistryQueryService(session).require_registration(
                    workflow.plugin_registration_id
                )
            except PluginRegistrationNotFoundError:
                return TrainingExecutionOutcome(
                    workflow=_fail_workflow_training(
                        session,
                        workflow,
                        TrainingFailureCode.PLUGIN_UNAVAILABLE,
                        actor,
                        required_capability=PluginCapability.TRAINING,
                    ),
                    training_run=None,
                    model_version=None,
                )

            if (
                source.id != workflow.source_dataset_version_id
                or registration.id != workflow.plugin_registration_id
            ):
                return TrainingExecutionOutcome(
                    workflow=_fail_workflow_training(
                        session, workflow, TrainingFailureCode.CONTEXT_INVALID, actor
                    ),
                    training_run=None,
                    model_version=None,
                )

            try:
                created_run = ModelLifecycleCommandService(session).create_training_run(
                    CreateTrainingRunCommand(
                        workflow_id=workflow.id,
                        source_dataset_version_id=source.id,
                        prepared_data_artifact_id=prepared_artifact.id
                        if prepared_artifact is not None
                        else None,
                        plugin_registration_id=registration.id,
                        training_config=json_object_value(config.training_config),
                    )
                )
            except TrainingInputProvenanceError:
                return TrainingExecutionOutcome(
                    workflow=_fail_workflow_training(
                        session, workflow, TrainingFailureCode.CONTEXT_INVALID, actor
                    ),
                    training_run=None,
                    model_version=None,
                )

            effective_ref = (
                prepared_artifact.artifact_ref
                if prepared_artifact is not None
                else source.manifest_ref
            )
            if not effective_ref.strip():
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    TrainingFailureCode.INPUT_UNAVAILABLE,
                    actor,
                )

            if (
                registration.status.value != "ACTIVE"
                or registration.validation_status.value != "VALID"
                or PluginCapability.TRAINING not in registration.capabilities
            ):
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    TrainingFailureCode.PLUGIN_UNAVAILABLE,
                    actor,
                    required_capability=PluginCapability.TRAINING,
                )

            try:
                verification_input = PluginCapabilityVerificationInput.from_registration(
                    registration,
                    ResolvePluginCapabilityCommand(
                        plugin_id=registration.plugin_id,
                        version=registration.version,
                        required_capability=PluginCapability.TRAINING,
                    ),
                )
            except ValueError:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    TrainingFailureCode.CONTEXT_INVALID,
                    actor,
                    required_capability=PluginCapability.TRAINING,
                )

            pinned_workflow = _to_snapshot(workflow)
            pinned_source = source
            pinned_prep_op = prep_op
            pinned_prepared_artifact = prepared_artifact
            pinned_registration = registration

        # Detached preparation (zero DB session, transaction, or row lock).
        try:
            assigned_target = self.allocate_training_staging(workflow_id, created_run.id)
        except ArtifactStoreError:
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_run,
                actor,
                TrainingFailureCode.PREPARATION_FAILED,
            )

        resolved_input_path, input_failure = self._resolve_effective_input_path(
            pinned_source, pinned_prepared_artifact
        )
        if input_failure is not None:
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_run,
                actor,
                input_failure,
            )

        try:
            resolved = self._verifier(verification_input)
        except PluginManagementError:
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_run,
                actor,
                TrainingFailureCode.PLUGIN_UNAVAILABLE,
                required_capability=PluginCapability.TRAINING,
            )

        if (
            resolved.plugin_registration_id != pinned_registration.id
            or resolved.plugin_id != pinned_registration.plugin_id
            or resolved.version != pinned_registration.version
            or resolved.capability_type is not PluginCapability.TRAINING
            or not isinstance(resolved.handle, TrainingCapability)
        ):
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_run,
                actor,
                TrainingFailureCode.CONTEXT_INVALID,
                required_capability=PluginCapability.TRAINING,
            )

        training_input = _build_training_input(
            pinned_workflow,
            pinned_source,
            pinned_prepared_artifact,
            pinned_registration,
            created_run,
            config,
            assigned_target,
            resolved_input_path,
        )

        # Tx2: fresh locked admission transaction (Workflow before TrainingRun).
        admitted_run = self._admit_running(
            pinned_workflow,
            pinned_validation,
            pinned_source,
            pinned_prep_op,
            pinned_prepared_artifact,
            created_run,
            verification_input,
            actor,
        )
        if isinstance(admitted_run, TrainingExecutionOutcome):
            return admitted_run

        # Detached plugin execution (zero DB session, transaction, or row lock).
        envelope, train_failure_code, train_failure_cap = self._invoke_train_plugin(
            resolved.handle, training_input
        )

        # Tx3: mark TrainingRun -> SUCCEEDED or FAILED (+ Workflow -> FAILED on train failure).
        tx3_result = self._complete_or_fail_running(
            pinned_workflow,
            pinned_validation,
            admitted_run,
            actor,
            envelope,
            train_failure_code,
            train_failure_cap,
        )
        if isinstance(tx3_result, TrainingExecutionOutcome):
            return tx3_result
        succeeded_run = tx3_result

        # Detached model sealing & publication via LocalArtifactStore.put (zero DB session/lock).
        assert envelope is not None
        published_model, pub_failure_code = self._seal_and_publish_model(
            assigned_target, envelope.produced_model_artifact
        )

        # Tx4: register ModelVersion or fail Workflow with stage="MODEL_REGISTRATION"
        # while preserving TrainingRun=SUCCEEDED and zero ModelVersion.
        return self._register_or_fail_model_version(
            pinned_workflow,
            pinned_validation,
            succeeded_run,
            actor,
            published_model,
            pub_failure_code,
        )

    def _resolve_effective_input_path(
        self,
        pinned_source: DatasetVersionSnapshot,
        pinned_prepared_artifact: PreparedDataArtifactSnapshot | None,
    ) -> tuple[Path | None, TrainingFailureCode | None]:
        try:
            if pinned_prepared_artifact is not None:
                local_path = self._artifact_store.get(pinned_prepared_artifact.artifact_ref)
                if not self._artifact_store.verify(
                    pinned_prepared_artifact.artifact_ref,
                    pinned_prepared_artifact.artifact_hash,
                ):
                    return None, TrainingFailureCode.INPUT_UNAVAILABLE
                return local_path, None
            if pinned_source.manifest_ref.startswith("local://"):
                return self._artifact_store.get(pinned_source.manifest_ref), None
            return None, None
        except (
            ArtifactNotFoundError,
            ArtifactIntegrityError,
            ArtifactReferenceError,
            ArtifactConfinementError,
        ):
            return None, TrainingFailureCode.INPUT_UNAVAILABLE
        except ArtifactStoreError:
            return None, TrainingFailureCode.PREPARATION_FAILED

    @staticmethod
    def _fail_both_in_tx(
        session: Session,
        workflow: Workflow,
        training_run_id: uuid.UUID,
        code: TrainingFailureCode,
        actor: ActorContext,
        *,
        required_capability: PluginCapability | None = None,
    ) -> TrainingExecutionOutcome:
        failed_run = ModelLifecycleCommandService(session).fail_training_run(
            FailTrainingRunCommand(
                training_run_id=training_run_id,
                error_info=TrainingErrorInfo.for_code(code),
            )
        )
        failed_workflow = _fail_workflow_training(
            session,
            workflow,
            code,
            actor,
            training_run_id=failed_run.id,
            required_capability=required_capability,
        )
        return TrainingExecutionOutcome(
            workflow=failed_workflow,
            training_run=failed_run,
            model_version=None,
        )

    def _record_preparation_failure(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        created_run: TrainingRunSnapshot,
        actor: ActorContext,
        code: TrainingFailureCode,
        *,
        required_capability: PluginCapability | None = None,
    ) -> TrainingExecutionOutcome:
        with self._sessions() as session, session.begin():
            workflow, validation = _require_eligible_workflow_and_validation(
                session, pinned_workflow.id, actor
            )
            if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                raise TrainingContextChangedError(
                    "Workflow context changed before recording training preparation failure"
                )
            current_run = ModelLifecycleQueryService(session).find_training_run_by_workflow(
                pinned_workflow.id
            )
            if (
                current_run is None
                or current_run.id != created_run.id
                or current_run.status is not TrainingRunStatus.CREATED
            ):
                raise TrainingConflictError(
                    "TrainingRun state changed before recording preparation failure"
                )
            return self._fail_both_in_tx(
                session,
                workflow,
                created_run.id,
                code,
                actor,
                required_capability=required_capability,
            )

    def _admit_running(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        pinned_source: DatasetVersionSnapshot,
        pinned_prep_op: PreprocessingOperationSnapshot | None,
        pinned_prepared_artifact: PreparedDataArtifactSnapshot | None,
        created_run: TrainingRunSnapshot,
        verification_input: PluginCapabilityVerificationInput,
        actor: ActorContext,
    ) -> TrainingRunSnapshot | TrainingExecutionOutcome:
        with self._sessions() as session, session.begin():
            workflow, validation = _require_eligible_workflow_and_validation(
                session, pinned_workflow.id, actor
            )
            if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                raise TrainingContextChangedError(
                    "Workflow or validation context changed during training preparation"
                )
            current_run = ModelLifecycleQueryService(session).find_training_run_by_workflow(
                pinned_workflow.id
            )
            if (
                current_run is None
                or current_run.id != created_run.id
                or current_run.status is not TrainingRunStatus.CREATED
                or current_run != created_run
            ):
                raise TrainingConflictError("TrainingRun is no longer eligible for admission")

            dataset_queries = DatasetQueryService(session)
            source = dataset_queries.get_dataset_version(pinned_workflow.source_dataset_version_id)
            if source is None:
                return self._fail_both_in_tx(
                    session, workflow, created_run.id, TrainingFailureCode.INPUT_UNAVAILABLE, actor
                )
            if not same_dataset_version_snapshot(source, pinned_source):
                raise TrainingContextChangedError(
                    "Pinned source DatasetVersion changed during training preparation"
                )
            if pinned_prepared_artifact is not None:
                current_op = dataset_queries.find_preprocessing_operation_by_workflow(
                    pinned_workflow.id
                )
                current_art = dataset_queries.get_prepared_data_artifact(
                    pinned_prepared_artifact.id
                )
                if current_op is None or current_art is None:
                    return self._fail_both_in_tx(
                        session,
                        workflow,
                        created_run.id,
                        TrainingFailureCode.INPUT_UNAVAILABLE,
                        actor,
                    )
                if current_op != pinned_prep_op or current_art != pinned_prepared_artifact:
                    raise TrainingContextChangedError(
                        "Pinned preprocessing evidence changed during training preparation"
                    )
            elif not source.manifest_ref.strip():
                return self._fail_both_in_tx(
                    session, workflow, created_run.id, TrainingFailureCode.INPUT_UNAVAILABLE, actor
                )

            registration = PluginRegistryQueryService(session).get_registration(
                pinned_workflow.plugin_registration_id
            )
            if registration is None:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    TrainingFailureCode.PLUGIN_UNAVAILABLE,
                    actor,
                    required_capability=PluginCapability.TRAINING,
                )
            if not same_plugin_release_identity(registration, verification_input):
                raise TrainingContextChangedError(
                    "Pinned plugin registration release changed during training preparation"
                )
            if (
                registration.status.value != "ACTIVE"
                or registration.validation_status.value != "VALID"
                or PluginCapability.TRAINING not in registration.capabilities
            ):
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_run.id,
                    TrainingFailureCode.PLUGIN_UNAVAILABLE,
                    actor,
                    required_capability=PluginCapability.TRAINING,
                )

            admitted_run = ModelLifecycleCommandService(session).mark_training_running(
                MarkTrainingRunningCommand(training_run_id=created_run.id)
            )
            AuditCommandService(session).record_event(
                RecordAuditEventCommand(
                    event_type=AuditEventType.TRAINING_STARTED,
                    actor_id=actor.actor_id,
                    target_type="workflow",
                    target_id=workflow.id,
                    details={
                        "workflow_state": workflow.state.value,
                        "training_run_id": str(admitted_run.id),
                    },
                )
            )
            return admitted_run

    @staticmethod
    def _invoke_train_plugin(
        handle: TrainingCapability,
        training_input: TrainingInput,
    ) -> tuple[
        TrainingCompletionEnvelope | None,
        TrainingFailureCode | None,
        PluginCapability | None,
    ]:
        try:
            output = handle.train(training_input)
        except SQLAlchemyError:
            raise
        except Exception:
            return None, TrainingFailureCode.EXECUTION_FAILED, PluginCapability.TRAINING

        if not isinstance(output, TrainingOutput):
            return None, TrainingFailureCode.OUTPUT_INVALID, None

        try:
            checked = TrainingOutput.model_validate(output.model_dump(warnings=False), strict=True)
            envelope = TrainingCompletionEnvelope(
                schema_version=1,
                training_summary=checked.training_summary,
                training_metrics=checked.training_metrics,
                output_metadata=json_object_value(checked.output_metadata),
                produced_model_artifact=ProducedModelArtifactEvidence.model_validate(
                    checked.produced_model_artifact.model_dump(warnings=False)
                ),
            )
        except (ValidationError, ValueError, TypeError):
            return None, TrainingFailureCode.OUTPUT_INVALID, None

        return envelope, None, None

    def _complete_or_fail_running(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        admitted_run: TrainingRunSnapshot,
        actor: ActorContext,
        envelope: TrainingCompletionEnvelope | None,
        failure_code: TrainingFailureCode | None,
        failure_capability: PluginCapability | None,
    ) -> TrainingRunSnapshot | TrainingExecutionOutcome:
        with self._sessions() as session, session.begin():
            workflow, validation = _require_eligible_workflow_and_validation(
                session, pinned_workflow.id, actor
            )
            if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                raise TrainingContextChangedError(
                    "Workflow context changed during training execution"
                )
            current_run = ModelLifecycleQueryService(session).find_training_run_by_workflow(
                pinned_workflow.id
            )
            if (
                current_run is None
                or current_run.id != admitted_run.id
                or current_run.status is not TrainingRunStatus.RUNNING
                or current_run != admitted_run
            ):
                raise TrainingConflictError("TrainingRun state changed during execution")

            if failure_code is not None:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    admitted_run.id,
                    failure_code,
                    actor,
                    required_capability=failure_capability,
                )

            assert envelope is not None
            completed_run = ModelLifecycleCommandService(session).complete_training_run(
                CompleteTrainingRunCommand.from_envelope(admitted_run.id, envelope)
            )
            AuditCommandService(session).record_event(
                RecordAuditEventCommand(
                    event_type=AuditEventType.TRAINING_COMPLETED,
                    actor_id=actor.actor_id,
                    target_type="workflow",
                    target_id=workflow.id,
                    details={"training_run_id": str(completed_run.id)},
                )
            )
            return completed_run

    def _seal_and_publish_model(
        self,
        assigned_target: AssignedTrainingTarget,
        produced: ProducedModelArtifactEvidence,
    ) -> tuple[PublishedModelArtifactDescriptor | None, ModelRegistrationFailureCode | None]:
        publication_id = uuid.uuid4()
        logical_key = (
            f"models/{assigned_target.workflow_id}/"
            f"{assigned_target.training_run_id}/{publication_id}/model.bin"
        )

        if produced.artifact_ref == assigned_target.artifact_ref:
            try:
                if produced.artifact_hash is not None:
                    validate_sha256_digest(produced.artifact_hash)
                actual_hash = _hash_regular_file(assigned_target.local_path)
                if produced.artifact_hash is not None and actual_hash != produced.artifact_hash:
                    return None, ModelRegistrationFailureCode.ARTIFACT_INVALID
                sealed = self._artifact_store.put(
                    assigned_target.local_path,
                    logical_key,
                    metadata=json_object_value(produced.metadata),
                )
                assert sealed.artifact_hash is not None
                if (
                    produced.artifact_hash is not None
                    and sealed.artifact_hash != produced.artifact_hash
                ):
                    return None, ModelRegistrationFailureCode.ARTIFACT_INVALID
                return (
                    PublishedModelArtifactDescriptor(
                        artifact_ref=sealed.artifact_ref,
                        artifact_hash=sealed.artifact_hash,
                        metadata=sealed.metadata,
                    ),
                    None,
                )
            except SQLAlchemyError:
                raise
            except (
                ArtifactNotFoundError,
                ArtifactReferenceError,
                ArtifactConfinementError,
                ArtifactIntegrityError,
                ValidationError,
                ValueError,
            ):
                return None, ModelRegistrationFailureCode.ARTIFACT_INVALID
            except (ArtifactCollisionError, ArtifactStorageIOError, ArtifactStoreError, OSError):
                return None, ModelRegistrationFailureCode.PUBLICATION_FAILED

        return None, ModelRegistrationFailureCode.ARTIFACT_INVALID

    def _register_or_fail_model_version(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        succeeded_run: TrainingRunSnapshot,
        actor: ActorContext,
        published_model: PublishedModelArtifactDescriptor | None,
        pub_failure_code: ModelRegistrationFailureCode | None,
    ) -> TrainingExecutionOutcome:
        if pub_failure_code is not None:
            return self._record_registration_failure(
                pinned_workflow,
                pinned_validation,
                succeeded_run,
                actor,
                pub_failure_code,
            )

        assert published_model is not None
        try:
            with self._sessions() as session, session.begin():
                workflow, validation = _require_eligible_workflow_and_validation(
                    session, pinned_workflow.id, actor
                )
                if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                    raise TrainingContextChangedError(
                        "Workflow context changed before ModelVersion registration"
                    )
                queries = ModelLifecycleQueryService(session)
                current_run = queries.find_training_run_by_workflow(pinned_workflow.id)
                if (
                    current_run is None
                    or current_run.id != succeeded_run.id
                    or current_run.status is not TrainingRunStatus.SUCCEEDED
                    or current_run != succeeded_run
                    or queries.find_model_version_by_training_run(succeeded_run.id) is not None
                ):
                    raise TrainingConflictError(
                        "TrainingRun state changed before ModelVersion registration"
                    )

                model_version: ModelVersionSnapshot = ModelLifecycleCommandService(
                    session
                ).register_model_version(
                    RegisterModelVersionCommand.from_published(succeeded_run.id, published_model)
                )
                AuditCommandService(session).record_event(
                    RecordAuditEventCommand(
                        event_type=AuditEventType.MODEL_VERSION_REGISTERED,
                        actor_id=actor.actor_id,
                        target_type="model_version",
                        target_id=model_version.id,
                        details={
                            "workflow_id": str(workflow.id),
                            "model_version_id": str(model_version.id),
                            "training_run_id": str(succeeded_run.id),
                        },
                    )
                )
                return TrainingExecutionOutcome(
                    workflow=_to_snapshot(workflow),
                    training_run=succeeded_run,
                    model_version=model_version,
                )
        except (TrainingContextChangedError, TrainingConflictError):
            raise
        except ModelLifecycleError:
            return self._record_registration_failure(
                pinned_workflow,
                pinned_validation,
                succeeded_run,
                actor,
                ModelRegistrationFailureCode.REGISTRATION_FAILED,
            )

    def _record_registration_failure(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        succeeded_run: TrainingRunSnapshot,
        actor: ActorContext,
        code: ModelRegistrationFailureCode,
    ) -> TrainingExecutionOutcome:
        with self._sessions() as session, session.begin():
            workflow, validation = _require_eligible_workflow_and_validation(
                session, pinned_workflow.id, actor
            )
            if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                raise TrainingContextChangedError(
                    "Workflow context changed before recording registration failure"
                )
            queries = ModelLifecycleQueryService(session)
            current_run = queries.find_training_run_by_workflow(pinned_workflow.id)
            if (
                current_run is None
                or current_run.id != succeeded_run.id
                or current_run.status is not TrainingRunStatus.SUCCEEDED
                or current_run != succeeded_run
                or queries.find_model_version_by_training_run(succeeded_run.id) is not None
            ):
                raise TrainingConflictError(
                    "TrainingRun state changed before recording registration failure"
                )
            failed_workflow = _fail_workflow_registration(
                session, workflow, code, actor, training_run_id=succeeded_run.id
            )
            return TrainingExecutionOutcome(
                workflow=failed_workflow,
                training_run=succeeded_run,
                model_version=None,
            )
