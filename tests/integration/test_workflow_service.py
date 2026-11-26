import time
import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from threading import Event
from typing import Any, NoReturn, cast

import pytest
from database_target_guard import get_test_engine as get_engine
from pydantic import ValidationError
from sqlalchemy import delete, inspect, select, text
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.common.authorization import ActorContext, AuthorizationError, Role
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.models import Dataset, DatasetVersion
from ai_lifecycle.dataset.schemas import CreateDatasetVersionCommand, RegisterDatasetCommand
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService
from ai_lifecycle.domain_contract import (
    ComparisonOperator,
    PluginCapability,
    PluginMetadata,
    QualityGateCondition,
)
from ai_lifecycle.evaluation import (
    QualityGatePolicyCommandService,
    QualityGatePolicyNotFoundError,
    QualityGatePolicyQueryService,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.models import QualityGatePolicy
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.errors import (
    PluginRegistrationNotFoundError,
    PluginResolutionError,
)
from ai_lifecycle.plugin_management.models import (
    PluginRegistration,
    PluginStatus,
    PluginValidationStatus,
)
from ai_lifecycle.plugin_management.resolver import PluginResolver
from ai_lifecycle.plugin_management.schemas import (
    RegisterPluginCommand,
    ResolvedCapability,
    ResolvePluginCapabilityCommand,
)
from ai_lifecycle.plugin_management.service import (
    PluginRegistryCommandService,
    PluginRegistryQueryService,
)
from ai_lifecycle.workflow import (
    CreateWorkflowCommand,
    InvalidWorkflowTransitionError,
    LifecycleConfig,
    PreExecutionFailureCode,
    WorkflowCommandService,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
    WorkflowQueryService,
    WorkflowSnapshot,
    WorkflowState,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle_plugins.fake_demo import FakeDemoPlugin


@dataclass(frozen=True)
class WorkflowCase:
    actor: ActorContext
    command: CreateWorkflowCommand
    dataset_id: uuid.UUID


def prepare_case(session: Session, *, preprocessing: bool = False) -> WorkflowCase:
    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER, Role.ADMIN}))
    datasets = DatasetCommandService(session)
    dataset = datasets.register_dataset(
        RegisterDatasetCommand(name="workflow-test", description=""), actor
    )
    source = datasets.create_dataset_version(
        CreateDatasetVersionCommand(
            dataset_id=dataset.id, manifest_ref="fake://train", content_identity="sha256:train"
        ),
        actor,
    )
    evaluation = datasets.create_dataset_version(
        CreateDatasetVersionCommand(
            dataset_id=dataset.id, manifest_ref="fake://test", content_identity="sha256:test"
        ),
        actor,
    )
    metadata = FakeDemoPlugin().metadata
    artifact_ref = "python://ai_lifecycle_plugins.fake_demo:plugin"
    registration = PluginRegistryCommandService(session).register_plugin(
        RegisterPluginCommand(
            plugin_id=metadata.plugin_id,
            version=metadata.version,
            name=metadata.name,
            domain_type=metadata.domain_type,
            capabilities=metadata.capabilities,
            artifact_ref=artifact_ref,
            artifact_hash=LocalPluginArtifactHasher().hash_reference(artifact_ref),
        ),
        actor,
    )
    policy = QualityGatePolicyCommandService(session).register_policy(
        RegisterQualityGatePolicyCommand(
            policy_key="workflow-test",
            version="1.0",
            conditions=(
                QualityGateCondition(
                    metric="accuracy", operator=ComparisonOperator.EQUAL, threshold=0.9
                ),
            ),
        ),
        actor,
    )
    return WorkflowCase(
        actor,
        CreateWorkflowCommand(
            source_dataset_version_id=source.id,
            evaluation_dataset_version_id=evaluation.id,
            plugin_registration_id=registration.id,
            quality_gate_policy_id=policy.id,
            lifecycle_config=LifecycleConfig(
                validation_config={},
                training_config={"epochs": 1},
                evaluation_config={},
                preprocessing_config={} if preprocessing else None,
            ),
            metadata={"tags": ["workflow"]},
        ),
        dataset.id,
    )


@pytest.fixture
def case(db_session: Session) -> WorkflowCase:
    return prepare_case(db_session)


@pytest.fixture
def committed_case(db_session: Session) -> Iterator[tuple[WorkflowCase, WorkflowSnapshot]]:
    prepared = prepare_case(db_session)
    workflow = WorkflowCommandService(db_session).create_workflow(prepared.command, prepared.actor)
    db_session.commit()
    try:
        yield prepared, workflow
    finally:
        db_session.rollback()
        with Session(get_engine()) as cleanup, cleanup.begin():
            cleanup.execute(
                delete(AuditEvent).where(
                    AuditEvent.target_id.in_(
                        [
                            workflow.id,
                            prepared.dataset_id,
                            prepared.command.quality_gate_policy_id,
                            prepared.command.plugin_registration_id,
                        ]
                    )
                    | (AuditEvent.details.op("->>")("workflow_id") == str(workflow.id))
                    | (AuditEvent.details.op("->>")("dataset_id") == str(prepared.dataset_id))
                )
            )
            cleanup.execute(delete(Workflow).where(Workflow.id == workflow.id))
            cleanup.execute(
                delete(QualityGatePolicy).where(
                    QualityGatePolicy.id == prepared.command.quality_gate_policy_id
                )
            )
            cleanup.execute(
                delete(PluginRegistration).where(
                    PluginRegistration.id == prepared.command.plugin_registration_id
                )
            )
            cleanup.execute(
                delete(DatasetVersion).where(DatasetVersion.dataset_id == prepared.dataset_id)
            )
            cleanup.execute(delete(Dataset).where(Dataset.id == prepared.dataset_id))


class RecordingResolver(PluginResolver):
    def __init__(self, session: Session) -> None:
        super().__init__(session)
        self.calls: list[ResolvePluginCapabilityCommand] = []

    def resolve_exact(self, command: ResolvePluginCapabilityCommand) -> ResolvedCapability:
        self.calls.append(command)
        return super().resolve_exact(command)


@pytest.mark.parametrize("same_dataset", [False, True])
def test_created_context_and_successful_exact_start(
    db_session: Session,
    case: WorkflowCase,
    same_dataset: bool,
) -> None:
    command = case.command
    if same_dataset:
        command = command.model_copy(
            update={"evaluation_dataset_version_id": command.source_dataset_version_id}
        )
    resolver = RecordingResolver(db_session)
    service = WorkflowCommandService(db_session, resolver)
    created = service.create_workflow(command, case.actor)
    query = WorkflowQueryService(db_session)
    assert created.state is WorkflowState.CREATED
    assert created.source_dataset_version_id == command.source_dataset_version_id
    assert created.evaluation_dataset_version_id == command.evaluation_dataset_version_id
    assert created.initiated_by == case.actor.actor_id
    assert created.started_at is None and created.completed_at is None
    assert created.failure_reason is None
    assert created.created_at.tzinfo is not None
    assert not resolver.calls
    assert query.require_workflow(created.id) == created
    assert created.plugin_registration_id == command.plugin_registration_id
    assert created.quality_gate_policy_id == command.quality_gate_policy_id
    with pytest.raises(ValidationError, match="frozen"):
        created.source_dataset_version_id = uuid.uuid4()
    with pytest.raises(TypeError):
        cast(dict[str, Any], created.lifecycle_config)["training_config"]["epochs"] = 2
    with pytest.raises(TypeError):
        created.metadata["tags"][0] = "changed"

    started = service.start_workflow(created.id, case.actor)
    assert started.state is WorkflowState.IN_PROGRESS
    assert started.started_at is not None and started.started_at.tzinfo is not None
    assert started.completed_at is None and started.failure_reason is None
    assert started.model_dump(exclude={"state", "started_at"}) == created.model_dump(
        exclude={"state", "started_at"}
    )
    assert query.require_workflow(created.id) == started
    assert [call.required_capability for call in resolver.calls] == list(
        command.lifecycle_config.required_capabilities
    )
    assert all(call.plugin_id == "fake-demo" and call.version == "1.0.0" for call in resolver.calls)


def test_second_workflow_is_an_independent_attempt(db_session: Session, case: WorkflowCase) -> None:
    service = WorkflowCommandService(db_session)
    first = service.create_workflow(case.command, case.actor)
    second = service.create_workflow(case.command, case.actor)
    assert first.id != second.id
    service.start_workflow(first.id, case.actor)
    assert (
        WorkflowQueryService(db_session).require_workflow(second.id).state is WorkflowState.CREATED
    )


@pytest.mark.parametrize(
    ("field", "error"),
    [
        ("source_dataset_version_id", DatasetVersionNotFoundError),
        ("evaluation_dataset_version_id", DatasetVersionNotFoundError),
        ("plugin_registration_id", PluginRegistrationNotFoundError),
        ("quality_gate_policy_id", QualityGatePolicyNotFoundError),
    ],
)
def test_create_rejects_missing_foreign_key_references(
    db_session: Session,
    case: WorkflowCase,
    field: str,
    error: type[Exception],
) -> None:
    command = case.command.model_copy(update={field: uuid.uuid4()})
    with pytest.raises(error):
        WorkflowCommandService(db_session).create_workflow(command, case.actor)
    assert db_session.scalar(select(Workflow.id)) is None


@pytest.mark.parametrize("role", [Role.REVIEWER, Role.ADMIN])
def test_unauthorized_create_and_start_do_not_mutate(
    db_session: Session,
    case: WorkflowCase,
    role: Role,
) -> None:
    service = WorkflowCommandService(db_session)
    unauthorized = ActorContext(case.actor.actor_id, frozenset({role}))
    with pytest.raises(AuthorizationError):
        service.create_workflow(case.command, unauthorized)
    created = service.create_workflow(case.command, case.actor)
    QualityGatePolicyCommandService(db_session).disable_policy(
        case.command.quality_gate_policy_id, case.actor
    )
    with pytest.raises(AuthorizationError):
        service.start_workflow(created.id, unauthorized)
    assert WorkflowQueryService(db_session).require_workflow(created.id) == created


def test_other_engineer_cannot_start_or_fail_attempt(
    db_session: Session, case: WorkflowCase
) -> None:
    service = WorkflowCommandService(db_session)
    created = service.create_workflow(case.command, case.actor)
    QualityGatePolicyCommandService(db_session).disable_policy(
        case.command.quality_gate_policy_id, case.actor
    )
    other = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER}))
    with pytest.raises(WorkflowOwnershipError):
        service.start_workflow(created.id, other)
    assert WorkflowQueryService(db_session).require_workflow(created.id) == created


@pytest.mark.parametrize(
    ("role", "code"),
    [
        ("source", PreExecutionFailureCode.SOURCE_DATASET_UNAVAILABLE),
        ("evaluation", PreExecutionFailureCode.EVALUATION_DATASET_UNAVAILABLE),
    ],
)
def test_start_fails_when_exact_dataset_becomes_unavailable(
    db_session: Session,
    case: WorkflowCase,
    monkeypatch: pytest.MonkeyPatch,
    role: str,
    code: PreExecutionFailureCode,
) -> None:
    service = WorkflowCommandService(db_session)
    created = service.create_workflow(case.command, case.actor)
    unavailable_id = (
        case.command.source_dataset_version_id
        if role == "source"
        else case.command.evaluation_dataset_version_id
    )
    require = DatasetQueryService.require_dataset_version

    def unavailable(query: DatasetQueryService, version_id: uuid.UUID) -> Any:
        if version_id == unavailable_id:
            raise DatasetVersionNotFoundError(version_id)
        return require(query, version_id)

    # FKs prohibit ordinary deletion; simulate unavailability at the public service boundary.
    monkeypatch.setattr(DatasetQueryService, "require_dataset_version", unavailable)
    failed = service.start_workflow(created.id, case.actor)
    assert_failed_start(failed, code)
    assert WorkflowQueryService(db_session).require_workflow(created.id) == failed


def assert_failed_start(snapshot: WorkflowSnapshot, code: PreExecutionFailureCode) -> None:
    assert snapshot.state is WorkflowState.FAILED
    assert snapshot.started_at is None
    assert snapshot.completed_at is not None and snapshot.completed_at.tzinfo is not None
    assert snapshot.failure_reason is not None
    assert snapshot.failure_reason.code is code
    assert snapshot.failure_reason.stage == "PRE_EXECUTION"
    assert snapshot.failure_reason.message


@pytest.mark.parametrize("dependency", ["plugin", "policy"])
def test_start_fails_when_pinned_plugin_or_policy_is_unavailable(
    db_session: Session,
    case: WorkflowCase,
    monkeypatch: pytest.MonkeyPatch,
    dependency: str,
) -> None:
    service = WorkflowCommandService(db_session)
    created = service.create_workflow(case.command, case.actor)

    def unavailable_plugin(
        query: PluginRegistryQueryService, registration_id: uuid.UUID
    ) -> NoReturn:
        raise PluginRegistrationNotFoundError(registration_id)

    def unavailable_policy(query: QualityGatePolicyQueryService, policy_id: uuid.UUID) -> NoReturn:
        raise QualityGatePolicyNotFoundError(policy_id)

    if dependency == "plugin":
        monkeypatch.setattr(PluginRegistryQueryService, "require_registration", unavailable_plugin)
        code = PreExecutionFailureCode.PLUGIN_UNAVAILABLE
    else:
        monkeypatch.setattr(
            QualityGatePolicyQueryService, "require_active_policy", unavailable_policy
        )
        code = PreExecutionFailureCode.POLICY_UNAVAILABLE
    assert_failed_start(service.start_workflow(created.id, case.actor), code)


@pytest.mark.parametrize(
    ("status", "validation"),
    [
        (PluginStatus.DISABLED, PluginValidationStatus.VALID),
        (PluginStatus.INVALID, PluginValidationStatus.VALID),
        (PluginStatus.ACTIVE, PluginValidationStatus.INVALID),
    ],
)
def test_disabled_or_invalid_plugin_cannot_start(
    db_session: Session,
    case: WorkflowCase,
    status: PluginStatus,
    validation: PluginValidationStatus,
) -> None:
    service = WorkflowCommandService(db_session)
    created = service.create_workflow(case.command, case.actor)
    registration = db_session.get(PluginRegistration, case.command.plugin_registration_id)
    assert registration is not None
    registration.status = status
    registration.validation_status = validation
    db_session.flush()
    assert_failed_start(
        service.start_workflow(created.id, case.actor), PreExecutionFailureCode.PLUGIN_UNAVAILABLE
    )


def declare_capabilities(
    monkeypatch: pytest.MonkeyPatch, capabilities: frozenset[PluginCapability]
) -> None:
    original = FakeDemoPlugin().metadata

    def metadata(plugin: FakeDemoPlugin) -> PluginMetadata:
        return original.model_copy(update={"capabilities": capabilities})

    monkeypatch.setattr(FakeDemoPlugin, "metadata", property(metadata))


@pytest.mark.parametrize(
    "missing", [PluginCapability.VALIDATION, PluginCapability.TRAINING, PluginCapability.EVALUATION]
)
def test_missing_required_capability_prevents_start(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    missing: PluginCapability,
) -> None:
    declare_capabilities(monkeypatch, frozenset(PluginCapability) - {missing})
    case = prepare_case(db_session)
    service = WorkflowCommandService(db_session)
    created = service.create_workflow(case.command, case.actor)
    failed = service.start_workflow(created.id, case.actor)
    assert_failed_start(failed, PreExecutionFailureCode.CAPABILITY_UNAVAILABLE)
    assert (
        failed.failure_reason is not None and failed.failure_reason.required_capability is missing
    )


@pytest.mark.parametrize("enabled", [False, True])
def test_preprocessing_and_policy_provider_capabilities_are_optional_when_unused(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    enabled: bool,
) -> None:
    declare_capabilities(
        monkeypatch,
        frozenset(
            {PluginCapability.VALIDATION, PluginCapability.TRAINING, PluginCapability.EVALUATION}
        ),
    )
    case = prepare_case(db_session, preprocessing=enabled)
    service = WorkflowCommandService(db_session)
    created = service.create_workflow(case.command, case.actor)
    started = service.start_workflow(created.id, case.actor)
    if enabled:
        assert_failed_start(started, PreExecutionFailureCode.CAPABILITY_UNAVAILABLE)
        assert started.failure_reason is not None
        assert started.failure_reason.required_capability is PluginCapability.PREPROCESSING
    else:
        assert started.state is WorkflowState.IN_PROGRESS


def test_disabled_policy_prevents_start(db_session: Session, case: WorkflowCase) -> None:
    service = WorkflowCommandService(db_session)
    created = service.create_workflow(case.command, case.actor)
    QualityGatePolicyCommandService(db_session).disable_policy(
        case.command.quality_gate_policy_id, case.actor
    )
    assert_failed_start(
        service.start_workflow(created.id, case.actor), PreExecutionFailureCode.POLICY_UNAVAILABLE
    )


@pytest.mark.parametrize(
    "configuration",
    [
        {},
        {"training_config": []},
        {
            "validation_config": {},
            "training_config": {},
            "evaluation_config": {},
            "preprocessing_config": True,
        },
        [],
        "malformed",
        None,
    ],
)
def test_service_revalidates_copied_commands_and_persisted_configuration(
    db_session: Session,
    case: WorkflowCase,
    configuration: Any,
) -> None:
    service = WorkflowCommandService(db_session)
    with pytest.raises(ValidationError):
        service.create_workflow(
            case.command.model_copy(update={"lifecycle_config": configuration}), case.actor
        )
    assert db_session.scalar(select(Workflow.id)) is None
    created = service.create_workflow(case.command, case.actor)
    workflow = db_session.get(Workflow, created.id)
    assert workflow is not None
    workflow.lifecycle_config = configuration
    db_session.flush()
    failed = service.start_workflow(created.id, case.actor)
    assert_failed_start(failed, PreExecutionFailureCode.CONFIGURATION_INVALID)
    assert failed.model_dump(mode="json")["lifecycle_config"] == configuration
    assert WorkflowQueryService(db_session).require_workflow(created.id) == failed


@pytest.mark.parametrize("mismatch", ["plugin_registration_id", "version", "capability_type"])
def test_resolver_cannot_substitute_pinned_identity(
    db_session: Session,
    case: WorkflowCase,
    mismatch: str,
) -> None:
    class WrongIdentityResolver(RecordingResolver):
        def resolve_exact(self, command: ResolvePluginCapabilityCommand) -> ResolvedCapability:
            resolved = super().resolve_exact(command)
            replacement: Any = (
                uuid.uuid4()
                if mismatch == "plugin_registration_id"
                else "9.9.9"
                if mismatch == "version"
                else PluginCapability.EVALUATION
            )
            return resolved.model_copy(update={mismatch: replacement})

    service = WorkflowCommandService(db_session, WrongIdentityResolver(db_session))
    created = service.create_workflow(case.command, case.actor)
    assert_failed_start(
        service.start_workflow(created.id, case.actor),
        PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH,
    )


def test_artifact_integrity_is_rechecked_without_invoking_plugin(
    db_session: Session, case: WorkflowCase
) -> None:
    service = WorkflowCommandService(db_session)
    created = service.create_workflow(case.command, case.actor)
    registration = db_session.get(PluginRegistration, case.command.plugin_registration_id)
    assert registration is not None
    registration.artifact_hash = "sha256:" + "0" * 64
    db_session.flush()
    assert_failed_start(
        service.start_workflow(created.id, case.actor),
        PreExecutionFailureCode.CAPABILITY_UNAVAILABLE,
    )


def test_repeated_start_and_failed_terminal_attempt_cannot_reopen(
    db_session: Session, case: WorkflowCase
) -> None:
    service = WorkflowCommandService(db_session)
    first = service.create_workflow(case.command, case.actor)
    started = service.start_workflow(first.id, case.actor)
    with pytest.raises(InvalidWorkflowTransitionError):
        service.start_workflow(first.id, case.actor)
    assert WorkflowQueryService(db_session).require_workflow(first.id) == started
    second = service.create_workflow(case.command, case.actor)
    QualityGatePolicyCommandService(db_session).disable_policy(
        case.command.quality_gate_policy_id, case.actor
    )
    failed = service.start_workflow(second.id, case.actor)
    with pytest.raises(InvalidWorkflowTransitionError):
        service.start_workflow(second.id, case.actor)
    assert WorkflowQueryService(db_session).require_workflow(second.id) == failed


def test_missing_workflow_queries_and_start(db_session: Session) -> None:
    workflow_id = uuid.uuid4()
    query = WorkflowQueryService(db_session)
    assert query.get_workflow(workflow_id) is None
    with pytest.raises(WorkflowNotFoundError):
        query.require_workflow(workflow_id)
    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER}))
    with pytest.raises(WorkflowNotFoundError):
        WorkflowCommandService(db_session).start_workflow(workflow_id, actor)


def test_create_and_start_never_invoke_capabilities_or_create_downstream_records(
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Checkpoint 4.1B must not invoke domain capability methods")

    for method in ["validate", "preprocess", "train", "evaluate", "get_policy"]:
        monkeypatch.setattr(FakeDemoPlugin, method, forbidden)
    case = prepare_case(db_session, preprocessing=True)
    resolver = RecordingResolver(db_session)
    service = WorkflowCommandService(db_session, resolver)
    created = service.create_workflow(case.command, case.actor)
    started = service.start_workflow(created.id, case.actor)
    assert started.state is WorkflowState.IN_PROGRESS
    assert len(resolver.calls) == 4
    assert db_session.scalar(select(Workflow.id)) == created.id
    assert db_session.scalar(select(ValidationResult.id)) is None
    assert "workflows" in inspect(db_session.connection()).get_table_names()


def test_caller_can_rollback_uncommitted_creation(db_session: Session, case: WorkflowCase) -> None:
    created = WorkflowCommandService(db_session).create_workflow(case.command, case.actor)
    with Session(get_engine()) as observer:
        assert WorkflowQueryService(observer).get_workflow(created.id) is None
    db_session.rollback()
    assert WorkflowQueryService(db_session).get_workflow(created.id) is None


@pytest.mark.parametrize("commit", [False, True])
@pytest.mark.parametrize("failure", [False, True])
def test_caller_controls_start_outcome_commit_and_rollback(
    db_session: Session,
    committed_case: tuple[WorkflowCase, WorkflowSnapshot],
    commit: bool,
    failure: bool,
) -> None:
    case, created = committed_case
    if failure:
        QualityGatePolicyCommandService(db_session).disable_policy(
            case.command.quality_gate_policy_id, case.actor
        )
    result = WorkflowCommandService(db_session).start_workflow(created.id, case.actor)
    assert result.state is (WorkflowState.FAILED if failure else WorkflowState.IN_PROGRESS)
    with Session(get_engine()) as observer:
        assert WorkflowQueryService(observer).require_workflow(created.id) == created
    if commit:
        db_session.commit()
    else:
        db_session.rollback()
    with Session(get_engine()) as observer:
        assert WorkflowQueryService(observer).require_workflow(created.id) == (
            result if commit else created
        )


def test_unexpected_database_error_propagates_without_fabricating_failed_state(
    db_session: Session,
    committed_case: tuple[WorkflowCase, WorkflowSnapshot],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case, created = committed_case

    def database_failure(query: DatasetQueryService, version_id: uuid.UUID) -> NoReturn:
        raise OperationalError("SELECT", None, RuntimeError("database unavailable"))

    monkeypatch.setattr(DatasetQueryService, "require_dataset_version", database_failure)
    with pytest.raises(OperationalError):
        WorkflowCommandService(db_session).start_workflow(created.id, case.actor)
    db_session.rollback()
    assert WorkflowQueryService(db_session).require_workflow(created.id) == created


def test_final_flush_failure_leaves_recovery_to_caller(
    db_session: Session,
    committed_case: tuple[WorkflowCase, WorkflowSnapshot],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case, created = committed_case
    flush = db_session.flush

    def fail_state_flush(objects: Any = None) -> None:
        if any(isinstance(item, Workflow) for item in db_session.dirty):
            raise OperationalError("UPDATE workflows", None, RuntimeError("write failed"))
        flush(objects)

    with monkeypatch.context() as patch:
        patch.setattr(db_session, "flush", fail_state_flush)
        with pytest.raises(OperationalError):
            WorkflowCommandService(db_session).start_workflow(created.id, case.actor)
        db_session.rollback()
    assert WorkflowQueryService(db_session).require_workflow(created.id) == created


@pytest.mark.parametrize("target", ["source", "evaluation", "plugin", "policy"])
def test_pinned_foreign_keys_restrict_deletion(
    db_session: Session, case: WorkflowCase, target: str
) -> None:
    created = WorkflowCommandService(db_session).create_workflow(case.command, case.actor)
    statements = {
        "source": delete(DatasetVersion).where(
            DatasetVersion.id == case.command.source_dataset_version_id
        ),
        "evaluation": delete(DatasetVersion).where(
            DatasetVersion.id == case.command.evaluation_dataset_version_id
        ),
        "plugin": delete(PluginRegistration).where(
            PluginRegistration.id == case.command.plugin_registration_id
        ),
        "policy": delete(QualityGatePolicy).where(
            QualityGatePolicy.id == case.command.quality_gate_policy_id
        ),
    }
    with pytest.raises(DBAPIError) as failure:
        with db_session.begin_nested():
            db_session.execute(statements[target])
    assert failure.value.orig is not None
    response = failure.value.orig.args[0]
    assert isinstance(response, dict) and response["C"] == "23503"
    assert WorkflowQueryService(db_session).require_workflow(created.id) == created


def test_database_rejects_non_p0_state(db_session: Session, case: WorkflowCase) -> None:
    created = WorkflowCommandService(db_session).create_workflow(case.command, case.actor)
    with pytest.raises(DBAPIError) as failure:
        with db_session.begin_nested():
            db_session.execute(
                text("UPDATE workflows SET state = 'TRAINING' WHERE id = :id"), {"id": created.id}
            )
    assert failure.value.orig is not None
    response = failure.value.orig.args[0]
    assert isinstance(response, dict) and response["C"] == "23514"


def test_reused_session_observes_committed_plugin_disable(
    db_session: Session,
    committed_case: tuple[WorkflowCase, WorkflowSnapshot],
) -> None:
    case, created = committed_case
    # Keep the ORM instance alive to demonstrate an actual stale identity-map hazard.
    cached = db_session.get(PluginRegistration, case.command.plugin_registration_id)
    assert cached is not None and cached.status is PluginStatus.ACTIVE
    with Session(get_engine()) as admin, admin.begin():
        PluginRegistryCommandService(admin).disable_plugin(cached.id, case.actor)
    resolver = PluginResolver(db_session)
    with pytest.raises(PluginResolutionError) as failure:
        resolver.resolve_exact(
            ResolvePluginCapabilityCommand(
                plugin_id=cached.plugin_id,
                version=cached.version,
                required_capability=PluginCapability.VALIDATION,
            )
        )
    assert "DISABLED" in str(failure.value)
    assert_failed_start(
        WorkflowCommandService(db_session).start_workflow(created.id, case.actor),
        PreExecutionFailureCode.PLUGIN_UNAVAILABLE,
    )


def test_concurrent_starts_serialize_and_only_one_authorizes_execution(
    db_session: Session,
    committed_case: tuple[WorkflowCase, WorkflowSnapshot],
) -> None:
    case, created = committed_case
    resolver = RecordingResolver(db_session)
    service = WorkflowCommandService(db_session, resolver)
    first = service.start_workflow(created.id, case.actor)
    assert first.state is WorkflowState.IN_PROGRESS
    ready = Event()
    backend: list[int] = []

    def competing_start() -> InvalidWorkflowTransitionError:
        with Session(get_engine()) as competitor:
            backend.append(competitor.execute(text("SELECT pg_backend_pid()")).scalar_one())
            ready.set()
            try:
                WorkflowCommandService(competitor).start_workflow(created.id, case.actor)
            except InvalidWorkflowTransitionError as exc:
                return exc
            raise AssertionError("The competing start must not authorize the same attempt")

    with ThreadPoolExecutor(max_workers=1) as pool:
        competing = pool.submit(competing_start)
        try:
            assert ready.wait(5)
            with get_engine().connect() as monitor:
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline:
                    blocked = monitor.execute(
                        text("SELECT cardinality(pg_blocking_pids(:pid))"), {"pid": backend[0]}
                    ).scalar_one()
                    if blocked:
                        break
                    time.sleep(0.02)
                else:
                    raise AssertionError(
                        "The competing start did not acquire a PostgreSQL lock wait"
                    )
            assert not competing.done()
            db_session.commit()
            rejected = competing.result(timeout=5)
            assert rejected.current is WorkflowState.IN_PROGRESS
        finally:
            # Release the first row lock even if the lock-wait assertion fails.
            db_session.rollback()
    assert len(resolver.calls) == 3
    assert WorkflowQueryService(db_session).require_workflow(created.id) == first


def test_start_coordinator_mig01_sql_null_and_atomic_audit_events(
    committed_case: tuple[WorkflowCase, WorkflowSnapshot],
) -> None:
    from ai_lifecycle.infrastructure.database import create_session_factory
    from ai_lifecycle.workflow import WorkflowStartCoordinator

    case, created = committed_case
    started = WorkflowStartCoordinator(create_session_factory(get_engine())).start_workflow(
        created.id, case.actor
    )
    assert started.state is WorkflowState.IN_PROGRESS
    with Session(get_engine()) as observer:
        is_sql_null = observer.execute(
            text("SELECT failure_reason IS NULL FROM workflows WHERE id = :id"),
            {"id": created.id},
        ).scalar_one()
        assert is_sql_null is True
        event_types = observer.scalars(
            select(AuditEvent.event_type).where(AuditEvent.target_id == created.id)
        ).all()
        assert "WORKFLOW_CREATED" in event_types
        assert "WORKFLOW_STARTED" in event_types
