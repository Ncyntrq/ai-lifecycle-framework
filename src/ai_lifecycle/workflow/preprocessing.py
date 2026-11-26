"""P0 optional source preprocessing coordination with short Tx1-Tx3 boundaries."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.events import AuditEventType, RecordAuditEventCommand
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.dataset import (
    CompletePreprocessingCommand,
    CreatePreprocessingOperationCommand,
    FailPreprocessingCommand,
    MarkPreprocessingRunningCommand,
    PreprocessingCompletionEnvelope,
    PreprocessingErrorInfo,
    PreprocessingFailureCode,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
    PublishedPreparedDataDescriptor,
)
from ai_lifecycle.dataset.errors import (
    DatasetVersionNotFoundError,
    PreprocessingConflictError,
)
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService
from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    PluginCapability,
    PreprocessingCapability,
    PreprocessingInput,
    PreprocessingOutput,
)
from ai_lifecycle.infrastructure import (
    ArtifactCollisionError,
    ArtifactConfinementError,
    ArtifactIntegrityError,
    ArtifactReferenceError,
    ArtifactStorageIOError,
    ArtifactStoreError,
    AssignedPreprocessingTarget,
    LocalArtifactStore,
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
from ai_lifecycle.workflow._snapshot_identity import (
    same_dataset_version_snapshot,
    same_plugin_release_identity,
)
from ai_lifecycle.workflow.errors import (
    PreprocessingAlreadyRecordedError,
    PreprocessingContextChangedError,
    PreprocessingNotAllowedError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.models import Workflow
from ai_lifecycle.workflow.preprocessing_contracts import (
    PreprocessingExecutionOutcome,
)
from ai_lifecycle.workflow.repository import ValidationResultRepository, WorkflowRepository
from ai_lifecycle.workflow.schemas import (
    LifecycleConfig,
    ValidationResultSnapshot,
    WorkflowFailureReason,
    WorkflowSnapshot,
)
from ai_lifecycle.workflow.service import _to_snapshot, _validation_to_snapshot
from ai_lifecycle.workflow.state import WorkflowState, require_transition


class PreprocessingInvalidConfigurationOutcome(BaseModel):
    """R1 Option 2 committed technical-failure variant for malformed historical config."""

    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )

    workflow: WorkflowSnapshot

    @model_validator(mode="after")
    def require_malformed_committed_failure(self) -> PreprocessingInvalidConfigurationOutcome:
        reason = self.workflow.failure_reason
        if (
            self.workflow.state is not WorkflowState.FAILED
            or self.workflow.completed_at is None
            or reason is None
            or reason.stage != "PREPROCESSING"
            or reason.code is not PreprocessingFailureCode.CONTEXT_INVALID
        ):
            raise ValueError(
                "Malformed configuration outcome requires committed FAILED PREPROCESSING reason"
            )
        PreprocessingErrorInfo(
            code=PreprocessingFailureCode.CONTEXT_INVALID, message=reason.message
        )
        try:
            LifecycleConfig.model_validate(self.workflow.lifecycle_config)
        except (ValidationError, ValueError, TypeError):
            return self
        raise ValueError("Valid lifecycle configuration must use PreprocessingExecutionOutcome")


PreprocessingStageOutcome = PreprocessingExecutionOutcome | PreprocessingInvalidConfigurationOutcome


def _fail_workflow(
    session: Session,
    workflow: Workflow,
    code: PreprocessingFailureCode,
    actor: ActorContext,
    *,
    operation_id: uuid.UUID | None = None,
    required_capability: PluginCapability | None = None,
) -> WorkflowSnapshot:
    require_transition(workflow.state, WorkflowState.FAILED)
    info = PreprocessingErrorInfo.for_code(code)
    reason = WorkflowFailureReason(
        code=code,
        stage="PREPROCESSING",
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
    if operation_id is not None:
        details["preprocessing_operation_id"] = str(operation_id)
    AuditCommandService(session).record_event(
        RecordAuditEventCommand(
            event_type=AuditEventType.PREPROCESSING_FAILED,
            actor_id=actor.actor_id,
            target_type="workflow",
            target_id=workflow.id,
            details=details,
        )
    )
    return _to_snapshot(workflow)


def _require_eligible_workflow_and_validation(
    session: Session,
    workflow_id: uuid.UUID,
    actor: ActorContext,
    *,
    require_no_operation: bool = False,
) -> tuple[Workflow, ValidationResultSnapshot]:
    workflow = WorkflowRepository(session).get_for_update(workflow_id)
    if workflow is None:
        raise WorkflowNotFoundError(workflow_id)
    if workflow.initiated_by != actor.actor_id:
        raise WorkflowOwnershipError(workflow_id)
    if (
        require_no_operation
        and DatasetQueryService(session).find_preprocessing_operation_by_workflow(workflow_id)
        is not None
    ):
        raise PreprocessingAlreadyRecordedError(
            f"Preprocessing already recorded for Workflow: {workflow_id}"
        )
    if workflow.state is not WorkflowState.IN_PROGRESS:
        raise PreprocessingNotAllowedError(
            f"Preprocessing requires IN_PROGRESS, got {workflow.state}"
        )
    validation = ValidationResultRepository(session).find_by_workflow(workflow_id)
    if validation is None or not validation.valid:
        raise PreprocessingNotAllowedError(
            "Preprocessing requires a committed valid ValidationResult"
        )
    return workflow, _validation_to_snapshot(validation)


def _build_preprocessing_input(
    pinned_workflow: WorkflowSnapshot,
    pinned_source: DatasetVersionSnapshot,
    pinned_registration: PluginRegistrationSnapshot,
    created_operation: PreprocessingOperationSnapshot,
    config: LifecycleConfig,
    assigned_target: AssignedPreprocessingTarget,
) -> PreprocessingInput:
    source_payload = pinned_source.model_dump(mode="json")
    workflow_payload = pinned_workflow.model_dump(mode="json")
    config_payload = config.model_dump(mode="json")
    return PreprocessingInput(
        source_data_ref=ArtifactDescriptor(
            artifact_ref=pinned_source.manifest_ref,
            metadata=source_payload["metadata"],
        ),
        preprocessing_config=config_payload["preprocessing_config"],
        execution_context={
            "workflow_id": str(pinned_workflow.id),
            "preprocessing_operation_id": str(created_operation.id),
            "source_dataset_version_id": str(pinned_source.id),
            "dataset_id": str(pinned_source.dataset_id),
            "dataset_version": pinned_source.version,
            "content_identity": pinned_source.content_identity,
            "plugin_registration_id": str(pinned_registration.id),
            "plugin_id": pinned_registration.plugin_id,
            "plugin_version": pinned_registration.version,
            "workflow_metadata": workflow_payload["metadata"],
            "output_target": assigned_target.to_execution_context_target(),
        },
    )


class SourcePreprocessingCoordinator:
    """Coordinate optional source preparation across independent short Tx1-Tx3 sessions."""

    def __init__(
        self,
        session_factory: Callable[[], Session],
        artifact_store: LocalArtifactStore,
        *,
        capability_verifier: Callable[
            [PluginCapabilityVerificationInput], ResolvedCapability
        ] = verify_capability_snapshot,
    ) -> None:
        self._sessions = session_factory
        self._artifact_store = artifact_store
        self._verifier = capability_verifier

    def execute_preprocessing_if_required(
        self, workflow_id: uuid.UUID, actor: ActorContext
    ) -> PreprocessingStageOutcome:
        require_role(actor, Role.ML_ENGINEER)

        # Tx1: validate prerequisites, honor disabled branch, or create CREATED operation.
        with self._sessions() as session, session.begin():
            workflow, pinned_validation = _require_eligible_workflow_and_validation(
                session, workflow_id, actor, require_no_operation=True
            )
            try:
                config = LifecycleConfig.model_validate(workflow.lifecycle_config)
            except (ValidationError, ValueError, TypeError):
                failed_workflow = _fail_workflow(
                    session, workflow, PreprocessingFailureCode.CONTEXT_INVALID, actor
                )
                return PreprocessingInvalidConfigurationOutcome(workflow=failed_workflow)

            if not config.preprocessing_enabled:
                return PreprocessingExecutionOutcome(
                    workflow=_to_snapshot(workflow),
                    preprocessing_required=False,
                    operation=None,
                    artifact=None,
                )

            try:
                source = DatasetQueryService(session).require_dataset_version(
                    workflow.source_dataset_version_id
                )
            except DatasetVersionNotFoundError:
                return PreprocessingExecutionOutcome(
                    workflow=_fail_workflow(
                        session, workflow, PreprocessingFailureCode.INPUT_UNAVAILABLE, actor
                    ),
                    preprocessing_required=True,
                    operation=None,
                    artifact=None,
                )

            try:
                registration = PluginRegistryQueryService(session).require_registration(
                    workflow.plugin_registration_id
                )
            except PluginRegistrationNotFoundError:
                return PreprocessingExecutionOutcome(
                    workflow=_fail_workflow(
                        session,
                        workflow,
                        PreprocessingFailureCode.PLUGIN_UNAVAILABLE,
                        actor,
                        required_capability=PluginCapability.PREPROCESSING,
                    ),
                    preprocessing_required=True,
                    operation=None,
                    artifact=None,
                )

            if (
                source.id != workflow.source_dataset_version_id
                or registration.id != workflow.plugin_registration_id
            ):
                return PreprocessingExecutionOutcome(
                    workflow=_fail_workflow(
                        session, workflow, PreprocessingFailureCode.CONTEXT_INVALID, actor
                    ),
                    preprocessing_required=True,
                    operation=None,
                    artifact=None,
                )

            dataset_commands = DatasetCommandService(session)
            created_operation = dataset_commands.create_preprocessing_operation(
                CreatePreprocessingOperationCommand(
                    workflow_id=workflow.id,
                    source_dataset_version_id=source.id,
                    plugin_registration_id=registration.id,
                    preprocessing_config=json_object_value(config.preprocessing_config),
                )
            )

            if not source.manifest_ref.strip():
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_operation.id,
                    PreprocessingFailureCode.INPUT_UNAVAILABLE,
                    actor,
                )

            if (
                registration.status.value != "ACTIVE"
                or registration.validation_status.value != "VALID"
                or PluginCapability.PREPROCESSING not in registration.capabilities
            ):
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_operation.id,
                    PreprocessingFailureCode.PLUGIN_UNAVAILABLE,
                    actor,
                    required_capability=PluginCapability.PREPROCESSING,
                )

            try:
                verification_input = PluginCapabilityVerificationInput.from_registration(
                    registration,
                    ResolvePluginCapabilityCommand(
                        plugin_id=registration.plugin_id,
                        version=registration.version,
                        required_capability=PluginCapability.PREPROCESSING,
                    ),
                )
            except ValueError:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_operation.id,
                    PreprocessingFailureCode.CONTEXT_INVALID,
                    actor,
                    required_capability=PluginCapability.PREPROCESSING,
                )

            pinned_workflow = _to_snapshot(workflow)
            pinned_source = source
            pinned_registration = registration

        # Detached preparation (outside DB sessions, transactions, and row locks).
        try:
            assigned_target = self._artifact_store.allocate_preprocessing_staging(
                workflow_id, created_operation.id
            )
        except ArtifactStoreError:
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_operation,
                actor,
                PreprocessingFailureCode.PREPARATION_FAILED,
            )

        try:
            resolved = self._verifier(verification_input)
        except PluginManagementError:
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_operation,
                actor,
                PreprocessingFailureCode.PLUGIN_UNAVAILABLE,
                required_capability=PluginCapability.PREPROCESSING,
            )

        if (
            resolved.plugin_registration_id != pinned_registration.id
            or resolved.plugin_id != pinned_registration.plugin_id
            or resolved.version != pinned_registration.version
            or resolved.capability_type is not PluginCapability.PREPROCESSING
            or not isinstance(resolved.handle, PreprocessingCapability)
        ):
            return self._record_preparation_failure(
                pinned_workflow,
                pinned_validation,
                created_operation,
                actor,
                PreprocessingFailureCode.CONTEXT_INVALID,
                required_capability=PluginCapability.PREPROCESSING,
            )

        prep_input = _build_preprocessing_input(
            pinned_workflow,
            pinned_source,
            pinned_registration,
            created_operation,
            config,
            assigned_target,
        )

        # Tx2: fresh locked admission transaction (Workflow before PreprocessingOperation).
        admitted_operation = self._admit_running(
            pinned_workflow,
            pinned_validation,
            pinned_source,
            created_operation,
            verification_input,
            actor,
        )
        if isinstance(admitted_operation, PreprocessingExecutionOutcome):
            return admitted_operation

        # Outside transactions: invoke plugin, revalidate output, seal & publish artifact.
        execution_result = self._execute_and_publish(resolved.handle, prep_input, assigned_target)

        # Tx3: fresh atomic completion or execution failure transaction.
        return self._complete_or_fail_running(
            pinned_workflow,
            pinned_validation,
            admitted_operation,
            actor,
            execution_result,
        )

    @staticmethod
    def _fail_both_in_tx(
        session: Session,
        workflow: Workflow,
        operation_id: uuid.UUID,
        code: PreprocessingFailureCode,
        actor: ActorContext,
        *,
        required_capability: PluginCapability | None = None,
    ) -> PreprocessingExecutionOutcome:
        failed_op = DatasetCommandService(session).fail_preprocessing(
            FailPreprocessingCommand(
                preprocessing_operation_id=operation_id,
                error_info=PreprocessingErrorInfo.for_code(code),
            )
        )
        failed_workflow = _fail_workflow(
            session,
            workflow,
            code,
            actor,
            operation_id=failed_op.id,
            required_capability=required_capability,
        )
        return PreprocessingExecutionOutcome(
            workflow=failed_workflow,
            preprocessing_required=True,
            operation=failed_op,
            artifact=None,
        )

    def _record_preparation_failure(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        created_operation: PreprocessingOperationSnapshot,
        actor: ActorContext,
        code: PreprocessingFailureCode,
        *,
        required_capability: PluginCapability | None = None,
    ) -> PreprocessingExecutionOutcome:
        with self._sessions() as session, session.begin():
            workflow, validation = _require_eligible_workflow_and_validation(
                session, pinned_workflow.id, actor
            )
            if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                raise PreprocessingContextChangedError(
                    "Workflow context changed before recording preparation failure"
                )
            current_op = DatasetQueryService(session).find_preprocessing_operation_by_workflow(
                pinned_workflow.id
            )
            if (
                current_op is None
                or current_op.id != created_operation.id
                or current_op.status is not PreprocessingStatus.CREATED
            ):
                raise PreprocessingConflictError(
                    "Preprocessing operation state changed before recording preparation failure"
                )
            return self._fail_both_in_tx(
                session,
                workflow,
                created_operation.id,
                code,
                actor,
                required_capability=required_capability,
            )

    def _admit_running(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        pinned_source: DatasetVersionSnapshot,
        created_operation: PreprocessingOperationSnapshot,
        verification_input: PluginCapabilityVerificationInput,
        actor: ActorContext,
    ) -> PreprocessingOperationSnapshot | PreprocessingExecutionOutcome:
        with self._sessions() as session, session.begin():
            workflow, validation = _require_eligible_workflow_and_validation(
                session, pinned_workflow.id, actor
            )
            if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                raise PreprocessingContextChangedError(
                    "Workflow or validation context changed during preprocessing preparation"
                )
            current_op = DatasetQueryService(session).find_preprocessing_operation_by_workflow(
                pinned_workflow.id
            )
            if (
                current_op is None
                or current_op.id != created_operation.id
                or current_op.status is not PreprocessingStatus.CREATED
                or current_op != created_operation
            ):
                raise PreprocessingConflictError(
                    "Preprocessing operation is no longer eligible for admission"
                )

            source = DatasetQueryService(session).get_dataset_version(
                pinned_workflow.source_dataset_version_id
            )
            if source is None:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_operation.id,
                    PreprocessingFailureCode.INPUT_UNAVAILABLE,
                    actor,
                )
            if not same_dataset_version_snapshot(source, pinned_source):
                raise PreprocessingContextChangedError(
                    "Pinned source DatasetVersion changed during preprocessing preparation"
                )
            if not source.manifest_ref.strip():
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_operation.id,
                    PreprocessingFailureCode.INPUT_UNAVAILABLE,
                    actor,
                )

            registration = PluginRegistryQueryService(session).get_registration(
                pinned_workflow.plugin_registration_id
            )
            if registration is None:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_operation.id,
                    PreprocessingFailureCode.PLUGIN_UNAVAILABLE,
                    actor,
                    required_capability=PluginCapability.PREPROCESSING,
                )
            if not same_plugin_release_identity(registration, verification_input):
                raise PreprocessingContextChangedError(
                    "Pinned plugin registration release changed during preprocessing preparation"
                )
            if (
                registration.status.value != "ACTIVE"
                or registration.validation_status.value != "VALID"
                or PluginCapability.PREPROCESSING not in registration.capabilities
            ):
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    created_operation.id,
                    PreprocessingFailureCode.PLUGIN_UNAVAILABLE,
                    actor,
                    required_capability=PluginCapability.PREPROCESSING,
                )

            return DatasetCommandService(session).mark_preprocessing_running(
                MarkPreprocessingRunningCommand(preprocessing_operation_id=created_operation.id)
            )

    def _execute_and_publish(
        self,
        handle: PreprocessingCapability,
        prep_input: PreprocessingInput,
        assigned_target: AssignedPreprocessingTarget,
    ) -> tuple[
        PublishedPreparedDataDescriptor | None,
        PreprocessingCompletionEnvelope | None,
        PreprocessingFailureCode | None,
        PluginCapability | None,
    ]:
        try:
            output = handle.preprocess(prep_input)
        except SQLAlchemyError:
            raise
        except Exception:
            return (
                None,
                None,
                PreprocessingFailureCode.EXECUTION_FAILED,
                PluginCapability.PREPROCESSING,
            )

        if not isinstance(output, PreprocessingOutput):
            return None, None, PreprocessingFailureCode.OUTPUT_INVALID, None

        try:
            checked = PreprocessingOutput.model_validate(
                output.model_dump(warnings=False), strict=True
            )
            envelope = PreprocessingCompletionEnvelope(
                schema_version=1,
                preprocessing_summary=checked.preprocessing_summary,
                applied_config=json_object_value(checked.applied_config),
                output_metadata=json_object_value(checked.output_metadata),
            )
        except (ValidationError, ValueError, TypeError):
            return None, None, PreprocessingFailureCode.OUTPUT_INVALID, None

        try:
            published = self._artifact_store.publish_prepared_artifact(
                assigned_target, checked.prepared_data_ref
            )
        except (ArtifactReferenceError, ArtifactConfinementError, ArtifactIntegrityError):
            return None, None, PreprocessingFailureCode.ARTIFACT_INVALID, None
        except (ArtifactCollisionError, ArtifactStorageIOError, ArtifactStoreError):
            return None, None, PreprocessingFailureCode.PUBLICATION_FAILED, None

        return published, envelope, None, None

    def _complete_or_fail_running(
        self,
        pinned_workflow: WorkflowSnapshot,
        pinned_validation: ValidationResultSnapshot,
        admitted_operation: PreprocessingOperationSnapshot,
        actor: ActorContext,
        execution_result: tuple[
            PublishedPreparedDataDescriptor | None,
            PreprocessingCompletionEnvelope | None,
            PreprocessingFailureCode | None,
            PluginCapability | None,
        ],
    ) -> PreprocessingExecutionOutcome:
        published, envelope, failure_code, failure_capability = execution_result
        with self._sessions() as session, session.begin():
            workflow, validation = _require_eligible_workflow_and_validation(
                session, pinned_workflow.id, actor
            )
            if _to_snapshot(workflow) != pinned_workflow or validation != pinned_validation:
                raise PreprocessingContextChangedError(
                    "Workflow context changed during preprocessing execution"
                )
            current_op = DatasetQueryService(session).find_preprocessing_operation_by_workflow(
                pinned_workflow.id
            )
            if (
                current_op is None
                or current_op.id != admitted_operation.id
                or current_op.status is not PreprocessingStatus.RUNNING
                or current_op != admitted_operation
            ):
                raise PreprocessingConflictError(
                    "Preprocessing operation state changed during execution"
                )

            if failure_code is not None:
                return self._fail_both_in_tx(
                    session,
                    workflow,
                    admitted_operation.id,
                    failure_code,
                    actor,
                    required_capability=failure_capability,
                )

            assert published is not None and envelope is not None
            completion = DatasetCommandService(session).complete_preprocessing(
                CompletePreprocessingCommand(
                    preprocessing_operation_id=admitted_operation.id,
                    prepared_data_ref=published,
                    completion=envelope,
                )
            )
            AuditCommandService(session).record_event(
                RecordAuditEventCommand(
                    event_type=AuditEventType.PREPROCESSING_COMPLETED,
                    actor_id=actor.actor_id,
                    target_type="workflow",
                    target_id=workflow.id,
                    details={
                        "workflow_state": workflow.state.value,
                        "preprocessing_operation_id": str(completion.operation.id),
                        "prepared_data_artifact_id": str(completion.prepared_data_artifact.id),
                    },
                )
            )
            return PreprocessingExecutionOutcome(
                workflow=_to_snapshot(workflow),
                preprocessing_required=True,
                operation=completion.operation,
                artifact=completion.prepared_data_artifact,
            )
