import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from threading import Barrier, Event
from typing import Any, NoReturn, cast

import pytest
from database_target_guard import get_test_engine as get_engine
from sqlalchemy import delete, event, select
from sqlalchemy.exc import DBAPIError, OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.common.authorization import ActorContext, AuthorizationError, Role
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.models import Dataset, DatasetVersion
from ai_lifecycle.dataset.schemas import CreateDatasetVersionCommand, RegisterDatasetCommand
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService
from ai_lifecycle.domain_contract import (
    ComparisonOperator,
    PluginCapability,
    QualityGateCondition,
    ValidationInput,
    ValidationOutput,
)
from ai_lifecycle.evaluation import (
    QualityGatePolicyCommandService,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.models import QualityGatePolicy
from ai_lifecycle.infrastructure.database import create_session_factory
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    verify_capability_snapshot,
)
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.models import (
    PluginRegistration,
    PluginValidationStatus,
)
from ai_lifecycle.plugin_management.schemas import (
    RegisterPluginCommand,
    ResolvedCapability,
)
from ai_lifecycle.plugin_management.service import PluginRegistryCommandService
from ai_lifecycle.workflow import (
    CreateWorkflowCommand,
    DomainValidationCoordinator,
    LifecycleConfig,
    ValidationAlreadyRecordedError,
    ValidationContextChangedError,
    ValidationFailureCode,
    ValidationInProgressError,
    ValidationNotAllowedError,
    ValidationResultNotFoundError,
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
class ValidationCase:
    actor: ActorContext
    workflow: WorkflowSnapshot
    dataset_id: uuid.UUID


class PluginExecutionError(Exception):
    pass


@pytest.fixture
def validation_case() -> Iterator[ValidationCase]:
    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER, Role.ADMIN}))
    with Session(get_engine()) as session, session.begin():
        datasets = DatasetCommandService(session)
        dataset = datasets.register_dataset(
            RegisterDatasetCommand(name="validation-test", description=""), actor
        )
        source = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref="fake://source-exact",
                content_identity="source-identity",
                metadata={"source": {"items": ["original"]}},
            ),
            actor,
        )
        evaluation = datasets.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset.id,
                manifest_ref="fake://evaluation-exact",
                content_identity="evaluation-identity",
            ),
            actor,
        )
        metadata = FakeDemoPlugin().metadata
        artifact_ref = "python://ai_lifecycle_plugins.fake_demo:plugin"
        plugin = PluginRegistryCommandService(session).register_plugin(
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
                policy_key="validation-test",
                version="1.0",
                conditions=(
                    QualityGateCondition(
                        metric="accuracy",
                        operator=ComparisonOperator.EQUAL,
                        threshold=0.9,
                    ),
                ),
            ),
            actor,
        )
        command = CreateWorkflowCommand(
            source_dataset_version_id=source.id,
            evaluation_dataset_version_id=evaluation.id,
            plugin_registration_id=plugin.id,
            quality_gate_policy_id=policy.id,
            lifecycle_config=LifecycleConfig(
                validation_config={"mode": {"labels": ["pinned"]}},
                training_config={},
                evaluation_config={},
            ),
            metadata={"tags": ["pinned"]},
        )
        commands = WorkflowCommandService(session)
        created = commands.create_workflow(command, actor)
        started = commands.start_workflow(created.id, actor)
        assert started.state is WorkflowState.IN_PROGRESS
    case = ValidationCase(actor, started, dataset.id)
    try:
        yield case
    finally:
        with Session(get_engine()) as cleanup, cleanup.begin():
            cleanup.execute(
                delete(AuditEvent).where(
                    AuditEvent.target_id.in_(
                        [
                            started.id,
                            dataset.id,
                            started.quality_gate_policy_id,
                            started.plugin_registration_id,
                        ]
                    )
                    | (AuditEvent.details.op("->>")("workflow_id") == str(started.id))
                    | (AuditEvent.details.op("->>")("dataset_id") == str(dataset.id))
                )
            )
            cleanup.execute(
                delete(ValidationResult).where(ValidationResult.workflow_id == started.id)
            )
            cleanup.execute(delete(Workflow).where(Workflow.id == started.id))
            cleanup.execute(
                delete(QualityGatePolicy).where(
                    QualityGatePolicy.id == started.quality_gate_policy_id
                )
            )
            cleanup.execute(
                delete(PluginRegistration).where(
                    PluginRegistration.id == started.plugin_registration_id
                )
            )
            cleanup.execute(delete(DatasetVersion).where(DatasetVersion.dataset_id == dataset.id))
            cleanup.execute(delete(Dataset).where(Dataset.id == dataset.id))


def coordinator() -> DomainValidationCoordinator:
    return DomainValidationCoordinator(create_session_factory(get_engine()))


def assert_technical_failure(case: ValidationCase, code: ValidationFailureCode) -> None:
    with Session(get_engine()) as observer:
        query = WorkflowQueryService(observer)
        workflow = query.require_workflow(case.workflow.id)
        assert workflow.state is WorkflowState.FAILED
        assert workflow.completed_at is not None
        assert workflow.started_at == case.workflow.started_at
        assert workflow.failure_reason is not None
        assert workflow.failure_reason.stage == "VALIDATION"
        assert workflow.failure_reason.code is code
        assert "secret" not in workflow.failure_reason.model_dump_json()
        assert query.find_validation_result_by_workflow(workflow.id) is None


def test_real_fake_invocation_exact_input_no_transaction_or_row_lock(
    validation_case: ValidationCase,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case = validation_case
    calls: list[ValidationInput] = []
    sessions: list[Session] = []
    verified: list[PluginCapabilityVerificationInput] = []
    real_validate = FakeDemoPlugin.validate

    class TrackedSession(Session):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            sessions.append(self)

    def recording_verifier(basis: PluginCapabilityVerificationInput) -> ResolvedCapability:
        assert sessions and all(not session.in_transaction() for session in sessions)
        verified.append(basis)
        return verify_capability_snapshot(basis)

    def validate(plugin: FakeDemoPlugin, input: ValidationInput) -> ValidationOutput:
        calls.append(input)
        assert sessions and all(not session.in_transaction() for session in sessions)
        with Session(get_engine()) as observer, observer.begin():
            # A real PostgreSQL NOWAIT row lock would fail if preflight kept its lock.
            observer.execute(
                select(Workflow).where(Workflow.id == case.workflow.id).with_for_update(nowait=True)
            )
        assert input.dataset_ref is not None
        assert input.dataset_ref.artifact_ref == "fake://source-exact"
        assert input.dataset_ref.artifact_hash is None
        assert input.validation_context == {
            "workflow_id": str(case.workflow.id),
            "source_dataset_version_id": str(case.workflow.source_dataset_version_id),
            "dataset_id": str(case.dataset_id),
            "dataset_version": 1,
            "content_identity": "source-identity",
            "plugin_registration_id": str(case.workflow.plugin_registration_id),
            "plugin_id": "fake-demo",
            "plugin_version": "1.0.0",
            "validation_config": {"mode": {"labels": ["pinned"]}},
        }
        input.dataset_ref.metadata["source"]["items"].append("plugin mutation")
        input.validation_context["validation_config"]["mode"]["labels"].append("plugin mutation")
        input.metadata["workflow_metadata"]["tags"].append("plugin mutation")
        return real_validate(plugin, input)

    def forbidden(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("No downstream capability invocation is authorized")

    monkeypatch.setattr(FakeDemoPlugin, "validate", validate)
    for method in ("preprocess", "train", "evaluate", "get_policy"):
        monkeypatch.setattr(FakeDemoPlugin, method, forbidden)
    factory = sessionmaker(get_engine(), class_=TrackedSession, expire_on_commit=False)
    outcome = DomainValidationCoordinator(
        factory, capability_verifier=recording_verifier
    ).execute_validation(case.workflow.id, case.actor)
    assert len(calls) == 1 and len(verified) == 1
    assert verified[0].plugin_id == "fake-demo" and verified[0].version == "1.0.0"
    assert verified[0].required_capability is PluginCapability.VALIDATION
    assert outcome.workflow == case.workflow
    result = outcome.validation_result
    assert result is not None and result.valid and result.metadata == {"fake": True}
    assert result.created_at.utcoffset() is not None
    with Session(get_engine()) as observer:
        query = WorkflowQueryService(observer)
        assert query.require_validation_result(result.id) == result
        assert query.find_validation_result_by_workflow(case.workflow.id) == result
        assert query.require_workflow(case.workflow.id) == case.workflow
        assert DatasetQueryService(observer).require_dataset_version(
            case.workflow.source_dataset_version_id
        ).metadata == {"source": {"items": ("original",)}}


@pytest.mark.parametrize("valid", [True, False])
def test_warnings_and_domain_invalid_outcomes(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch, valid: bool
) -> None:
    case = validation_case
    downstream_calls: list[str] = []
    resolved: list[PluginCapability] = []
    writes: set[type[object]] = set()

    class TrackedSession(Session):
        pass

    def recording_verifier(basis: PluginCapabilityVerificationInput) -> ResolvedCapability:
        resolved.append(basis.required_capability)
        return verify_capability_snapshot(basis)

    def record_writes(session: Session, context: Any, instances: Any) -> None:
        writes.update(type(item) for item in (*session.new, *session.dirty, *session.deleted))

    def forbidden(*args: object, **kwargs: object) -> NoReturn:
        downstream_calls.append("unauthorized downstream invocation")
        raise AssertionError("Domain Validation cannot invoke downstream capabilities")

    event.listen(TrackedSession, "before_flush", record_writes)
    for method in ("preprocess", "train", "evaluate", "get_policy"):
        monkeypatch.setattr(FakeDemoPlugin, method, forbidden)
    output = ValidationOutput(
        valid=valid,
        violations=() if valid else ("bad input",),
        warnings=("nonblocking",),
        summary="summary",
        output_metadata={"nested": {"items": [1, 2]}},
    )
    monkeypatch.setattr(FakeDemoPlugin, "validate", lambda self, input: output)
    factory = sessionmaker(get_engine(), class_=TrackedSession, expire_on_commit=False)
    outcome = DomainValidationCoordinator(
        factory, capability_verifier=recording_verifier
    ).execute_validation(case.workflow.id, case.actor)
    assert downstream_calls == []
    assert resolved == [PluginCapability.VALIDATION]
    assert writes == (
        {ValidationResult, AuditEvent} if valid else {Workflow, ValidationResult, AuditEvent}
    )
    result = outcome.validation_result
    assert result is not None and result.valid is valid
    assert result.violations == output.violations and result.warnings == output.warnings
    assert result.summary == output.summary and result.metadata["nested"]["items"] == (1, 2)
    assert outcome.workflow.state is (
        WorkflowState.IN_PROGRESS if valid else WorkflowState.VALIDATION_FAILED
    )
    assert (outcome.workflow.completed_at is None) is valid
    assert outcome.workflow.failure_reason is None
    output.output_metadata["nested"]["items"].append(3)
    with Session(get_engine()) as observer:
        query = WorkflowQueryService(observer)
        assert query.require_validation_result(result.id) == result
        assert query.require_workflow(case.workflow.id) == outcome.workflow
    with pytest.raises(ValidationAlreadyRecordedError):
        coordinator().execute_validation(case.workflow.id, case.actor)


@pytest.mark.parametrize(
    "exception",
    [
        RuntimeError,
        ValueError,
        OSError,
        TypeError,
        AssertionError,
        AttributeError,
        PluginExecutionError,
        Exception,
    ],
)
def test_ordinary_plugin_exceptions_are_sanitized_technical_failures(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch, exception: type[Exception]
) -> None:
    def fail(plugin: FakeDemoPlugin, input: ValidationInput) -> NoReturn:
        raise exception("secret=do-not-persist")

    monkeypatch.setattr(FakeDemoPlugin, "validate", fail)
    outcome = coordinator().execute_validation(validation_case.workflow.id, validation_case.actor)
    assert outcome.validation_result is None
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.message == "Validation plugin execution failed"
    assert outcome.workflow.failure_reason.required_capability is PluginCapability.VALIDATION
    assert_technical_failure(validation_case, ValidationFailureCode.EXECUTION_FAILED)
    with pytest.raises(ValidationNotAllowedError):
        coordinator().execute_validation(validation_case.workflow.id, validation_case.actor)


@pytest.mark.parametrize(
    "output",
    [
        {"valid": False, "summary": "dict"},
        ValidationOutput(valid=False, summary="bad").model_copy(update={"valid": "false"}),
        ValidationOutput(valid=False, summary="bad", output_metadata={"bad": object()}),
    ],
)
def test_malformed_output_is_failed_not_domain_invalid(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch, output: object
) -> None:
    monkeypatch.setattr(FakeDemoPlugin, "validate", lambda self, input: output)
    coordinator().execute_validation(validation_case.workflow.id, validation_case.actor)
    assert_technical_failure(validation_case, ValidationFailureCode.OUTPUT_INVALID)


@pytest.mark.parametrize("change", ["disabled", "invalid", "integrity", "missing_capability"])
def test_ineligible_plugin_cannot_invoke(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch, change: str
) -> None:
    case = validation_case
    with Session(get_engine()) as session, session.begin():
        plugin = session.get(PluginRegistration, case.workflow.plugin_registration_id)
        assert plugin is not None
        if change == "disabled":
            PluginRegistryCommandService(session).disable_plugin(plugin.id, case.actor)
        elif change == "invalid":
            plugin.validation_status = PluginValidationStatus.INVALID
        elif change == "integrity":
            plugin.artifact_hash = "sha256:" + "0" * 64
        else:
            plugin.capabilities = [PluginCapability.TRAINING.value]

    def forbidden(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Ineligible plugins cannot be invoked")

    monkeypatch.setattr(FakeDemoPlugin, "validate", forbidden)
    coordinator().execute_validation(case.workflow.id, case.actor)
    assert_technical_failure(case, ValidationFailureCode.PLUGIN_UNAVAILABLE)


@pytest.mark.parametrize("missing", [True, False])
def test_source_unavailable(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch, missing: bool
) -> None:
    case = validation_case
    if missing:

        def unavailable(query: DatasetQueryService, version_id: uuid.UUID) -> NoReturn:
            assert version_id == case.workflow.source_dataset_version_id
            raise DatasetVersionNotFoundError(version_id)

        monkeypatch.setattr(DatasetQueryService, "require_dataset_version", unavailable)
    else:
        with Session(get_engine()) as session, session.begin():
            source = session.get(DatasetVersion, case.workflow.source_dataset_version_id)
            assert source is not None
            source.manifest_ref = " "
    coordinator().execute_validation(case.workflow.id, case.actor)
    assert_technical_failure(case, ValidationFailureCode.INPUT_UNAVAILABLE)


@pytest.mark.parametrize(
    "field", ["plugin_registration_id", "plugin_id", "version", "capability_type", "handle"]
)
def test_resolver_must_match_every_pinned_identity(
    validation_case: ValidationCase, field: str
) -> None:
    def wrong_verifier(basis: PluginCapabilityVerificationInput) -> ResolvedCapability:
        resolved = verify_capability_snapshot(basis)
        values = {
            "plugin_registration_id": uuid.uuid4(),
            "plugin_id": "other",
            "version": "9.0",
            "capability_type": PluginCapability.TRAINING,
            "handle": object(),
        }
        return resolved.model_copy(update={field: values[field]})

    case = validation_case
    DomainValidationCoordinator(
        create_session_factory(get_engine()), capability_verifier=wrong_verifier
    ).execute_validation(case.workflow.id, case.actor)
    assert_technical_failure(case, ValidationFailureCode.CONTEXT_INVALID)


def test_authorization_and_missing_workflow_cannot_fail_attempt(
    validation_case: ValidationCase,
) -> None:
    case = validation_case
    with pytest.raises(AuthorizationError):
        coordinator().execute_validation(
            case.workflow.id, ActorContext(case.actor.actor_id, frozenset())
        )
    with pytest.raises(WorkflowOwnershipError):
        coordinator().execute_validation(
            case.workflow.id, ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER}))
        )
    with pytest.raises(WorkflowNotFoundError):
        coordinator().execute_validation(uuid.uuid4(), case.actor)
    with Session(get_engine()) as observer:
        query = WorkflowQueryService(observer)
        assert query.require_workflow(case.workflow.id) == case.workflow
        assert query.get_validation_result(uuid.uuid4()) is None
        with pytest.raises(ValidationResultNotFoundError):
            query.require_validation_result(uuid.uuid4())


@pytest.mark.parametrize(
    "state", [state for state in WorkflowState if state is not WorkflowState.IN_PROGRESS]
)
def test_only_in_progress_can_validate(
    validation_case: ValidationCase, state: WorkflowState
) -> None:
    case = validation_case
    with Session(get_engine()) as session, session.begin():
        workflow = session.get(Workflow, case.workflow.id)
        assert workflow is not None
        workflow.state = state
    with pytest.raises(ValidationNotAllowedError):
        coordinator().execute_validation(case.workflow.id, case.actor)
    with Session(get_engine()) as observer:
        assert WorkflowQueryService(observer).require_workflow(case.workflow.id).state is state


@pytest.mark.parametrize(
    "exception", [SQLAlchemyError, OperationalError, KeyboardInterrupt, SystemExit, GeneratorExit]
)
def test_infrastructure_and_termination_exceptions_propagate(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch, exception: type[BaseException]
) -> None:
    def fail(plugin: FakeDemoPlugin, input: ValidationInput) -> NoReturn:
        if exception is OperationalError:
            raise OperationalError("SELECT", None, RuntimeError("secret"))
        raise exception("secret")

    case = validation_case
    with monkeypatch.context() as patch:
        patch.setattr(FakeDemoPlugin, "validate", fail)
        with pytest.raises(exception):
            coordinator().execute_validation(case.workflow.id, case.actor)
    with Session(get_engine()) as observer:
        assert WorkflowQueryService(observer).require_workflow(case.workflow.id) == case.workflow
        assert (
            WorkflowQueryService(observer).find_validation_result_by_workflow(case.workflow.id)
            is None
        )
    # All exception paths release the process guard.
    assert (
        coordinator().execute_validation(case.workflow.id, case.actor).validation_result is not None
    )


@pytest.mark.parametrize("boundary", ["prepare", "output"])
def test_programming_errors_outside_invocation_propagate(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch, boundary: str
) -> None:
    from ai_lifecycle.workflow import validation

    def fail(*args: object, **kwargs: object) -> NoReturn:
        raise TypeError("Core programming failure")

    case = validation_case
    with monkeypatch.context() as patch:
        if boundary == "prepare":
            patch.setattr(DatasetQueryService, "require_dataset_version", fail)
        else:
            patch.setattr(validation, "_validate_output", fail)
        with pytest.raises(TypeError, match="Core programming failure"):
            coordinator().execute_validation(case.workflow.id, case.actor)
    with Session(get_engine()) as observer:
        query = WorkflowQueryService(observer)
        assert query.require_workflow(case.workflow.id) == case.workflow
        assert query.find_validation_result_by_workflow(case.workflow.id) is None
    assert (
        coordinator().execute_validation(case.workflow.id, case.actor).validation_result is not None
    )


@pytest.mark.parametrize("technical", [RuntimeError, TypeError, None])
@pytest.mark.parametrize("at_commit", [True, False])
def test_persistence_failure_rolls_back_all_evidence_and_state(
    validation_case: ValidationCase,
    monkeypatch: pytest.MonkeyPatch,
    technical: type[Exception] | None,
    at_commit: bool,
) -> None:
    case = validation_case

    class FailingSession(Session):
        pass

    def fail_flush(session: Session, context: Any, instances: Any) -> None:
        if any(
            isinstance(item, Workflow)
            and item.state in {WorkflowState.FAILED, WorkflowState.VALIDATION_FAILED}
            for item in session.dirty
        ):
            raise OperationalError("UPDATE", None, RuntimeError("write failed"))

    def fail_commit(session: Session) -> None:
        if session.info.get("completion"):
            raise OperationalError("COMMIT", None, RuntimeError("commit failed"))

    def mark_completion(session: Session, context: Any, instances: Any) -> None:
        if session.dirty or session.new:
            session.info["completion"] = True

    if at_commit:
        event.listen(FailingSession, "before_flush", mark_completion)
        event.listen(FailingSession, "before_commit", fail_commit)
    else:
        event.listen(FailingSession, "before_flush", fail_flush)

    def output(plugin: FakeDemoPlugin, input: ValidationInput) -> ValidationOutput:
        if technical is not None:
            raise technical("plugin failed")
        return ValidationOutput(valid=False, violations=("invalid",), summary="domain invalid")

    monkeypatch.setattr(FakeDemoPlugin, "validate", output)
    factory = sessionmaker(get_engine(), class_=FailingSession, expire_on_commit=False)
    with pytest.raises(OperationalError):
        DomainValidationCoordinator(factory).execute_validation(case.workflow.id, case.actor)
    with Session(get_engine()) as observer:
        query = WorkflowQueryService(observer)
        assert query.require_workflow(case.workflow.id) == case.workflow
        assert query.find_validation_result_by_workflow(case.workflow.id) is None


def test_result_unique_fk_and_deletion_restriction(validation_case: ValidationCase) -> None:
    case = validation_case
    outcome = coordinator().execute_validation(case.workflow.id, case.actor)
    assert outcome.validation_result is not None
    with Session(get_engine()) as session:
        for workflow_id, expected_code in ((case.workflow.id, "23505"), (uuid.uuid4(), "23503")):
            with pytest.raises(DBAPIError) as failure, session.begin_nested():
                session.add(
                    ValidationResult(
                        workflow_id=workflow_id,
                        valid=True,
                        violations=[],
                        warnings=[],
                        summary="duplicate",
                        metadata_={},
                    )
                )
                session.flush()
            assert failure.value.orig is not None
            assert cast(dict[str, Any], failure.value.orig.args[0])["C"] == expected_code
        with pytest.raises(DBAPIError) as failure, session.begin_nested():
            session.execute(delete(Workflow).where(Workflow.id == case.workflow.id))
        assert failure.value.orig is not None
        assert cast(dict[str, Any], failure.value.orig.args[0])["C"] == "23503"


def test_success_evidence_insert_failure_does_not_report_success(
    validation_case: ValidationCase,
) -> None:
    class FailingInsertSession(Session):
        pass

    def reject_insert(session: Session, context: Any, instances: Any) -> None:
        if any(isinstance(item, ValidationResult) for item in session.new):
            raise OperationalError("INSERT validation_results", None, RuntimeError("write failed"))

    event.listen(FailingInsertSession, "before_flush", reject_insert)
    factory = sessionmaker(get_engine(), class_=FailingInsertSession, expire_on_commit=False)
    case = validation_case
    with pytest.raises(OperationalError):
        DomainValidationCoordinator(factory).execute_validation(case.workflow.id, case.actor)
    with Session(get_engine()) as observer:
        query = WorkflowQueryService(observer)
        assert query.require_workflow(case.workflow.id) == case.workflow
        assert query.find_validation_result_by_workflow(case.workflow.id) is None


def test_preflight_database_error_propagates_without_failed_state(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    def database_failure(query: DatasetQueryService, version_id: uuid.UUID) -> NoReturn:
        raise OperationalError("SELECT", None, RuntimeError("database unavailable"))

    monkeypatch.setattr(DatasetQueryService, "require_dataset_version", database_failure)
    case = validation_case
    with pytest.raises(OperationalError):
        coordinator().execute_validation(case.workflow.id, case.actor)
    with Session(get_engine()) as observer:
        query = WorkflowQueryService(observer)
        assert query.require_workflow(case.workflow.id) == case.workflow
        assert query.find_validation_result_by_workflow(case.workflow.id) is None


def test_missing_pinned_plugin_is_technical_failure(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_lifecycle.plugin_management.errors import PluginRegistrationNotFoundError
    from ai_lifecycle.plugin_management.service import PluginRegistryQueryService

    def missing(query: PluginRegistryQueryService, registration_id: uuid.UUID) -> NoReturn:
        assert registration_id == validation_case.workflow.plugin_registration_id
        raise PluginRegistrationNotFoundError(registration_id)

    monkeypatch.setattr(PluginRegistryQueryService, "require_registration", missing)
    coordinator().execute_validation(validation_case.workflow.id, validation_case.actor)
    assert_technical_failure(validation_case, ValidationFailureCode.PLUGIN_UNAVAILABLE)


def test_invalid_pinned_configuration_cannot_invoke(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    case = validation_case
    with Session(get_engine()) as session, session.begin():
        workflow = session.get(Workflow, case.workflow.id)
        assert workflow is not None
        workflow.lifecycle_config = {"training_config": {}, "evaluation_config": {}}

    def forbidden(*args: object, **kwargs: object) -> NoReturn:
        raise AssertionError("Invalid configuration cannot invoke validation")

    monkeypatch.setattr(FakeDemoPlugin, "validate", forbidden)
    coordinator().execute_validation(case.workflow.id, case.actor)
    assert_technical_failure(case, ValidationFailureCode.CONTEXT_INVALID)


def test_overlapping_requests_in_process_invoke_once(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    case = validation_case
    entered, release = Event(), Event()
    calls: list[ValidationInput] = []

    def blocking(plugin: FakeDemoPlugin, input: ValidationInput) -> ValidationOutput:
        calls.append(input)
        entered.set()
        assert release.wait(10)
        return ValidationOutput(valid=True, summary="ok")

    monkeypatch.setattr(FakeDemoPlugin, "validate", blocking)
    with ThreadPoolExecutor(max_workers=1) as pool:
        first = pool.submit(coordinator().execute_validation, case.workflow.id, case.actor)
        try:
            assert entered.wait(5)
            with pytest.raises(ValidationInProgressError):
                coordinator().execute_validation(case.workflow.id, case.actor)
            with Session(get_engine()) as observer:
                assert (
                    WorkflowQueryService(observer).require_workflow(case.workflow.id)
                    == case.workflow
                )
                assert (
                    WorkflowQueryService(observer).find_validation_result_by_workflow(
                        case.workflow.id
                    )
                    is None
                )
        finally:
            release.set()
        assert first.result(timeout=5).validation_result is not None
    assert len(calls) == 1


def test_completion_race_from_separate_process_guards_has_one_official_result(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_lifecycle.workflow import validation

    # Emulate distinct processes: their memory guards cannot see each other's claims.
    class SeparateProcessGuards:
        @contextmanager
        def claim(self, workflow_id: uuid.UUID) -> Iterator[None]:
            yield

    monkeypatch.setattr(validation, "_INVOCATIONS", SeparateProcessGuards())
    ready = Barrier(2)

    def overlapping(plugin: FakeDemoPlugin, input: ValidationInput) -> ValidationOutput:
        ready.wait(timeout=10)
        return ValidationOutput(valid=False, violations=("invalid",), summary="invalid")

    monkeypatch.setattr(FakeDemoPlugin, "validate", overlapping)
    case = validation_case
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(coordinator().execute_validation, case.workflow.id, case.actor)
            for _ in range(2)
        ]
        outcomes, rejected = [], []
        for future in futures:
            try:
                outcomes.append(future.result(timeout=10))
            except ValidationAlreadyRecordedError as exc:
                rejected.append(exc)
    assert len(outcomes) == len(rejected) == 1
    with Session(get_engine()) as observer:
        assert (
            len(
                observer.scalars(
                    select(ValidationResult).where(ValidationResult.workflow_id == case.workflow.id)
                ).all()
            )
            == 1
        )
        assert (
            WorkflowQueryService(observer).require_workflow(case.workflow.id).state
            is WorkflowState.VALIDATION_FAILED
        )


def test_mutated_pinned_context_during_invocation_cannot_receive_evidence(
    validation_case: ValidationCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    case = validation_case

    def mutate(plugin: FakeDemoPlugin, input: ValidationInput) -> ValidationOutput:
        with Session(get_engine()) as session, session.begin():
            workflow = session.get(Workflow, case.workflow.id)
            assert workflow is not None
            workflow.lifecycle_config = {
                "validation_config": {"changed": True},
                "training_config": {},
                "evaluation_config": {},
            }
        return ValidationOutput(valid=False, summary="old configuration")

    monkeypatch.setattr(FakeDemoPlugin, "validate", mutate)
    with pytest.raises(ValidationContextChangedError):
        coordinator().execute_validation(case.workflow.id, case.actor)
    with Session(get_engine()) as observer:
        assert (
            WorkflowQueryService(observer).find_validation_result_by_workflow(case.workflow.id)
            is None
        )
        assert (
            WorkflowQueryService(observer).require_workflow(case.workflow.id).state
            is WorkflowState.IN_PROGRESS
        )
