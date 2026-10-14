import uuid
from datetime import UTC, datetime

from pydantic import ValidationError
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.evaluation import (
    QualityGatePolicyDisabledError,
    QualityGatePolicyNotFoundError,
    QualityGatePolicyQueryService,
)
from ai_lifecycle.plugin_management.errors import (
    PluginManagementError,
    PluginRegistrationNotFoundError,
)
from ai_lifecycle.plugin_management.resolver import PluginResolver
from ai_lifecycle.plugin_management.schemas import ResolvePluginCapabilityCommand
from ai_lifecycle.plugin_management.service import PluginRegistryQueryService
from ai_lifecycle.workflow.errors import (
    ValidationResultNotFoundError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.repository import ValidationResultRepository, WorkflowRepository
from ai_lifecycle.workflow.schemas import (
    CreateWorkflowCommand,
    LifecycleConfig,
    PreExecutionFailureCode,
    ValidationResultSnapshot,
    WorkflowFailureReason,
    WorkflowSnapshot,
)
from ai_lifecycle.workflow.state import WorkflowState, require_transition


def _to_snapshot(workflow: Workflow) -> WorkflowSnapshot:
    return WorkflowSnapshot.model_validate(
        {
            "id": workflow.id,
            "source_dataset_version_id": workflow.source_dataset_version_id,
            "evaluation_dataset_version_id": workflow.evaluation_dataset_version_id,
            "plugin_registration_id": workflow.plugin_registration_id,
            "quality_gate_policy_id": workflow.quality_gate_policy_id,
            "lifecycle_config": workflow.lifecycle_config,
            "initiated_by": workflow.initiated_by,
            "state": workflow.state,
            "created_at": workflow.created_at,
            "started_at": workflow.started_at,
            "completed_at": workflow.completed_at,
            "failure_reason": workflow.failure_reason,
            "metadata": workflow.metadata_,
        }
    )


def _validation_to_snapshot(result: ValidationResult) -> ValidationResultSnapshot:
    return ValidationResultSnapshot(
        id=result.id,
        workflow_id=result.workflow_id,
        valid=result.valid,
        violations=tuple(result.violations),
        warnings=tuple(result.warnings),
        summary=result.summary,
        created_at=result.created_at,
        metadata=result.metadata_,
    )


class _PreExecutionFailure(Exception):
    def __init__(self, reason: WorkflowFailureReason) -> None:
        self.reason = reason
        super().__init__(reason.message)


def _require_exact_id(actual: uuid.UUID, pinned: uuid.UUID) -> None:
    if actual != pinned:
        raise _PreExecutionFailure(
            WorkflowFailureReason(
                code=PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH,
                message=f"Resolved identity {actual} does not match pinned identity {pinned}",
            )
        )


class WorkflowCommandService:
    """Persist context and authorize start; the caller owns the transaction."""

    def __init__(self, session: Session, resolver: PluginResolver | None = None) -> None:
        self._session = session
        self._repository = WorkflowRepository(session)
        self._dataset_query = DatasetQueryService(session)
        self._plugin_query = PluginRegistryQueryService(session)
        self._policy_query = QualityGatePolicyQueryService(session)
        self._resolver = resolver or PluginResolver(session)

    def create_workflow(
        self, command: CreateWorkflowCommand, actor: ActorContext
    ) -> WorkflowSnapshot:
        require_role(actor, Role.ML_ENGINEER)
        command = CreateWorkflowCommand.model_validate(command.model_dump(warnings=False))

        # Foreign keys require existing references. Operational eligibility is checked at start.
        self._dataset_query.require_dataset_version(command.source_dataset_version_id)
        self._dataset_query.require_dataset_version(command.evaluation_dataset_version_id)
        self._plugin_query.require_registration(command.plugin_registration_id)
        self._policy_query.require_policy(command.quality_gate_policy_id)

        payload = command.model_dump(mode="json")
        workflow = Workflow(
            source_dataset_version_id=command.source_dataset_version_id,
            evaluation_dataset_version_id=command.evaluation_dataset_version_id,
            plugin_registration_id=command.plugin_registration_id,
            quality_gate_policy_id=command.quality_gate_policy_id,
            lifecycle_config=payload["lifecycle_config"],
            initiated_by=actor.actor_id,
            state=WorkflowState.CREATED,
            started_at=None,
            completed_at=None,
            failure_reason=None,
            metadata_=payload["metadata"],
        )
        self._repository.add(workflow)
        self._session.flush()
        return _to_snapshot(workflow)

    def start_workflow(self, workflow_id: uuid.UUID, actor: ActorContext) -> WorkflowSnapshot:
        require_role(actor, Role.ML_ENGINEER)
        workflow = self._repository.get_for_update(workflow_id)
        if workflow is None:
            raise WorkflowNotFoundError(workflow_id)
        if workflow.initiated_by != actor.actor_id:
            raise WorkflowOwnershipError(workflow_id)
        require_transition(workflow.state, WorkflowState.IN_PROGRESS)

        try:
            self._validate_start_context(workflow)
        except _PreExecutionFailure as failure:
            require_transition(workflow.state, WorkflowState.FAILED)
            workflow.state = WorkflowState.FAILED
            workflow.completed_at = datetime.now(UTC)
            workflow.failure_reason = failure.reason.model_dump(mode="json")
            self._session.flush()
            # Return the failure outcome so an exception handler does not accidentally roll it back.
            return _to_snapshot(workflow)

        workflow.state = WorkflowState.IN_PROGRESS
        workflow.started_at = datetime.now(UTC)
        self._session.flush()
        return _to_snapshot(workflow)

    def _validate_start_context(self, workflow: Workflow) -> None:
        try:
            configuration = LifecycleConfig.model_validate(workflow.lifecycle_config)
        except ValidationError as exc:
            raise _PreExecutionFailure(
                WorkflowFailureReason(
                    code=PreExecutionFailureCode.CONFIGURATION_INVALID, message=str(exc)
                )
            ) from exc

        for version_id, failure_code in (
            (
                workflow.source_dataset_version_id,
                PreExecutionFailureCode.SOURCE_DATASET_UNAVAILABLE,
            ),
            (
                workflow.evaluation_dataset_version_id,
                PreExecutionFailureCode.EVALUATION_DATASET_UNAVAILABLE,
            ),
        ):
            try:
                version = self._dataset_query.require_dataset_version(version_id)
            except DatasetVersionNotFoundError as exc:
                raise _PreExecutionFailure(
                    WorkflowFailureReason(code=failure_code, message=str(exc))
                ) from exc
            _require_exact_id(version.id, version_id)

        try:
            registration = self._plugin_query.require_registration(workflow.plugin_registration_id)
        except PluginRegistrationNotFoundError as exc:
            raise _PreExecutionFailure(
                WorkflowFailureReason(
                    code=PreExecutionFailureCode.PLUGIN_UNAVAILABLE, message=str(exc)
                )
            ) from exc
        _require_exact_id(registration.id, workflow.plugin_registration_id)
        if registration.validation_status.value != "VALID" or registration.status.value != "ACTIVE":
            raise _PreExecutionFailure(
                WorkflowFailureReason(
                    code=PreExecutionFailureCode.PLUGIN_UNAVAILABLE,
                    message="Pinned PluginRegistration must be VALID and ACTIVE",
                )
            )

        for capability in configuration.required_capabilities:
            if capability not in registration.capabilities:
                raise _PreExecutionFailure(
                    WorkflowFailureReason(
                        code=PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                        message=f"Pinned plugin does not declare required capability: {capability}",
                        required_capability=capability,
                    )
                )

        try:
            policy = self._policy_query.require_active_policy(workflow.quality_gate_policy_id)
        except (QualityGatePolicyNotFoundError, QualityGatePolicyDisabledError) as exc:
            raise _PreExecutionFailure(
                WorkflowFailureReason(
                    code=PreExecutionFailureCode.POLICY_UNAVAILABLE, message=str(exc)
                )
            ) from exc
        _require_exact_id(policy.id, workflow.quality_gate_policy_id)

        for capability in configuration.required_capabilities:
            try:
                resolved = self._resolver.resolve_exact(
                    ResolvePluginCapabilityCommand(
                        plugin_id=registration.plugin_id,
                        version=registration.version,
                        required_capability=capability,
                    )
                )
            except PluginManagementError as exc:
                raise _PreExecutionFailure(
                    WorkflowFailureReason(
                        code=PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                        message=str(exc),
                        required_capability=capability,
                    )
                ) from exc
            _require_exact_id(resolved.plugin_registration_id, workflow.plugin_registration_id)
            if (
                resolved.plugin_id != registration.plugin_id
                or resolved.version != registration.version
                or resolved.capability_type is not capability
            ):
                raise _PreExecutionFailure(
                    WorkflowFailureReason(
                        code=PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH,
                        message="Resolver did not return the exact requested plugin capability",
                        required_capability=capability,
                    )
                )


class WorkflowQueryService:
    def __init__(self, session: Session) -> None:
        self._repository = WorkflowRepository(session)
        self._validation_repository = ValidationResultRepository(session)

    def get_workflow(self, workflow_id: uuid.UUID) -> WorkflowSnapshot | None:
        workflow = self._repository.get(workflow_id)
        return None if workflow is None else _to_snapshot(workflow)

    def require_workflow(self, workflow_id: uuid.UUID) -> WorkflowSnapshot:
        workflow = self.get_workflow(workflow_id)
        if workflow is None:
            raise WorkflowNotFoundError(workflow_id)
        return workflow

    def get_validation_result(self, result_id: uuid.UUID) -> ValidationResultSnapshot | None:
        result = self._validation_repository.get(result_id)
        return None if result is None else _validation_to_snapshot(result)

    def require_validation_result(self, result_id: uuid.UUID) -> ValidationResultSnapshot:
        result = self.get_validation_result(result_id)
        if result is None:
            raise ValidationResultNotFoundError(result_id)
        return result

    def find_validation_result_by_workflow(
        self, workflow_id: uuid.UUID
    ) -> ValidationResultSnapshot | None:
        result = self._validation_repository.find_by_workflow(workflow_id)
        return None if result is None else _validation_to_snapshot(result)
