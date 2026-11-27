from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any

from pydantic import ValidationError
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.events import AuditEventType, RecordAuditEventCommand
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.common.immutable_json import same_json_value
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.evaluation import (
    EvaluationQueryService,
    QualityGatePolicyDisabledError,
    QualityGatePolicyNotFoundError,
    QualityGatePolicyQueryService,
)
from ai_lifecycle.model_lifecycle import ModelLifecycleQueryService
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    PluginRegistrationSnapshot,
    PluginResolver,
    ResolvedCapability,
    ResolvePluginCapabilityCommand,
    verify_plugin_capabilities_snapshot,
)
from ai_lifecycle.plugin_management.errors import (
    MissingCapabilityImplementationError,
    PluginManagementError,
    PluginRegistrationNotFoundError,
    PluginResolutionError,
)
from ai_lifecycle.plugin_management.service import PluginRegistryQueryService
from ai_lifecycle.workflow._snapshot_identity import same_plugin_release_identity
from ai_lifecycle.workflow.errors import (
    ValidationResultNotFoundError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.repository import ValidationResultRepository, WorkflowRepository
from ai_lifecycle.workflow.review_contracts import (
    HumanReviewDecisionOutcome,
    SubmitWorkflowReviewCommand,
)
from ai_lifecycle.workflow.schemas import (
    CreateWorkflowCommand,
    LifecycleConfig,
    PreExecutionFailureCode,
    ValidationResultSnapshot,
    WorkflowFailureReason,
    WorkflowSnapshot,
)
from ai_lifecycle.workflow.stage_projection import (
    WorkflowDisplayStage,
    WorkflowStageView,
    derive_stage_from_workflow_snapshots,
)
from ai_lifecycle.workflow.state import (
    TERMINAL_STATES,
    WorkflowState,
    require_transition,
)

if TYPE_CHECKING:
    from ai_lifecycle.workflow.orchestrator import (
        WorkflowOrchestrationOutcome,
        WorkflowOrchestrator,
    )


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


_PRE_EXECUTION_MESSAGES = {
    PreExecutionFailureCode.SOURCE_DATASET_UNAVAILABLE: (
        "Pinned source DatasetVersion is unavailable."
    ),
    PreExecutionFailureCode.EVALUATION_DATASET_UNAVAILABLE: (
        "Pinned evaluation DatasetVersion is unavailable."
    ),
    PreExecutionFailureCode.PLUGIN_UNAVAILABLE: "Pinned plugin is unavailable.",
    PreExecutionFailureCode.CAPABILITY_UNAVAILABLE: "Pinned plugin capability is unavailable.",
    PreExecutionFailureCode.POLICY_UNAVAILABLE: "Pinned QualityGatePolicy is unavailable.",
    PreExecutionFailureCode.CONFIGURATION_INVALID: "Pinned lifecycle configuration is invalid.",
    PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH: (
        "Pinned lifecycle context identity does not match."
    ),
}


class _PreExecutionFailure(Exception):
    def __init__(
        self,
        code: PreExecutionFailureCode,
        required_capability: PluginCapability | None = None,
    ) -> None:
        # Only fixed descriptions enter new stored/returned diagnostics. Historical
        # WorkflowFailureReason payloads remain unrestricted and readable.
        self.reason = WorkflowFailureReason(
            code=code,
            message=_PRE_EXECUTION_MESSAGES[code],
            required_capability=required_capability,
        )
        super().__init__(self.reason.message)


def _require_exact_id(actual: uuid.UUID, pinned: uuid.UUID) -> None:
    if actual != pinned:
        raise _PreExecutionFailure(PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH)


def _extract_failed_capability(
    exc: PluginManagementError,
    required_capabilities: tuple[PluginCapability, ...],
) -> PluginCapability:
    if isinstance(exc, PluginResolutionError) and exc.required_capability is not None:
        return exc.required_capability
    if isinstance(exc, MissingCapabilityImplementationError):
        try:
            return PluginCapability(exc.capability)
        except ValueError:
            pass
    return required_capabilities[0]


def _same_lifecycle_config(left: LifecycleConfig, right: LifecycleConfig) -> bool:
    return (
        same_json_value(left.validation_config, right.validation_config)
        and same_json_value(left.training_config, right.training_config)
        and same_json_value(left.evaluation_config, right.evaluation_config)
        and (
            (left.preprocessing_config is None and right.preprocessing_config is None)
            or (
                left.preprocessing_config is not None
                and right.preprocessing_config is not None
                and same_json_value(left.preprocessing_config, right.preprocessing_config)
            )
        )
    )


def _check_locked_start_consistency(
    *,
    workflow: Workflow,
    locked_configuration: LifecycleConfig | None,
    locked_registration: PluginRegistrationSnapshot | None,
    phase_a_failure: WorkflowFailureReason | None,
    pinned_configuration: LifecycleConfig | None,
    pinned_registration: PluginRegistrationSnapshot | None,
    pinned_capabilities: frozenset[PluginCapability] | None,
    pinned_ids: tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID],
) -> WorkflowFailureReason | None:
    if locked_configuration is not None and locked_registration is not None:
        for capability in locked_configuration.required_capabilities:
            if capability not in locked_registration.capabilities:
                return _PreExecutionFailure(
                    PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                    required_capability=capability,
                ).reason

    if phase_a_failure is None:
        if (
            locked_registration is None
            or pinned_registration is None
            or locked_configuration is None
            or pinned_configuration is None
            or pinned_capabilities is None
            or not same_plugin_release_identity(locked_registration, pinned_registration)
            or frozenset(locked_registration.capabilities) != pinned_capabilities
            or not _same_lifecycle_config(locked_configuration, pinned_configuration)
            or (
                workflow.source_dataset_version_id,
                workflow.evaluation_dataset_version_id,
                workflow.plugin_registration_id,
                workflow.quality_gate_policy_id,
            )
            != pinned_ids
        ):
            return _PreExecutionFailure(PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH).reason

    return None


def _validate_start_db_context(
    workflow: Workflow,
    dataset_query: DatasetQueryService,
    plugin_query: PluginRegistryQueryService,
    policy_query: QualityGatePolicyQueryService,
) -> tuple[LifecycleConfig, PluginRegistrationSnapshot]:
    """Validate purely DB-resident Workflow context without plugin hashing or imports."""
    try:
        configuration = LifecycleConfig.model_validate(workflow.lifecycle_config)
    except ValidationError as exc:
        raise _PreExecutionFailure(PreExecutionFailureCode.CONFIGURATION_INVALID) from exc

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
            version = dataset_query.require_dataset_version(version_id)
        except DatasetVersionNotFoundError as exc:
            raise _PreExecutionFailure(failure_code) from exc
        _require_exact_id(version.id, version_id)

    try:
        registration = plugin_query.require_registration(workflow.plugin_registration_id)
    except PluginRegistrationNotFoundError as exc:
        raise _PreExecutionFailure(PreExecutionFailureCode.PLUGIN_UNAVAILABLE) from exc
    _require_exact_id(registration.id, workflow.plugin_registration_id)
    if registration.validation_status.value != "VALID" or registration.status.value != "ACTIVE":
        raise _PreExecutionFailure(PreExecutionFailureCode.PLUGIN_UNAVAILABLE)

    for capability in configuration.required_capabilities:
        if capability not in registration.capabilities:
            raise _PreExecutionFailure(
                PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                required_capability=capability,
            )

    try:
        policy = policy_query.require_active_policy(workflow.quality_gate_policy_id)
    except (QualityGatePolicyNotFoundError, QualityGatePolicyDisabledError) as exc:
        raise _PreExecutionFailure(PreExecutionFailureCode.POLICY_UNAVAILABLE) from exc
    _require_exact_id(policy.id, workflow.quality_gate_policy_id)

    return configuration, registration


def _verify_resolved_capability_identity(
    resolved: ResolvedCapability,
    workflow_plugin_registration_id: uuid.UUID,
    registration: PluginRegistrationSnapshot,
    capability: PluginCapability,
) -> None:
    _require_exact_id(resolved.plugin_registration_id, workflow_plugin_registration_id)
    if (
        resolved.plugin_id != registration.plugin_id
        or resolved.version != registration.version
        or resolved.capability_type is not capability
    ):
        raise _PreExecutionFailure(
            PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH,
            required_capability=capability,
        )


def _apply_start_outcome_and_audit(
    session: Session,
    workflow: Workflow,
    actor: ActorContext,
    failure_reason: WorkflowFailureReason | None,
) -> WorkflowSnapshot:
    if failure_reason is not None:
        require_transition(workflow.state, WorkflowState.FAILED)
        workflow.state = WorkflowState.FAILED
        workflow.completed_at = datetime.now(UTC)
        reason_payload = failure_reason.model_dump(mode="json")
        workflow.failure_reason = reason_payload
        session.flush()
        AuditCommandService(session).record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.WORKFLOW_START_FAILED,
                actor_id=actor.actor_id,
                target_type="workflow",
                target_id=workflow.id,
                details={
                    "state": workflow.state.value,
                    "failure_reason": reason_payload,
                },
            )
        )
        # Return the failure outcome so an exception handler does not accidentally roll it back.
        return _to_snapshot(workflow)

    workflow.state = WorkflowState.IN_PROGRESS
    workflow.started_at = datetime.now(UTC)
    session.flush()
    AuditCommandService(session).record_event(
        RecordAuditEventCommand(
            event_type=AuditEventType.WORKFLOW_STARTED,
            actor_id=actor.actor_id,
            target_type="workflow",
            target_id=workflow.id,
            details={"state": workflow.state.value},
        )
    )
    return _to_snapshot(workflow)


class WorkflowCommandService:
    """Persist context and authorize start; the caller owns the transaction."""

    def __init__(
        self,
        session: Session,
        resolver: PluginResolver | None = None,
        orchestrator: WorkflowOrchestrator | None = None,
    ) -> None:
        self._session = session
        self._repository = WorkflowRepository(session)
        self._dataset_query = DatasetQueryService(session)
        self._plugin_query = PluginRegistryQueryService(session)
        self._policy_query = QualityGatePolicyQueryService(session)
        self._custom_resolver = resolver is not None
        self._resolver = resolver or PluginResolver(session)
        self._orchestrator = orchestrator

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
        AuditCommandService(self._session).record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.WORKFLOW_CREATED,
                actor_id=actor.actor_id,
                target_type="workflow",
                target_id=workflow.id,
                details={
                    "state": workflow.state.value,
                    "plugin_registration_id": str(workflow.plugin_registration_id),
                    "quality_gate_policy_id": str(workflow.quality_gate_policy_id),
                },
            )
        )
        return _to_snapshot(workflow)

    def start_workflow(self, workflow_id: uuid.UUID, actor: ActorContext) -> WorkflowSnapshot:
        require_role(actor, Role.ML_ENGINEER)

        # Phase A (unlocked, strictly read-only): check pins and verify plugin capabilities ONCE
        # strictly BEFORE acquiring the Workflow FOR UPDATE row lock.
        unlocked = self._repository.get(workflow_id)
        if unlocked is None:
            raise WorkflowNotFoundError(workflow_id)
        if unlocked.initiated_by != actor.actor_id:
            raise WorkflowOwnershipError(workflow_id)
        require_transition(unlocked.state, WorkflowState.IN_PROGRESS)

        pinned_ids = (
            unlocked.source_dataset_version_id,
            unlocked.evaluation_dataset_version_id,
            unlocked.plugin_registration_id,
            unlocked.quality_gate_policy_id,
        )

        phase_a_failure: WorkflowFailureReason | None = None
        pinned_configuration: LifecycleConfig | None = None
        pinned_registration: PluginRegistrationSnapshot | None = None
        pinned_capabilities: frozenset[PluginCapability] | None = None
        try:
            pinned_configuration, pinned_registration = _validate_start_db_context(
                unlocked,
                self._dataset_query,
                self._plugin_query,
                self._policy_query,
            )
            pinned_capabilities = frozenset(pinned_registration.capabilities)
            self._verify_capabilities_unlocked(
                unlocked.plugin_registration_id,
                pinned_registration,
                pinned_configuration.required_capabilities,
            )
        except _PreExecutionFailure as failure:
            phase_a_failure = failure.reason

        # Phase B (Workflow FOR UPDATE): DB-only re-checks, ZERO plugin hashing under row lock.
        workflow = self._repository.get_for_update(workflow_id)
        if workflow is None:
            raise WorkflowNotFoundError(workflow_id)
        if workflow.initiated_by != actor.actor_id:
            raise WorkflowOwnershipError(workflow_id)
        require_transition(workflow.state, WorkflowState.IN_PROGRESS)

        locked_failure: WorkflowFailureReason | None = None
        locked_configuration: LifecycleConfig | None = None
        locked_registration: PluginRegistrationSnapshot | None = None
        try:
            locked_configuration, locked_registration = _validate_start_db_context(
                workflow,
                self._dataset_query,
                self._plugin_query,
                self._policy_query,
            )
        except _PreExecutionFailure as failure:
            locked_failure = failure.reason

        if locked_failure is None:
            locked_failure = _check_locked_start_consistency(
                workflow=workflow,
                locked_configuration=locked_configuration,
                locked_registration=locked_registration,
                phase_a_failure=phase_a_failure,
                pinned_configuration=pinned_configuration,
                pinned_registration=pinned_registration,
                pinned_capabilities=pinned_capabilities,
                pinned_ids=pinned_ids,
            )

        return _apply_start_outcome_and_audit(
            self._session,
            workflow,
            actor,
            locked_failure or phase_a_failure,
        )

    def _verify_capabilities_unlocked(
        self,
        workflow_plugin_registration_id: uuid.UUID,
        registration: PluginRegistrationSnapshot,
        required_capabilities: tuple[PluginCapability, ...],
    ) -> None:
        if not self._custom_resolver:
            try:
                resolved_map = verify_plugin_capabilities_snapshot(
                    registration,
                    required_capabilities,
                )
            except PluginManagementError as exc:
                raise _PreExecutionFailure(
                    PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                    required_capability=_extract_failed_capability(exc, required_capabilities),
                ) from exc
            for capability in required_capabilities:
                _verify_resolved_capability_identity(
                    resolved_map[capability],
                    workflow_plugin_registration_id,
                    registration,
                    capability,
                )
            return

        if type(self._resolver) is PluginResolver:
            try:
                resolved_map = self._resolver.resolve_all_exact(
                    registration.plugin_id,
                    registration.version,
                    required_capabilities,
                )
            except PluginManagementError as exc:
                raise _PreExecutionFailure(
                    PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                    required_capability=_extract_failed_capability(exc, required_capabilities),
                ) from exc
            for capability in required_capabilities:
                _verify_resolved_capability_identity(
                    resolved_map[capability],
                    workflow_plugin_registration_id,
                    registration,
                    capability,
                )
            return

        for capability in required_capabilities:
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
                    PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                    required_capability=capability,
                ) from exc
            _verify_resolved_capability_identity(
                resolved,
                workflow_plugin_registration_id,
                registration,
                capability,
            )

    def submit_review_decision(
        self, command: SubmitWorkflowReviewCommand, actor: ActorContext
    ) -> HumanReviewDecisionOutcome:
        from ai_lifecycle.workflow.review import submit_review_decision_in_session

        return submit_review_decision_in_session(self._session, command, actor)

    def orchestrate(
        self,
        workflow_id: uuid.UUID,
        actor: ActorContext,
        orchestrator: WorkflowOrchestrator | None = None,
    ) -> WorkflowOrchestrationOutcome:
        active_orchestrator = orchestrator or self._orchestrator
        if active_orchestrator is None:
            raise RuntimeError("WorkflowOrchestrator must be provided to orchestrate a workflow.")
        return active_orchestrator.run_until_review_or_terminal(workflow_id, actor)

    def orchestrate_workflow(
        self,
        workflow_id: uuid.UUID,
        actor: ActorContext,
        orchestrator: WorkflowOrchestrator | None = None,
    ) -> WorkflowOrchestrationOutcome:
        return self.orchestrate(workflow_id, actor, orchestrator=orchestrator)


class WorkflowStartCoordinator:
    """Own short Tx1 -> detached 1x plugin verification -> atomic Tx2 start boundaries."""

    def __init__(
        self,
        session_factory: Callable[[], Session],
        *,
        capability_verifier: Callable[[PluginCapabilityVerificationInput], ResolvedCapability]
        | None = None,
        resolver_factory: Callable[[Session], PluginResolver] | None = None,
    ) -> None:
        self._sessions = session_factory
        self._capability_verifier = capability_verifier
        self._resolver_factory = resolver_factory

    def start_workflow(self, workflow_id: uuid.UUID, actor: ActorContext) -> WorkflowSnapshot:
        require_role(actor, Role.ML_ENGINEER)

        # Tx1 (read-only, zero FOR UPDATE, zero mutations): verify eligibility and pin context.
        phase_a_failure: WorkflowFailureReason | None = None
        pinned_configuration: LifecycleConfig | None = None
        pinned_registration: PluginRegistrationSnapshot | None = None
        pinned_capabilities: frozenset[PluginCapability] | None = None
        required_capabilities: tuple[PluginCapability, ...] = ()
        pinned_plugin_reg_id: uuid.UUID | None = None
        pinned_ids: tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID] | None = None

        with self._sessions() as session, session.begin():
            workflow = WorkflowRepository(session).get(workflow_id)
            if workflow is None:
                raise WorkflowNotFoundError(workflow_id)
            if workflow.initiated_by != actor.actor_id:
                raise WorkflowOwnershipError(workflow_id)
            require_transition(workflow.state, WorkflowState.IN_PROGRESS)

            pinned_plugin_reg_id = workflow.plugin_registration_id
            pinned_ids = (
                workflow.source_dataset_version_id,
                workflow.evaluation_dataset_version_id,
                workflow.plugin_registration_id,
                workflow.quality_gate_policy_id,
            )
            try:
                pinned_configuration, pinned_registration = _validate_start_db_context(
                    workflow,
                    DatasetQueryService(session),
                    PluginRegistryQueryService(session),
                    QualityGatePolicyQueryService(session),
                )
                pinned_capabilities = frozenset(pinned_registration.capabilities)
                required_capabilities = pinned_configuration.required_capabilities
            except _PreExecutionFailure as failure:
                phase_a_failure = failure.reason

        # Detached verification (zero DB sessions/row locks on default & verifier paths).
        if phase_a_failure is None:
            assert pinned_registration is not None and pinned_plugin_reg_id is not None
            try:
                self._verify_capabilities_detached(
                    pinned_plugin_reg_id,
                    pinned_registration,
                    required_capabilities,
                )
            except _PreExecutionFailure as failure:
                phase_a_failure = failure.reason

        # Tx2 (Workflow FOR UPDATE): DB-only re-checks, ZERO re-hashing under lock, atomic commit.
        with self._sessions() as session, session.begin():
            workflow = WorkflowRepository(session).get_for_update(workflow_id)
            if workflow is None:
                raise WorkflowNotFoundError(workflow_id)
            if workflow.initiated_by != actor.actor_id:
                raise WorkflowOwnershipError(workflow_id)
            require_transition(workflow.state, WorkflowState.IN_PROGRESS)

            locked_failure: WorkflowFailureReason | None = None
            locked_configuration: LifecycleConfig | None = None
            locked_registration: PluginRegistrationSnapshot | None = None
            try:
                locked_configuration, locked_registration = _validate_start_db_context(
                    workflow,
                    DatasetQueryService(session),
                    PluginRegistryQueryService(session),
                    QualityGatePolicyQueryService(session),
                )
            except _PreExecutionFailure as failure:
                locked_failure = failure.reason

            if locked_failure is None:
                assert pinned_ids is not None
                locked_failure = _check_locked_start_consistency(
                    workflow=workflow,
                    locked_configuration=locked_configuration,
                    locked_registration=locked_registration,
                    phase_a_failure=phase_a_failure,
                    pinned_configuration=pinned_configuration,
                    pinned_registration=pinned_registration,
                    pinned_capabilities=pinned_capabilities,
                    pinned_ids=pinned_ids,
                )

            return _apply_start_outcome_and_audit(
                session,
                workflow,
                actor,
                locked_failure or phase_a_failure,
            )

    def _verify_capabilities_detached(
        self,
        workflow_plugin_registration_id: uuid.UUID,
        registration: PluginRegistrationSnapshot,
        required_capabilities: tuple[PluginCapability, ...],
    ) -> None:
        if self._capability_verifier is not None:
            for capability in required_capabilities:
                try:
                    basis = PluginCapabilityVerificationInput.from_registration(
                        registration,
                        ResolvePluginCapabilityCommand(
                            plugin_id=registration.plugin_id,
                            version=registration.version,
                            required_capability=capability,
                        ),
                    )
                    resolved = self._capability_verifier(basis)
                except (PluginManagementError, ValidationError, ValueError) as exc:
                    raise _PreExecutionFailure(
                        PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                        required_capability=capability,
                    ) from exc
                _verify_resolved_capability_identity(
                    resolved,
                    workflow_plugin_registration_id,
                    registration,
                    capability,
                )
            return

        if self._resolver_factory is not None:
            with self._sessions() as session, session.begin():
                resolver = self._resolver_factory(session)
                if type(resolver) is PluginResolver:
                    try:
                        resolved_map = resolver.resolve_all_exact(
                            registration.plugin_id,
                            registration.version,
                            required_capabilities,
                        )
                    except PluginManagementError as exc:
                        raise _PreExecutionFailure(
                            PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                            required_capability=_extract_failed_capability(
                                exc, required_capabilities
                            ),
                        ) from exc
                    for capability in required_capabilities:
                        _verify_resolved_capability_identity(
                            resolved_map[capability],
                            workflow_plugin_registration_id,
                            registration,
                            capability,
                        )
                else:
                    for capability in required_capabilities:
                        try:
                            resolved = resolver.resolve_exact(
                                ResolvePluginCapabilityCommand(
                                    plugin_id=registration.plugin_id,
                                    version=registration.version,
                                    required_capability=capability,
                                )
                            )
                        except PluginManagementError as exc:
                            raise _PreExecutionFailure(
                                PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                                required_capability=capability,
                            ) from exc
                        _verify_resolved_capability_identity(
                            resolved,
                            workflow_plugin_registration_id,
                            registration,
                            capability,
                        )
            return

        try:
            resolved_map = verify_plugin_capabilities_snapshot(
                registration,
                required_capabilities,
            )
        except PluginManagementError as exc:
            raise _PreExecutionFailure(
                PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
                required_capability=_extract_failed_capability(exc, required_capabilities),
            ) from exc
        for capability in required_capabilities:
            _verify_resolved_capability_identity(
                resolved_map[capability],
                workflow_plugin_registration_id,
                registration,
                capability,
            )


class WorkflowQueryService:
    def __init__(self, session: Session) -> None:
        self._session = session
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

    def list_workflows(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
        state: WorkflowState | None = None,
    ) -> tuple[WorkflowSnapshot, ...]:
        if type(limit) is not int or not (1 <= limit <= 1000):
            raise ValueError("limit must be an integer between 1 and 1000")
        if type(offset) is not int or not (0 <= offset <= 2_147_483_647):
            raise ValueError("offset must be an integer between 0 and 2147483647")
        if state is not None and not isinstance(state, WorkflowState):
            raise ValueError("state must be a WorkflowState instance")
        rows = self._repository.list_workflows(limit=limit, offset=offset, state=state)
        return tuple(_to_snapshot(row) for row in rows)

    def find_created_matching(
        self,
        *,
        source_dataset_version_id: uuid.UUID,
        evaluation_dataset_version_id: uuid.UUID,
        plugin_registration_id: uuid.UUID,
        quality_gate_policy_id: uuid.UUID,
        initiated_by: uuid.UUID,
    ) -> WorkflowSnapshot | None:
        workflow = self._repository.find_created_matching(
            source_dataset_version_id=source_dataset_version_id,
            evaluation_dataset_version_id=evaluation_dataset_version_id,
            plugin_registration_id=plugin_registration_id,
            quality_gate_policy_id=quality_gate_policy_id,
            initiated_by=initiated_by,
        )
        return None if workflow is None else _to_snapshot(workflow)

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

    def derive_current_stage(self, workflow_id: uuid.UUID) -> WorkflowStageView:
        workflow = self.require_workflow(workflow_id)

        if workflow.state is WorkflowState.CREATED:
            return WorkflowStageView(
                workflow_id=workflow.id,
                state=workflow.state,
                display_stage=WorkflowDisplayStage.PRE_EXECUTION,
            )
        if workflow.state is WorkflowState.WAITING_FOR_REVIEW:
            return WorkflowStageView(
                workflow_id=workflow.id,
                state=workflow.state,
                display_stage=WorkflowDisplayStage.WAITING_FOR_REVIEW,
            )
        if workflow.state in TERMINAL_STATES:
            return WorkflowStageView(
                workflow_id=workflow.id,
                state=workflow.state,
                display_stage=WorkflowDisplayStage.TERMINAL,
            )

        validation_result = self.find_validation_result_by_workflow(workflow_id)

        dataset_query = DatasetQueryService(self._session)
        prep_op = dataset_query.find_preprocessing_operation_by_workflow(workflow_id)
        prep_artifact = (
            dataset_query.find_prepared_data_artifact_by_operation(prep_op.id)
            if prep_op is not None
            else None
        )

        model_query = ModelLifecycleQueryService(self._session)
        training_run = model_query.find_training_run_by_workflow(workflow_id)
        model_version = (
            model_query.find_model_version_by_training_run(training_run.id)
            if training_run is not None
            else None
        )

        eval_query = EvaluationQueryService(self._session)
        eval_run = eval_query.find_evaluation_run_by_workflow(workflow_id)
        eval_result = (
            eval_query.find_evaluation_result_by_run(eval_run.id) if eval_run is not None else None
        )

        lifecycle_config: Any = None
        try:
            lifecycle_config = LifecycleConfig.model_validate(workflow.lifecycle_config)
        except (ValidationError, ValueError, TypeError):
            lifecycle_config = None

        display_stage = derive_stage_from_workflow_snapshots(
            workflow_id=workflow.id,
            state=workflow.state,
            lifecycle_config=lifecycle_config,
            validation_result=validation_result,
            preprocessing_operation=prep_op,
            prepared_data_artifact=prep_artifact,
            training_run=training_run,
            model_version=model_version,
            evaluation_run=eval_run,
            evaluation_result=eval_result,
        )

        return WorkflowStageView(
            workflow_id=workflow.id,
            state=workflow.state,
            display_stage=display_stage,
        )
