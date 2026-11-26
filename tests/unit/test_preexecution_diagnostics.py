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
    repository.get.return_value = workflow
    repository.get_for_update.return_value = workflow
    service._repository = repository
    dataset = Mock(spec=type(service._dataset_query))
    dataset.require_dataset_version.side_effect = lambda version_id: SimpleNamespace(id=version_id)
    service._dataset_query = dataset
    registration = SimpleNamespace(
        id=workflow.plugin_registration_id,
        plugin_id="synthetic-plugin",
        version="1.0.0",
        name="Synthetic Plugin",
        domain_type="synthetic",
        artifact_ref="python://ai_lifecycle_plugins.fake_demo:plugin",
        artifact_hash="sha256:" + "a" * 64,
        registration_metadata={},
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
        target_id = pins[0] if scenario == "source" else pins[1]

        def fail_target_dataset(version_id: uuid.UUID) -> SimpleNamespace:
            if version_id == target_id:
                raise error
            return SimpleNamespace(id=version_id)

        case.dataset.require_dataset_version.side_effect = fail_target_dataset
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
    assert case.session.flush.call_count == 2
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
    assert case.session.flush.call_count == 2
    case.session.commit.assert_not_called()
    with pytest.raises(InvalidWorkflowTransitionError):
        case.service.start_workflow(case.workflow.id, case.actor)
    assert case.session.flush.call_count == 2


def test_start_workflow_runs_phase_a_verification_before_get_for_update(
    case: SimpleNamespace,
) -> None:
    events: list[str] = []
    real_resolve = case.resolver.resolve_exact.side_effect

    def record_get(workflow_id: uuid.UUID) -> Workflow:
        events.append("get")
        return cast(Workflow, case.workflow)

    def record_lock(workflow_id: uuid.UUID) -> Workflow:
        events.append("get_for_update")
        return cast(Workflow, case.workflow)

    def record_resolve(command: SimpleNamespace) -> SimpleNamespace:
        events.append(f"resolve:{command.required_capability.value}")
        return cast(SimpleNamespace, real_resolve(command))

    case.repository.get.side_effect = record_get
    case.repository.get_for_update.side_effect = record_lock
    case.resolver.resolve_exact.side_effect = record_resolve

    snapshot = case.service.start_workflow(case.workflow.id, case.actor)

    assert snapshot.state is WorkflowState.IN_PROGRESS
    lock_idx = events.index("get_for_update")
    assert events[0] == "get"
    resolve_indices = [i for i, name in enumerate(events) if name.startswith("resolve:")]
    assert len(resolve_indices) == 3
    assert all(idx < lock_idx for idx in resolve_indices)


def test_start_workflow_concurrent_winner_raises_invalid_transition_after_phase_a_failure(
    case: SimpleNamespace,
) -> None:
    case.registration.status = SimpleNamespace(value="DISABLED")

    def simulate_winner_before_lock(workflow_id: uuid.UUID) -> Workflow:
        case.workflow.state = WorkflowState.IN_PROGRESS
        case.workflow.started_at = datetime.now(UTC)
        return cast(Workflow, case.workflow)

    case.repository.get_for_update.side_effect = simulate_winner_before_lock

    with pytest.raises(InvalidWorkflowTransitionError):
        case.service.start_workflow(case.workflow.id, case.actor)
    assert case.workflow.state is WorkflowState.IN_PROGRESS
    assert case.workflow.failure_reason is None
    case.session.flush.assert_not_called()


def test_start_workflow_phase_b_release_identity_drift_fails_context_mismatch(
    case: SimpleNamespace,
) -> None:
    drifted = SimpleNamespace(**vars(case.registration))
    drifted.artifact_hash = "sha256:" + "b" * 64
    case.plugin.require_registration.side_effect = [case.registration, drifted]

    snapshot = case.service.start_workflow(case.workflow.id, case.actor)

    assert snapshot.state is WorkflowState.FAILED
    assert snapshot.failure_reason is not None
    assert snapshot.failure_reason.code is PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH
    assert case.session.flush.call_count == 2
    added_events = [call.args[0] for call in case.session.add.call_args_list]
    assert any(
        getattr(item, "event_type", None) == "WORKFLOW_START_FAILED" for item in added_events
    )


def test_start_workflow_default_path_hashes_plugin_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
    from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
    from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot
    from ai_lifecycle_plugins.fake_demo import FakeDemoPlugin

    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER}))
    artifact_ref = "python://ai_lifecycle_plugins.fake_demo:plugin"
    meta = FakeDemoPlugin().metadata
    art_hash = LocalPluginArtifactHasher().hash_reference(artifact_ref)
    reg_id = uuid.uuid4()
    workflow = Workflow(
        id=uuid.uuid4(),
        source_dataset_version_id=uuid.uuid4(),
        evaluation_dataset_version_id=uuid.uuid4(),
        plugin_registration_id=reg_id,
        quality_gate_policy_id=uuid.uuid4(),
        lifecycle_config={
            "validation_config": {},
            "training_config": {},
            "evaluation_config": {},
            "preprocessing_config": {},
        },
        initiated_by=actor.actor_id,
        state=WorkflowState.CREATED,
        created_at=datetime.now(UTC),
        started_at=None,
        completed_at=None,
        failure_reason=None,
        metadata_={},
    )
    reg = PluginRegistrationSnapshot(
        id=reg_id,
        plugin_id=meta.plugin_id,
        version=meta.version,
        name=meta.name,
        domain_type=meta.domain_type,
        capabilities=meta.capabilities,
        artifact_ref=artifact_ref,
        artifact_hash=art_hash,
        registration_metadata={},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=datetime.now(UTC),
        registered_by=actor.actor_id,
    )
    session = Mock(spec=Session)
    service = WorkflowCommandService(session)
    repo = Mock(spec=type(service._repository))
    repo.get.return_value = workflow
    repo.get_for_update.return_value = workflow
    service._repository = repo
    ds = Mock(spec=type(service._dataset_query))
    ds.require_dataset_version.side_effect = lambda vid: SimpleNamespace(id=vid)
    service._dataset_query = ds
    plug = Mock(spec=type(service._plugin_query))
    plug.require_registration.return_value = reg
    service._plugin_query = plug
    pol = Mock(spec=type(service._policy_query))
    pol.require_active_policy.return_value = SimpleNamespace(id=workflow.quality_gate_policy_id)
    service._policy_query = pol

    hash_calls = 0
    real_hash = LocalPluginArtifactHasher.hash_reference

    def counted_hash(self: LocalPluginArtifactHasher, ref: str) -> str:
        nonlocal hash_calls
        hash_calls += 1
        return real_hash(self, ref)

    monkeypatch.setattr(LocalPluginArtifactHasher, "hash_reference", counted_hash)
    snapshot = service.start_workflow(workflow.id, actor)
    assert snapshot.state is WorkflowState.IN_PROGRESS
    assert hash_calls == 1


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


def _make_partial_fake_plugin(missing: PluginCapability) -> object:
    from ai_lifecycle_plugins.fake_demo import FakeDemoPlugin

    real = FakeDemoPlugin()
    omitted_method = {
        PluginCapability.VALIDATION: "validate",
        PluginCapability.PREPROCESSING: "preprocess",
        PluginCapability.TRAINING: "train",
        PluginCapability.EVALUATION: "evaluate",
        PluginCapability.QUALITY_GATE_POLICY: "get_policy",
    }[missing]
    attrs: dict[str, object] = {"metadata": property(lambda self: real.metadata)}
    for method_name in ("validate", "preprocess", "train", "evaluate", "get_policy"):
        if method_name != omitted_method:
            attrs[method_name] = getattr(FakeDemoPlugin, method_name)
    partial_cls = type(f"PartialFakePluginWithout{missing.value}", (), attrs)
    return partial_cls()


def _build_start_test_harness(
    *,
    preprocessing: bool = False,
    capabilities: frozenset[PluginCapability] | None = None,
) -> SimpleNamespace:
    from collections.abc import Iterator
    from contextlib import contextmanager

    from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
    from ai_lifecycle.plugin_management.models import (
        PluginRegistration,
        PluginStatus,
        PluginValidationStatus,
    )
    from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot
    from ai_lifecycle_plugins.fake_demo import FakeDemoPlugin

    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER}))
    artifact_ref = "python://ai_lifecycle_plugins.fake_demo:plugin"
    meta = FakeDemoPlugin().metadata
    art_hash = LocalPluginArtifactHasher().hash_reference(artifact_ref)
    reg_id = uuid.uuid4()
    config: dict[str, object] = {
        "validation_config": {},
        "training_config": {},
        "evaluation_config": {},
    }
    if preprocessing:
        config["preprocessing_config"] = {}
    workflow = Workflow(
        id=uuid.uuid4(),
        source_dataset_version_id=uuid.uuid4(),
        evaluation_dataset_version_id=uuid.uuid4(),
        plugin_registration_id=reg_id,
        quality_gate_policy_id=uuid.uuid4(),
        lifecycle_config=config,
        initiated_by=actor.actor_id,
        state=WorkflowState.CREATED,
        created_at=datetime.now(UTC),
        started_at=None,
        completed_at=None,
        failure_reason=None,
        metadata_={},
    )
    caps = meta.capabilities if capabilities is None else capabilities
    reg = PluginRegistrationSnapshot(
        id=reg_id,
        plugin_id=meta.plugin_id,
        version=meta.version,
        name=meta.name,
        domain_type=meta.domain_type,
        capabilities=caps,
        artifact_ref=artifact_ref,
        artifact_hash=art_hash,
        registration_metadata={},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=datetime.now(UTC),
        registered_by=actor.actor_id,
    )
    orm_reg = PluginRegistration(
        id=reg.id,
        plugin_id=reg.plugin_id,
        version=reg.version,
        name=reg.name,
        domain_type=reg.domain_type,
        capabilities=sorted(cap.value for cap in caps),
        artifact_ref=reg.artifact_ref,
        artifact_hash=reg.artifact_hash,
        registration_metadata={},
        validation_status=reg.validation_status,
        status=reg.status,
        registered_at=reg.registered_at,
        registered_by=reg.registered_by,
    )

    @contextmanager
    def fake_session_factory() -> Iterator[Session]:
        sess = Mock(spec=Session)

        @contextmanager
        def fake_begin() -> Iterator[None]:
            yield

        sess.begin.side_effect = fake_begin
        yield sess

    return SimpleNamespace(
        actor=actor,
        workflow=workflow,
        reg=reg,
        orm_reg=orm_reg,
        session_factory=fake_session_factory,
    )


@pytest.mark.parametrize(
    "missing",
    [
        PluginCapability.TRAINING,
        PluginCapability.EVALUATION,
        PluginCapability.PREPROCESSING,
    ],
)
@pytest.mark.parametrize(
    "runner_kind",
    [
        "command_default",
        "command_resolver",
        "coordinator_default",
        "coordinator_resolver",
    ],
)
def test_start_single_pass_attributes_exact_missing_capability_implementation_and_hashes_once(
    monkeypatch: pytest.MonkeyPatch,
    missing: PluginCapability,
    runner_kind: str,
) -> None:
    from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
    from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader
    from ai_lifecycle.workflow import service as workflow_service_module
    from ai_lifecycle.workflow.service import WorkflowStartCoordinator

    harness = _build_start_test_harness(preprocessing=(missing is PluginCapability.PREPROCESSING))
    partial_plugin = _make_partial_fake_plugin(missing)

    hash_calls = 0
    real_hash = LocalPluginArtifactHasher.hash_reference

    def counted_hash(self: LocalPluginArtifactHasher, ref: str) -> str:
        nonlocal hash_calls
        hash_calls += 1
        return real_hash(self, ref)

    monkeypatch.setattr(LocalPluginArtifactHasher, "hash_reference", counted_hash)
    monkeypatch.setattr(LocalPythonPluginLoader, "load", lambda self, ref: partial_plugin)

    if runner_kind.startswith("command_"):
        session = Mock(spec=Session)
        resolver: PluginResolver | None = None
        if runner_kind == "command_resolver":
            resolver = PluginResolver(session)
            resolver._repository = Mock(find_exact=Mock(return_value=harness.orm_reg))
        service = WorkflowCommandService(session, resolver=resolver)
        repo = Mock(spec=type(service._repository))
        repo.get.return_value = harness.workflow
        repo.get_for_update.return_value = harness.workflow
        service._repository = repo
        ds = Mock(spec=type(service._dataset_query))
        ds.require_dataset_version.side_effect = lambda vid: SimpleNamespace(id=vid)
        service._dataset_query = ds
        plug = Mock(spec=type(service._plugin_query))
        plug.require_registration.return_value = harness.reg
        service._plugin_query = plug
        pol = Mock(spec=type(service._policy_query))
        pol.require_active_policy.return_value = SimpleNamespace(
            id=harness.workflow.quality_gate_policy_id
        )
        service._policy_query = pol

        snapshot = service.start_workflow(harness.workflow.id, harness.actor)
    else:
        monkeypatch.setattr(
            workflow_service_module,
            "WorkflowRepository",
            lambda _s: SimpleNamespace(
                get=lambda _wid: harness.workflow,
                get_for_update=lambda _wid: harness.workflow,
            ),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "DatasetQueryService",
            lambda _s: SimpleNamespace(require_dataset_version=lambda vid: SimpleNamespace(id=vid)),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "PluginRegistryQueryService",
            lambda _s: SimpleNamespace(require_registration=lambda _pid: harness.reg),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "QualityGatePolicyQueryService",
            lambda _s: SimpleNamespace(
                require_active_policy=lambda _qid: SimpleNamespace(
                    id=harness.workflow.quality_gate_policy_id
                )
            ),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "AuditCommandService",
            lambda _s: SimpleNamespace(record_event=lambda _cmd: None),
        )

        def make_resolver(sess: Session) -> PluginResolver:
            res = PluginResolver(sess)
            res._repository = Mock(find_exact=Mock(return_value=harness.orm_reg))
            return res

        coordinator = WorkflowStartCoordinator(
            harness.session_factory,
            resolver_factory=make_resolver if runner_kind == "coordinator_resolver" else None,
        )
        snapshot = coordinator.start_workflow(harness.workflow.id, harness.actor)

    assert snapshot.state is WorkflowState.FAILED
    assert snapshot.failure_reason is not None
    assert snapshot.failure_reason.code is PreExecutionFailureCode.CAPABILITY_UNAVAILABLE
    assert snapshot.failure_reason.required_capability is missing
    assert hash_calls == 1


@pytest.mark.parametrize(
    "missing",
    [
        PluginCapability.TRAINING,
        PluginCapability.EVALUATION,
        PluginCapability.PREPROCESSING,
    ],
)
@pytest.mark.parametrize(
    "runner_kind",
    [
        "command_default",
        "command_resolver",
        "coordinator_default",
        "coordinator_resolver",
    ],
)
def test_start_single_pass_attributes_exact_undeclared_capability(
    monkeypatch: pytest.MonkeyPatch,
    missing: PluginCapability,
    runner_kind: str,
) -> None:
    from ai_lifecycle.workflow import service as workflow_service_module
    from ai_lifecycle.workflow.service import WorkflowStartCoordinator

    reduced_caps = frozenset(PluginCapability) - {missing}
    # For resolver paths, keep plugin_query full so DB context passes and resolve_all_exact
    # specifically raises PluginResolutionError(required_capability=missing).
    query_caps = frozenset(PluginCapability) if runner_kind.endswith("_resolver") else reduced_caps
    harness = _build_start_test_harness(
        preprocessing=(missing is PluginCapability.PREPROCESSING),
        capabilities=query_caps,
    )
    harness.orm_reg.capabilities = sorted(cap.value for cap in reduced_caps)

    if runner_kind.startswith("command_"):
        session = Mock(spec=Session)
        resolver: PluginResolver | None = None
        if runner_kind == "command_resolver":
            resolver = PluginResolver(session)
            resolver._repository = Mock(find_exact=Mock(return_value=harness.orm_reg))
        service = WorkflowCommandService(session, resolver=resolver)
        repo = Mock(spec=type(service._repository))
        repo.get.return_value = harness.workflow
        repo.get_for_update.return_value = harness.workflow
        service._repository = repo
        ds = Mock(spec=type(service._dataset_query))
        ds.require_dataset_version.side_effect = lambda vid: SimpleNamespace(id=vid)
        service._dataset_query = ds
        plug = Mock(spec=type(service._plugin_query))
        plug.require_registration.return_value = harness.reg
        service._plugin_query = plug
        pol = Mock(spec=type(service._policy_query))
        pol.require_active_policy.return_value = SimpleNamespace(
            id=harness.workflow.quality_gate_policy_id
        )
        service._policy_query = pol

        snapshot = service.start_workflow(harness.workflow.id, harness.actor)
    else:
        monkeypatch.setattr(
            workflow_service_module,
            "WorkflowRepository",
            lambda _s: SimpleNamespace(
                get=lambda _wid: harness.workflow,
                get_for_update=lambda _wid: harness.workflow,
            ),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "DatasetQueryService",
            lambda _s: SimpleNamespace(require_dataset_version=lambda vid: SimpleNamespace(id=vid)),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "PluginRegistryQueryService",
            lambda _s: SimpleNamespace(require_registration=lambda _pid: harness.reg),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "QualityGatePolicyQueryService",
            lambda _s: SimpleNamespace(
                require_active_policy=lambda _qid: SimpleNamespace(
                    id=harness.workflow.quality_gate_policy_id
                )
            ),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "AuditCommandService",
            lambda _s: SimpleNamespace(record_event=lambda _cmd: None),
        )

        def make_resolver(sess: Session) -> PluginResolver:
            res = PluginResolver(sess)
            res._repository = Mock(find_exact=Mock(return_value=harness.orm_reg))
            return res

        coordinator = WorkflowStartCoordinator(
            harness.session_factory,
            resolver_factory=make_resolver if runner_kind == "coordinator_resolver" else None,
        )
        snapshot = coordinator.start_workflow(harness.workflow.id, harness.actor)

    assert snapshot.state is WorkflowState.FAILED
    assert snapshot.failure_reason is not None
    assert snapshot.failure_reason.code is PreExecutionFailureCode.CAPABILITY_UNAVAILABLE
    assert snapshot.failure_reason.required_capability is missing


@pytest.mark.parametrize(
    ("drift_kind", "expected_code", "expected_cap"),
    [
        (
            "lifecycle_config_add_preprocessing",
            PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH,
            None,
        ),
        (
            "drop_required_training_capability",
            PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
            PluginCapability.TRAINING,
        ),
        (
            "drop_non_required_capability",
            PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH,
            None,
        ),
        ("pinned_source_dataset_id_drift", PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH, None),
        ("pinned_eval_dataset_id_drift", PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH, None),
        ("pinned_policy_id_drift", PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH, None),
    ],
)
@pytest.mark.parametrize("runner_kind", ["command", "coordinator"])
def test_start_phase_b_tx2_toctou_drift_fails_closed_without_rehashing_under_lock(
    monkeypatch: pytest.MonkeyPatch,
    drift_kind: str,
    expected_code: PreExecutionFailureCode,
    expected_cap: PluginCapability | None,
    runner_kind: str,
) -> None:
    from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
    from ai_lifecycle.workflow import service as workflow_service_module
    from ai_lifecycle.workflow.service import WorkflowStartCoordinator

    harness = _build_start_test_harness(preprocessing=False)
    current_reg = harness.reg

    hash_calls = 0
    in_lock = False
    hash_during_lock = False
    real_hash = LocalPluginArtifactHasher.hash_reference

    def counted_hash(self: LocalPluginArtifactHasher, ref: str) -> str:
        nonlocal hash_calls, hash_during_lock
        hash_calls += 1
        if in_lock:
            hash_during_lock = True
        return real_hash(self, ref)

    monkeypatch.setattr(LocalPluginArtifactHasher, "hash_reference", counted_hash)

    def apply_mid_flight_drift(_workflow_id: uuid.UUID) -> Workflow:
        nonlocal current_reg, in_lock
        in_lock = True
        if drift_kind == "lifecycle_config_add_preprocessing":
            harness.workflow.lifecycle_config["preprocessing_config"] = {}
        elif drift_kind == "drop_required_training_capability":
            current_reg = harness.reg.model_copy(
                update={
                    "capabilities": frozenset(harness.reg.capabilities)
                    - {PluginCapability.TRAINING}
                }
            )
        elif drift_kind == "drop_non_required_capability":
            current_reg = harness.reg.model_copy(
                update={
                    "capabilities": frozenset(harness.reg.capabilities)
                    - {PluginCapability.QUALITY_GATE_POLICY}
                }
            )
        elif drift_kind == "pinned_source_dataset_id_drift":
            harness.workflow.source_dataset_version_id = uuid.uuid4()
        elif drift_kind == "pinned_eval_dataset_id_drift":
            harness.workflow.evaluation_dataset_version_id = uuid.uuid4()
        elif drift_kind == "pinned_policy_id_drift":
            harness.workflow.quality_gate_policy_id = uuid.uuid4()
        return cast(Workflow, harness.workflow)

    if runner_kind == "command":
        session = Mock(spec=Session)
        service = WorkflowCommandService(session)
        repo = Mock(spec=type(service._repository))
        repo.get.return_value = harness.workflow
        repo.get_for_update.side_effect = apply_mid_flight_drift
        service._repository = repo
        ds = Mock(spec=type(service._dataset_query))
        ds.require_dataset_version.side_effect = lambda vid: SimpleNamespace(id=vid)
        service._dataset_query = ds
        plug = Mock(spec=type(service._plugin_query))
        plug.require_registration.side_effect = lambda _pid: current_reg
        service._plugin_query = plug
        pol = Mock(spec=type(service._policy_query))
        pol.require_active_policy.side_effect = lambda qid: SimpleNamespace(id=qid)
        service._policy_query = pol

        snapshot = service.start_workflow(harness.workflow.id, harness.actor)
    else:
        monkeypatch.setattr(
            workflow_service_module,
            "WorkflowRepository",
            lambda _s: SimpleNamespace(
                get=lambda _wid: harness.workflow,
                get_for_update=apply_mid_flight_drift,
            ),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "DatasetQueryService",
            lambda _s: SimpleNamespace(require_dataset_version=lambda vid: SimpleNamespace(id=vid)),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "PluginRegistryQueryService",
            lambda _s: SimpleNamespace(require_registration=lambda _pid: current_reg),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "QualityGatePolicyQueryService",
            lambda _s: SimpleNamespace(require_active_policy=lambda qid: SimpleNamespace(id=qid)),
        )
        monkeypatch.setattr(
            workflow_service_module,
            "AuditCommandService",
            lambda _s: SimpleNamespace(record_event=lambda _cmd: None),
        )

        coordinator = WorkflowStartCoordinator(harness.session_factory)
        snapshot = coordinator.start_workflow(harness.workflow.id, harness.actor)

    assert snapshot.state is WorkflowState.FAILED
    assert snapshot.failure_reason is not None
    assert snapshot.failure_reason.code is expected_code
    assert snapshot.failure_reason.required_capability is expected_cap
    assert hash_calls == 1
    assert not hash_during_lock
