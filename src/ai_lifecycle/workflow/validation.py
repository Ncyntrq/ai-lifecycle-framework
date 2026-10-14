"""P0 validation execution in one process, with no transaction across plugin code."""

import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from threading import Lock

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    PluginCapability,
    ValidationCapability,
    ValidationInput,
    ValidationOutput,
)
from ai_lifecycle.plugin_management.errors import PluginManagementError
from ai_lifecycle.plugin_management.resolver import PluginResolver
from ai_lifecycle.plugin_management.schemas import ResolvePluginCapabilityCommand
from ai_lifecycle.plugin_management.service import PluginRegistryQueryService
from ai_lifecycle.workflow.errors import (
    ValidationAlreadyRecordedError,
    ValidationCapacityError,
    ValidationContextChangedError,
    ValidationInProgressError,
    ValidationNotAllowedError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.repository import ValidationResultRepository, WorkflowRepository
from ai_lifecycle.workflow.schemas import (
    LifecycleConfig,
    ValidationExecutionOutcome,
    ValidationFailureCode,
    WorkflowFailureReason,
    WorkflowSnapshot,
    _ValidationEvidence,
)
from ai_lifecycle.workflow.service import _to_snapshot, _validation_to_snapshot
from ai_lifecycle.workflow.state import WorkflowState, require_transition


class _InvocationGuard:
    """Reject overlaps instead of waiting; memory is bounded by active capacity."""

    def __init__(self, capacity: int = 128) -> None:
        self._capacity = capacity
        self._active: set[uuid.UUID] = set()
        self._lock = Lock()

    @contextmanager
    def claim(self, workflow_id: uuid.UUID) -> Iterator[None]:
        with self._lock:
            if workflow_id in self._active:
                raise ValidationInProgressError(f"Validation already executing: {workflow_id}")
            if len(self._active) >= self._capacity:
                raise ValidationCapacityError("Validation execution capacity exhausted")
            self._active.add(workflow_id)
        try:
            yield
        finally:
            with self._lock:
                self._active.remove(workflow_id)


_INVOCATIONS = _InvocationGuard()


class _TechnicalFailure(Exception):
    def __init__(self, code: ValidationFailureCode, message: str) -> None:
        self.reason = WorkflowFailureReason(
            code=code,
            stage="VALIDATION",
            message=message,
            required_capability=PluginCapability.VALIDATION,
        )
        super().__init__(message)


def _check_request(session: Session, workflow_id: uuid.UUID, actor: ActorContext) -> Workflow:
    workflow = WorkflowRepository(session).get_for_update(workflow_id)
    if workflow is None:
        raise WorkflowNotFoundError(workflow_id)
    if workflow.initiated_by != actor.actor_id:
        raise WorkflowOwnershipError(workflow_id)
    if ValidationResultRepository(session).find_by_workflow(workflow_id) is not None:
        raise ValidationAlreadyRecordedError(f"Validation already recorded: {workflow_id}")
    if workflow.state is not WorkflowState.IN_PROGRESS:
        raise ValidationNotAllowedError(f"Validation requires IN_PROGRESS, got {workflow.state}")
    return workflow


def _fail(
    session: Session, workflow: Workflow, reason: WorkflowFailureReason
) -> ValidationExecutionOutcome:
    require_transition(workflow.state, WorkflowState.FAILED)
    workflow.state = WorkflowState.FAILED
    workflow.completed_at = datetime.now(UTC)
    workflow.failure_reason = reason.model_dump(mode="json")
    session.flush()
    return ValidationExecutionOutcome(workflow=_to_snapshot(workflow), validation_result=None)


def _prepare(
    session: Session, workflow: Workflow, resolver: PluginResolver
) -> tuple[ValidationCapability, ValidationInput]:
    try:
        config = LifecycleConfig.model_validate(workflow.lifecycle_config)
    except ValidationError as exc:
        raise _TechnicalFailure(
            ValidationFailureCode.CONTEXT_INVALID, "Pinned validation configuration is invalid"
        ) from exc
    try:
        source = DatasetQueryService(session).require_dataset_version(
            workflow.source_dataset_version_id
        )
    except DatasetVersionNotFoundError as exc:
        raise _TechnicalFailure(
            ValidationFailureCode.INPUT_UNAVAILABLE, "Pinned source DatasetVersion is unavailable"
        ) from exc
    if source.id != workflow.source_dataset_version_id:
        raise _TechnicalFailure(ValidationFailureCode.CONTEXT_INVALID, "Source identity mismatch")
    if not source.manifest_ref.strip():
        raise _TechnicalFailure(
            ValidationFailureCode.INPUT_UNAVAILABLE, "Source manifest reference is missing"
        )
    try:
        registration = PluginRegistryQueryService(session).require_registration(
            workflow.plugin_registration_id
        )
        if registration.status.value != "ACTIVE" or registration.validation_status.value != "VALID":
            raise _TechnicalFailure(
                ValidationFailureCode.PLUGIN_UNAVAILABLE, "Pinned plugin must be ACTIVE and VALID"
            )
        resolved = resolver.resolve_exact(
            ResolvePluginCapabilityCommand(
                plugin_id=registration.plugin_id,
                version=registration.version,
                required_capability=PluginCapability.VALIDATION,
            )
        )
    except PluginManagementError as exc:
        # Resolver includes eligibility, artifact integrity and implementation verification.
        raise _TechnicalFailure(
            ValidationFailureCode.PLUGIN_UNAVAILABLE,
            "Pinned validation plugin could not be resolved and verified",
        ) from exc
    if (
        registration.id != workflow.plugin_registration_id
        or resolved.plugin_registration_id != workflow.plugin_registration_id
        or resolved.plugin_id != registration.plugin_id
        or resolved.version != registration.version
        or resolved.capability_type is not PluginCapability.VALIDATION
        or not isinstance(resolved.handle, ValidationCapability)
    ):
        raise _TechnicalFailure(
            ValidationFailureCode.CONTEXT_INVALID,
            "Resolved validation capability does not match pinned context",
        )

    # DTO serialization detaches nested objects from ORM storage before plugin code sees them.
    source_payload = source.model_dump(mode="json")
    input = ValidationInput(
        dataset_ref=ArtifactDescriptor(
            artifact_ref=source.manifest_ref,
            metadata=source_payload["metadata"],
        ),
        metadata={"workflow_metadata": _to_snapshot(workflow).model_dump(mode="json")["metadata"]},
        validation_context={
            "workflow_id": str(workflow.id),
            "source_dataset_version_id": str(source.id),
            "dataset_id": str(source.dataset_id),
            "dataset_version": source.version,
            "content_identity": source.content_identity,
            "plugin_registration_id": str(registration.id),
            "plugin_id": registration.plugin_id,
            "plugin_version": registration.version,
            "validation_config": config.model_dump(mode="json")["validation_config"],
        },
    )
    return resolved.handle, input


def _validate_output(output: object) -> _ValidationEvidence:
    if not isinstance(output, ValidationOutput):
        raise _TechnicalFailure(
            ValidationFailureCode.OUTPUT_INVALID, "Plugin must return ValidationOutput"
        )
    try:
        # Revalidate instances too: model_copy/model_construct can bypass contract validation.
        checked = ValidationOutput.model_validate(output.model_dump(warnings=False), strict=True)
        return _ValidationEvidence(
            valid=checked.valid,
            violations=checked.violations,
            warnings=checked.warnings,
            summary=checked.summary,
            metadata=checked.output_metadata,
        )
    except (ValidationError, ValueError, TypeError) as exc:
        raise _TechnicalFailure(
            ValidationFailureCode.OUTPUT_INVALID, "Plugin returned incompatible validation evidence"
        ) from exc


class DomainValidationCoordinator:
    """Own independent short transactions; caller must commit Workflow creation/start first.

    External execution requires the initiating ML_ENGINEER. Trusted orchestration can
    supply that same actor context; there is no authorization bypass API.
    """

    def __init__(
        self,
        session_factory: Callable[[], Session],
        resolver_factory: Callable[[Session], PluginResolver] = PluginResolver,
    ) -> None:
        self._sessions = session_factory
        self._resolvers = resolver_factory

    def execute_validation(
        self, workflow_id: uuid.UUID, actor: ActorContext
    ) -> ValidationExecutionOutcome:
        require_role(actor, Role.ML_ENGINEER)
        with _INVOCATIONS.claim(workflow_id):
            with self._sessions() as session, session.begin():
                workflow = _check_request(session, workflow_id, actor)
                pinned = _to_snapshot(workflow)
                try:
                    handle, input = _prepare(session, workflow, self._resolvers(session))
                except _TechnicalFailure as failure:
                    outcome = _fail(session, workflow, failure.reason)
                    # The context manager must commit successfully before this is returned.
                    return outcome

            # No Session, transaction, connection checkout or row lock spans validate().
            try:
                output = handle.validate(input)
            except SQLAlchemyError:
                # Infrastructure failures must propagate, even when raised by the plugin.
                raise
            except Exception:
                # Only invocation failures are classified here. Persist no exception details;
                # BaseException termination and errors in preparation/completion stay outside.
                failure_reason = _TechnicalFailure(
                    ValidationFailureCode.EXECUTION_FAILED, "Validation plugin execution failed"
                ).reason
                return self._complete(pinned, actor, failure_reason=failure_reason)
            try:
                evidence = _validate_output(output)
            except _TechnicalFailure as failure:
                return self._complete(pinned, actor, failure_reason=failure.reason)
            return self._complete(pinned, actor, evidence=evidence)

    def _complete(
        self,
        pinned: WorkflowSnapshot,
        actor: ActorContext,
        *,
        evidence: _ValidationEvidence | None = None,
        failure_reason: WorkflowFailureReason | None = None,
    ) -> ValidationExecutionOutcome:
        with self._sessions() as session, session.begin():
            workflow = _check_request(session, pinned.id, actor)
            if _to_snapshot(workflow) != pinned:
                raise ValidationContextChangedError("Workflow changed during validation execution")
            if failure_reason is not None:
                return _fail(session, workflow, failure_reason)
            if evidence is None:
                raise AssertionError(
                    "Validation completion requires evidence or a technical failure"
                )
            result = ValidationResult(
                workflow_id=workflow.id,
                valid=evidence.valid,
                violations=list(evidence.violations),
                warnings=list(evidence.warnings),
                summary=evidence.summary,
                metadata_=evidence.model_dump(mode="json")["metadata"],
            )
            ValidationResultRepository(session).add(result)
            session.flush()
            if not result.valid:
                require_transition(workflow.state, WorkflowState.VALIDATION_FAILED)
                workflow.state = WorkflowState.VALIDATION_FAILED
                workflow.completed_at = datetime.now(UTC)
                session.flush()
            return ValidationExecutionOutcome(
                workflow=_to_snapshot(workflow), validation_result=_validation_to_snapshot(result)
            )
