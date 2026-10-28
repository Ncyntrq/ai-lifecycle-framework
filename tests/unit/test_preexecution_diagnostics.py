"""Exercise start_workflow without a database; flushed rows are in-memory only."""

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, AuthorizationError, Role
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.evaluation import (
    QualityGatePolicyDisabledError,
    QualityGatePolicyNotFoundError,
)
from ai_lifecycle.plugin_management.errors import (
    PluginArtifactLoadError,
    PluginRegistrationNotFoundError,
)
from ai_lifecycle.plugin_management.resolver import PluginResolver
from ai_lifecycle.workflow.errors import WorkflowOwnershipError
from ai_lifecycle.workflow.models import Workflow
from ai_lifecycle.workflow.schemas import PreExecutionFailureCode, WorkflowSnapshot
from ai_lifecycle.workflow.service import WorkflowCommandService, WorkflowQueryService
from ai_lifecycle.workflow.state import InvalidWorkflowTransitionError, WorkflowState

DIAGNOSTIC = "AUD03_SYNTHETIC password=synthetic-only C:/private/example/plugin.py"
SAFE_MESSAGES = {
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


@pytest.fixture
def case() -> SimpleNamespace:
    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER}))
    workflow = Workflow(
        id=uuid.uuid4(),
        source_dataset_version_id=uuid.uuid4(),
        evaluation_dataset_version_id=uuid.uuid4(),
        plugin_registration_id=uuid.uuid4(),
        quality_gate_policy_id=uuid.uuid4(),
        lifecycle_config={
            "validation_config": {},
            "training_config": {},
            "evaluation_config": {},
        },
        initiated_by=actor.actor_id,
        state=WorkflowState.CREATED,
        created_at=datetime.now(UTC),
        started_at=None,
        completed_at=None,
        failure_reason=None,
        metadata_={},
    )
    session = Mock(spec=Session)
    resolver = Mock(spec=PluginResolver)
    service = WorkflowCommandService(session, resolver)
    repository = Mock(spec=type(service._repository))
    repository.get_for_update.return_value = workflow
    service._repository = repository
    dataset = Mock(spec=type(service._dataset_query))
    dataset.require_dataset_version.side_effect = lambda version_id: SimpleNamespace(id=version_id)
    service._dataset_query = dataset
    registration = SimpleNamespace(
        id=workflow.plugin_registration_id,
        plugin_id="synthetic-plugin",
        version="1.0.0",
        validation_status=SimpleNamespace(value="VALID"),
        status=SimpleNamespace(value="ACTIVE"),
        capabilities=tuple(PluginCapability),
    )
    plugin = Mock(spec=type(service._plugin_query))
    plugin.require_registration.return_value = registration
    service._plugin_query = plugin
    policy = Mock(spec=type(service._policy_query))
    policy.require_active_policy.return_value = SimpleNamespace(id=workflow.quality_gate_policy_id)
    service._policy_query = policy
    resolver.resolve_exact.side_effect = lambda command: SimpleNamespace(
        plugin_registration_id=registration.id,
        plugin_id=command.plugin_id,
        version=command.version,
        capability_type=command.required_capability,
    )
    return SimpleNamespace(
        actor=actor,
        workflow=workflow,
        service=service,
        session=session,
        repository=repository,
        dataset=dataset,
        registration=registration,
        plugin=plugin,
        policy=policy,
        resolver=resolver,
    )


@pytest.mark.parametrize(
    "scenario,code,capability",
    [
        ("source", PreExecutionFailureCode.SOURCE_DATASET_UNAVAILABLE, None),
        ("evaluation", PreExecutionFailureCode.EVALUATION_DATASET_UNAVAILABLE, None),
        ("registration", PreExecutionFailureCode.PLUGIN_UNAVAILABLE, None),
        ("inactive", PreExecutionFailureCode.PLUGIN_UNAVAILABLE, None),
        ("invalid_registration", PreExecutionFailureCode.PLUGIN_UNAVAILABLE, None),
        ("capability", PreExecutionFailureCode.CAPABILITY_UNAVAILABLE, PluginCapability.VALIDATION),
        ("resolver", PreExecutionFailureCode.CAPABILITY_UNAVAILABLE, PluginCapability.VALIDATION),
        (
            "preprocessing",
            PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
            PluginCapability.PREPROCESSING,
        ),
        ("policy", PreExecutionFailureCode.POLICY_UNAVAILABLE, None),
        ("disabled_policy", PreExecutionFailureCode.POLICY_UNAVAILABLE, None),
        ("configuration", PreExecutionFailureCode.CONFIGURATION_INVALID, None),
        ("source_identity", PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH, None),
        ("registration_identity", PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH, None),
        ("policy_identity", PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH, None),
        ("resolved_identity", PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH, None),
        (
            "resolved_context",
            PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH,
            PluginCapability.VALIDATION,
        ),
    ],
)
def test_start_produces_safe_failure(
    case: SimpleNamespace,
    scenario: str,
    code: PreExecutionFailureCode,
    capability: PluginCapability | None,
) -> None:
    workflow = case.workflow
    pins = (
        workflow.source_dataset_version_id,
        workflow.evaluation_dataset_version_id,
        workflow.plugin_registration_id,
        workflow.quality_gate_policy_id,
    )
    error: Exception
    if scenario in {"source", "evaluation"}:
        error = DatasetVersionNotFoundError(workflow.source_dataset_version_id)
        error.args = (DIAGNOSTIC,)
        case.dataset.require_dataset_version.side_effect = (
            [error] if scenario == "source" else [SimpleNamespace(id=pins[0]), error]
        )
    elif scenario == "registration":
        error = PluginRegistrationNotFoundError(workflow.plugin_registration_id)
        error.args = (DIAGNOSTIC,)
        case.plugin.require_registration.side_effect = error
    elif scenario == "inactive":
        case.registration.status = SimpleNamespace(value="DISABLED")
    elif scenario == "invalid_registration":
        case.registration.validation_status = SimpleNamespace(value="INVALID")
    elif scenario == "capability":
        case.registration.capabilities = ()
    elif scenario in {"resolver", "preprocessing"}:
        error = PluginArtifactLoadError("synthetic.module:plugin", DIAGNOSTIC)
        if scenario == "preprocessing":
            workflow.lifecycle_config["preprocessing_config"] = {}
            resolve = case.resolver.resolve_exact.side_effect

            def resolve_or_fail(command: SimpleNamespace) -> SimpleNamespace:
                if command.required_capability is PluginCapability.PREPROCESSING:
                    raise error
                return cast(SimpleNamespace, resolve(command))

            case.resolver.resolve_exact.side_effect = resolve_or_fail
        else:
            case.resolver.resolve_exact.side_effect = error
    elif scenario in {"policy", "disabled_policy"}:
        error_type = (
            QualityGatePolicyNotFoundError
            if scenario == "policy"
            else QualityGatePolicyDisabledError
        )
        error = error_type(workflow.quality_gate_policy_id)
        error.args = (DIAGNOSTIC,)
        case.policy.require_active_policy.side_effect = error
    elif scenario == "configuration":
        workflow.lifecycle_config["training_config"] = DIAGNOSTIC
    elif scenario == "source_identity":
        case.dataset.require_dataset_version.side_effect = lambda _: SimpleNamespace(
            id=uuid.uuid4()
        )
    elif scenario == "registration_identity":
        case.registration.id = uuid.uuid4()
    elif scenario == "policy_identity":
        case.policy.require_active_policy.return_value.id = uuid.uuid4()
    elif scenario in {"resolved_identity", "resolved_context"}:
        resolved = case.resolver.resolve_exact.side_effect(
            SimpleNamespace(
                plugin_id=case.registration.plugin_id,
                version=case.registration.version,
                required_capability=PluginCapability.VALIDATION,
            )
        )
        if scenario == "resolved_identity":
            resolved.plugin_registration_id = uuid.uuid4()
        else:
            resolved.version = DIAGNOSTIC
        case.resolver.resolve_exact.side_effect = None
        case.resolver.resolve_exact.return_value = resolved

    snapshot = case.service.start_workflow(workflow.id, case.actor)

    assert snapshot.state is WorkflowState.FAILED
    assert snapshot.started_at is None and snapshot.completed_at is not None
    assert snapshot.failure_reason is not None
    assert snapshot.failure_reason.code is code
    assert snapshot.failure_reason.stage == "PRE_EXECUTION"
    assert snapshot.failure_reason.required_capability is capability
    assert snapshot.failure_reason.message == SAFE_MESSAGES[code]
    assert workflow.failure_reason == snapshot.failure_reason.model_dump(mode="json")
    for marker in ("AUD03_SYNTHETIC", "password=", "C:/private", "input_value=", "input_type="):
        assert marker not in workflow.failure_reason["message"]
    assert pins == (
        workflow.source_dataset_version_id,
        workflow.evaluation_dataset_version_id,
        workflow.plugin_registration_id,
        workflow.quality_gate_policy_id,
    )
    case.session.flush.assert_called_once_with()
    case.session.commit.assert_not_called()
    case.session.rollback.assert_not_called()
    if scenario == "configuration":
        assert snapshot.lifecycle_config["training_config"] == DIAGNOSTIC


@pytest.mark.parametrize("unauthorized", ["role", "owner"])
def test_unauthorized_start_precedes_diagnostic_mutation(
    case: SimpleNamespace,
    unauthorized: str,
) -> None:
    case.resolver.resolve_exact.side_effect = PluginArtifactLoadError("synthetic", DIAGNOSTIC)
    actor = (
        ActorContext(case.actor.actor_id, frozenset({Role.ADMIN}))
        if unauthorized == "role"
        else ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER}))
    )
    with pytest.raises(AuthorizationError if unauthorized == "role" else WorkflowOwnershipError):
        case.service.start_workflow(case.workflow.id, actor)
    if unauthorized == "role":
        case.repository.get_for_update.assert_not_called()
    case.dataset.require_dataset_version.assert_not_called()
    case.resolver.resolve_exact.assert_not_called()
    assert case.workflow.state is WorkflowState.CREATED
    assert case.workflow.failure_reason is None and case.workflow.completed_at is None
    case.session.flush.assert_not_called()


@pytest.mark.parametrize("boundary", ["dataset", "plugin", "policy", "resolver", "flush"])
@pytest.mark.parametrize(
    "error_type", [SQLAlchemyError, RuntimeError, KeyboardInterrupt, SystemExit]
)
def test_unexpected_errors_propagate(
    case: SimpleNamespace,
    boundary: str,
    error_type: type[BaseException],
) -> None:
    error = error_type("synthetic infrastructure failure")
    adapter = {
        "dataset": case.dataset.require_dataset_version,
        "plugin": case.plugin.require_registration,
        "policy": case.policy.require_active_policy,
        "resolver": case.resolver.resolve_exact,
        "flush": case.session.flush,
    }[boundary]
    adapter.side_effect = error
    if boundary == "flush":
        case.resolver.resolve_exact.side_effect = PluginArtifactLoadError("synthetic", DIAGNOSTIC)
    with pytest.raises(error_type) as caught:
        case.service.start_workflow(case.workflow.id, case.actor)
    assert caught.value is error
    if boundary != "flush":
        assert case.workflow.state is WorkflowState.CREATED
        assert case.workflow.failure_reason is None
        case.session.flush.assert_not_called()
    # A flush error can leave mutated Python attributes; the caller must recover its transaction.
    case.session.commit.assert_not_called()
    case.session.rollback.assert_not_called()


def test_success_and_repeated_start_keep_existing_guards(case: SimpleNamespace) -> None:
    snapshot = case.service.start_workflow(case.workflow.id, case.actor)
    assert snapshot.state is WorkflowState.IN_PROGRESS
    assert snapshot.started_at is not None
    assert snapshot.completed_at is None and snapshot.failure_reason is None
    case.session.flush.assert_called_once_with()
    case.session.commit.assert_not_called()
    with pytest.raises(InvalidWorkflowTransitionError):
        case.service.start_workflow(case.workflow.id, case.actor)
    case.session.flush.assert_called_once_with()


def test_historical_arbitrary_message_remains_readable(case: SimpleNamespace) -> None:
    case.workflow.state = WorkflowState.FAILED
    case.workflow.completed_at = datetime.now(UTC)
    case.workflow.failure_reason = {
        "code": "CONFIGURATION_INVALID",
        "stage": "PRE_EXECUTION",
        "message": DIAGNOSTIC,
        "required_capability": None,
    }
    query = WorkflowQueryService(case.session)
    repository = Mock(spec=type(query._repository))
    repository.get.return_value = case.workflow
    query._repository = repository
    snapshot = query.require_workflow(case.workflow.id)
    assert snapshot.failure_reason is not None
    assert snapshot.failure_reason.message == DIAGNOSTIC
    assert (
        WorkflowSnapshot.model_validate(snapshot.model_dump()).failure_reason
        == snapshot.failure_reason
    )
    assert case.workflow.failure_reason["message"] == DIAGNOSTIC
    case.session.flush.assert_not_called()
