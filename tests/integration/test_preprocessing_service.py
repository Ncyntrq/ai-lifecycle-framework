"""Owned M2 persistence fixtures only; synthetic descriptors prove no D1 publication.

Run only with explicit process-local DATABASE_URL/APP_ENV/test-server identity.
No default development-engine fixture, filesystem store, plugin or migration call.
"""

import uuid
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from threading import Barrier

import pytest
from pydantic import ValidationError
from sqlalchemy import Engine, delete, event, select, text
from sqlalchemy.engine import Connection
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from database_target_guard import create_test_engine

from ai_lifecycle.dataset.errors import (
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
    PreprocessingCompletion,
    PreprocessingCompletionEnvelope,
    PreprocessingErrorInfo,
    PreprocessingFailureCode,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
    PublishedPreparedDataDescriptor,
)
from ai_lifecycle.dataset.repository import DatasetRepository
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService
from ai_lifecycle.domain_contract import CombinationRule
from ai_lifecycle.evaluation.models import QualityGatePolicy, QualityGatePolicyStatus
from ai_lifecycle.plugin_management.models import (
    PluginRegistration,
    PluginStatus,
    PluginValidationStatus,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.state import WorkflowState


@pytest.fixture(scope="module")
def m2_engine() -> Iterator[Engine]:
    engine = create_test_engine(poolclass=NullPool, connect_args={"timeout": 15})
    try:
        yield engine
    finally:
        engine.dispose()


@dataclass(frozen=True)
class PreparationCase:
    engine: Engine
    workflow_id: uuid.UUID
    source_id: uuid.UUID
    plugin_id: uuid.UUID


@pytest.fixture
def case(m2_engine: Engine) -> Iterator[PreparationCase]:
    dataset_id, source_id, plugin_id, policy_id, workflow_id = (uuid.uuid4() for _ in range(5))
    actor_id = uuid.uuid4()
    with Session(m2_engine) as session, session.begin():
        session.add(
            Dataset(
                id=dataset_id,
                name=f"m2-{dataset_id}",
                description="owned M2 fixture",
                created_by=actor_id,
                metadata_={},
            )
        )
        session.flush()
        session.add(
            DatasetVersion(
                id=source_id,
                dataset_id=dataset_id,
                version=1,
                manifest_ref="synthetic://m2/source",
                content_identity="fixture",
                created_by=actor_id,
                metadata_={},
            )
        )
        session.add(
            PluginRegistration(
                id=plugin_id,
                plugin_id=f"m2-{plugin_id}",
                version="1",
                name="synthetic",
                domain_type="fixture",
                capabilities=["PREPROCESSING"],
                artifact_ref="synthetic://plugin",
                artifact_hash="fixture",
                registration_metadata={},
                validation_status=PluginValidationStatus.VALID,
                status=PluginStatus.ACTIVE,
                registered_by=actor_id,
            )
        )
        session.add(
            QualityGatePolicy(
                id=policy_id,
                policy_key=f"m2-{policy_id}",
                version="1",
                conditions=[],
                combination_rule=CombinationRule.ALL,
                status=QualityGatePolicyStatus.ACTIVE,
                created_by=actor_id,
                metadata_={},
            )
        )
        session.flush()
        session.add(
            Workflow(
                id=workflow_id,
                source_dataset_version_id=source_id,
                evaluation_dataset_version_id=source_id,
                plugin_registration_id=plugin_id,
                quality_gate_policy_id=policy_id,
                lifecycle_config={"preprocessing_config": {}},
                initiated_by=actor_id,
                state=WorkflowState.IN_PROGRESS,
                started_at=datetime.now(UTC),
                metadata_={},
            )
        )
        session.flush()
        session.add(
            ValidationResult(
                workflow_id=workflow_id,
                valid=True,
                violations=[],
                warnings=[],
                summary="owned valid fixture",
                metadata_={},
            )
        )
    try:
        yield PreparationCase(m2_engine, workflow_id, source_id, plugin_id)
    finally:
        # Identify rows exclusively through this test's unique Workflow, then exact IDs.
        # Every test closes its Sessions/threads before teardown. No shared-table cleanup.
        with Session(m2_engine) as session, session.begin():
            operations = session.scalars(
                select(PreprocessingOperation.id).where(
                    PreprocessingOperation.workflow_id == workflow_id
                )
            ).all()
            artifacts = session.scalars(
                select(PreparedDataArtifact.id).where(
                    PreparedDataArtifact.preprocessing_operation_id.in_(operations)
                )
            ).all()
            session.execute(
                delete(PreparedDataArtifact).where(PreparedDataArtifact.id.in_(artifacts))
            )
            session.execute(
                delete(PreprocessingOperation).where(PreprocessingOperation.id.in_(operations))
            )
            session.execute(
                delete(ValidationResult).where(ValidationResult.workflow_id == workflow_id)
            )
            session.execute(delete(Workflow).where(Workflow.id == workflow_id))
            session.execute(delete(QualityGatePolicy).where(QualityGatePolicy.id == policy_id))
            session.execute(delete(PluginRegistration).where(PluginRegistration.id == plugin_id))
            session.execute(delete(DatasetVersion).where(DatasetVersion.id == source_id))
            session.execute(delete(Dataset).where(Dataset.id == dataset_id))


def seed_operation(
    case: PreparationCase, *, succeeded: bool = False
) -> tuple[uuid.UUID, uuid.UUID | None]:
    operation_id, artifact_id = uuid.uuid4(), uuid.uuid4()
    now = datetime.now(UTC)
    metadata: dict[str, object] = {"creation": {"items": [1, {"key": "old"}]}}
    if succeeded:
        metadata["completion"] = {
            "schema_version": 1,
            "preprocessing_summary": "synthetic",
            "applied_config": {"items": ["applied"]},
            "output_metadata": {"completion": ["output"]},
        }
    with Session(case.engine) as session, session.begin():
        session.add(
            PreprocessingOperation(
                id=operation_id,
                workflow_id=case.workflow_id,
                source_dataset_version_id=case.source_id,
                plugin_registration_id=case.plugin_id,
                preprocessing_config={"items": ["requested"]},
                metadata_=metadata,
                status=PreprocessingStatus.SUCCEEDED if succeeded else PreprocessingStatus.CREATED,
                started_at=now if succeeded else None,
                completed_at=now if succeeded else None,
                error_info=None,
            )
        )
        session.flush()
        if succeeded:
            session.add(
                PreparedDataArtifact(
                    id=artifact_id,
                    preprocessing_operation_id=operation_id,
                    artifact_ref=f"local://prepared/{case.workflow_id}/{operation_id}/{uuid.uuid4()}/artifact.bin",
                    artifact_hash="sha256:" + "a" * 64,
                    metadata_={"items": ["descriptor"]},
                )
            )
    return operation_id, artifact_id if succeeded else None


def test_query_absence_and_require_errors(case: PreparationCase) -> None:
    with Session(case.engine) as session:
        query = DatasetQueryService(session)
        missing = uuid.uuid4()
        assert query.get_preprocessing_operation(missing) is None
        assert query.find_preprocessing_operation_by_workflow(case.workflow_id) is None
        assert query.get_prepared_data_artifact(missing) is None
        assert query.find_prepared_data_artifact_by_operation(missing) is None
        with pytest.raises(PreprocessingOperationNotFoundError):
            query.require_preprocessing_operation(missing)
        with pytest.raises(PreparedDataArtifactNotFoundError):
            query.require_prepared_data_artifact(missing)


def test_query_roundtrip_snapshots_detach_and_preserve_namespaces(case: PreparationCase) -> None:
    operation_id, artifact_id = seed_operation(case, succeeded=True)
    assert artifact_id is not None
    with Session(case.engine) as session:
        query = DatasetQueryService(session)
        operation = query.require_preprocessing_operation(operation_id)
        artifact = query.require_prepared_data_artifact(artifact_id)
        assert query.find_preprocessing_operation_by_workflow(case.workflow_id) == operation
        assert query.find_prepared_data_artifact_by_operation(operation_id) == artifact
        assert operation.preprocessing_config["items"] == ("requested",)
        assert operation.applied_config is not None and operation.applied_config["items"] == (
            "applied",
        )
        assert operation.output_metadata is not None and operation.output_metadata[
            "completion"
        ] == ("output",)
        assert artifact.metadata["items"] == ("descriptor",)
        row = session.get(PreprocessingOperation, operation_id)
        assert row is not None
        row.metadata_["creation"]["items"][1]["key"] = "changed"
        assert operation.metadata["creation"]["items"][1]["key"] == "old"
        with pytest.raises(TypeError):
            operation.metadata["creation"]["items"][1]["key"] = "forbidden"


@pytest.mark.parametrize(
    "corruption", ["envelope", "workflow_uri", "missing_artifact", "wrong_status"]
)
def test_query_corruption_is_not_absence(case: PreparationCase, corruption: str) -> None:
    operation_id, artifact_id = seed_operation(case, succeeded=True)
    with Session(case.engine) as session, session.begin():
        operation = session.get(PreprocessingOperation, operation_id)
        artifact = session.get(PreparedDataArtifact, artifact_id)
        assert operation is not None and artifact is not None
        if corruption == "envelope":
            operation.metadata_ = {"completion": {"schema_version": 2}}
        elif corruption == "workflow_uri":
            artifact.artifact_ref = (
                f"local://prepared/{uuid.uuid4()}/{operation_id}/{uuid.uuid4()}/artifact.bin"
            )
        elif corruption == "missing_artifact":
            session.delete(artifact)  # exact owned artifact only
        else:
            operation.status = PreprocessingStatus.CREATED
            operation.started_at = operation.completed_at = None
            operation.metadata_ = {}
    with Session(case.engine) as session:
        with pytest.raises((ValueError, ValidationError)):
            DatasetQueryService(session).get_preprocessing_operation(operation_id)


@pytest.mark.parametrize("lock", [False, True])
def test_query_and_locked_read_refresh_reused_session(case: PreparationCase, lock: bool) -> None:
    operation_id, _ = seed_operation(case)
    with Session(case.engine, expire_on_commit=False) as old:
        cached = old.get(PreprocessingOperation, operation_id)
        assert cached is not None
        with Session(case.engine) as other, other.begin():
            row = other.get(PreprocessingOperation, operation_id)
            assert row is not None
            row.status = PreprocessingStatus.RUNNING
            row.started_at = datetime.now(UTC)
        if lock:
            locked = DatasetRepository(old).get_preprocessing_operation(
                operation_id, for_update=True
            )
            assert locked is cached and locked.status == PreprocessingStatus.RUNNING
        else:
            assert (
                DatasetQueryService(old).require_preprocessing_operation(operation_id).status
                == PreprocessingStatus.RUNNING
            )
            assert cached.status == PreprocessingStatus.RUNNING
        old.rollback()
        assert (
            DatasetQueryService(old).require_preprocessing_operation(operation_id).status
            == PreprocessingStatus.RUNNING
        )


def create_command(case: PreparationCase) -> CreatePreprocessingOperationCommand:
    return CreatePreprocessingOperationCommand(
        workflow_id=case.workflow_id,
        source_dataset_version_id=case.source_id,
        plugin_registration_id=case.plugin_id,
        preprocessing_config={"nested": [1, {"key": "requested"}]},
        metadata={"created": ["keep"]},
    )


def test_creation_pins_flush_only_and_caller_rollback(case: PreparationCase) -> None:
    command = create_command(case)
    with Session(case.engine) as session:
        operation = DatasetCommandService(session).create_preprocessing_operation(command)
        assert operation.status == PreprocessingStatus.CREATED
        assert operation.started_at is None and operation.completed_at is None
        assert operation.error_info is None
        assert (
            operation.workflow_id,
            operation.source_dataset_version_id,
            operation.plugin_registration_id,
        ) == (case.workflow_id, case.source_id, case.plugin_id)
        assert operation.preprocessing_config == command.preprocessing_config
        with Session(case.engine) as observer:
            assert DatasetQueryService(observer).get_preprocessing_operation(operation.id) is None
        session.rollback()
        assert DatasetQueryService(session).get_preprocessing_operation(operation.id) is None
        replacement = DatasetCommandService(session).create_preprocessing_operation(command)
        session.commit()
    with Session(case.engine) as observer:
        assert (
            DatasetQueryService(observer).require_preprocessing_operation(replacement.id)
            == replacement
        )


def test_duplicate_creation_preserves_original(case: PreparationCase) -> None:
    with Session(case.engine) as session:
        service = DatasetCommandService(session)
        first = service.create_preprocessing_operation(create_command(case))
        session.commit()
        with pytest.raises(PreprocessingConflictError):
            service.create_preprocessing_operation(
                create_command(case).model_copy(update={"preprocessing_config": {}})
            )
        assert DatasetQueryService(session).require_preprocessing_operation(first.id) == first


def test_admission_flush_rollback_and_duplicate_guard(case: PreparationCase) -> None:
    operation_id, _ = seed_operation(case)
    command = MarkPreprocessingRunningCommand(preprocessing_operation_id=operation_id)
    with Session(case.engine) as session:
        service = DatasetCommandService(session)
        admitted = service.mark_preprocessing_running(command)
        assert admitted.status == PreprocessingStatus.RUNNING and admitted.started_at is not None
        with Session(case.engine) as observer:
            assert (
                DatasetQueryService(observer).require_preprocessing_operation(operation_id).status
                == PreprocessingStatus.CREATED
            )
        session.rollback()
        assert (
            DatasetQueryService(session).require_preprocessing_operation(operation_id).status
            == PreprocessingStatus.CREATED
        )
        first = service.mark_preprocessing_running(command)
        session.commit()
        with pytest.raises(PreprocessingConflictError):
            service.mark_preprocessing_running(command)
        assert DatasetQueryService(session).require_preprocessing_operation(operation_id) == first


@pytest.mark.parametrize("code", list(PreprocessingFailureCode))
@pytest.mark.parametrize("running", [False, True])
def test_failure_classification_state_and_no_artifact(
    case: PreparationCase, code: PreprocessingFailureCode, running: bool
) -> None:
    operation_id, _ = seed_operation(case)
    preparation_codes = {
        PreprocessingFailureCode.INPUT_UNAVAILABLE,
        PreprocessingFailureCode.PLUGIN_UNAVAILABLE,
        PreprocessingFailureCode.CONTEXT_INVALID,
        PreprocessingFailureCode.PREPARATION_FAILED,
    }
    with Session(case.engine) as session:
        service = DatasetCommandService(session)
        if running:
            service.mark_preprocessing_running(
                MarkPreprocessingRunningCommand(preprocessing_operation_id=operation_id)
            )
            session.commit()
        command = FailPreprocessingCommand(
            preprocessing_operation_id=operation_id,
            error_info=PreprocessingErrorInfo.for_code(code),
        )
        if not running and code not in preparation_codes:
            with pytest.raises(PreprocessingConflictError):
                service.fail_preprocessing(command)
            assert (
                DatasetQueryService(session).require_preprocessing_operation(operation_id).status
                == PreprocessingStatus.CREATED
            )
            return
        failed = service.fail_preprocessing(command)
        assert (
            failed.status == PreprocessingStatus.FAILED and failed.error_info == command.error_info
        )
        assert (failed.started_at is not None) == running and failed.completed_at is not None
        assert (
            DatasetQueryService(session).find_prepared_data_artifact_by_operation(operation_id)
            is None
        )
        session.rollback()
        assert DatasetQueryService(session).require_preprocessing_operation(
            operation_id
        ).status == (PreprocessingStatus.RUNNING if running else PreprocessingStatus.CREATED)
        first = service.fail_preprocessing(command)
        session.commit()
        with pytest.raises(PreprocessingConflictError):
            service.fail_preprocessing(command)
        with pytest.raises(PreprocessingConflictError):
            service.mark_preprocessing_running(
                MarkPreprocessingRunningCommand(preprocessing_operation_id=operation_id)
            )
        assert DatasetQueryService(session).require_preprocessing_operation(operation_id) == first


def test_command_admission_refreshes_stale_session(case: PreparationCase) -> None:
    operation_id, _ = seed_operation(case)
    command = MarkPreprocessingRunningCommand(preprocessing_operation_id=operation_id)
    with Session(case.engine, expire_on_commit=False) as stale:
        cached = stale.get(PreprocessingOperation, operation_id)
        assert cached is not None and cached.status == PreprocessingStatus.CREATED
        with Session(case.engine) as winner, winner.begin():
            admitted = DatasetCommandService(winner).mark_preprocessing_running(command)
        with pytest.raises(PreprocessingConflictError):
            DatasetCommandService(stale).mark_preprocessing_running(command)
        assert str(cached.status) == PreprocessingStatus.RUNNING.value
        assert cached.started_at == admitted.started_at


def test_root_command_revalidation_and_not_found(case: PreparationCase) -> None:
    with Session(case.engine) as session:
        service = DatasetCommandService(session)
        with pytest.raises(ValidationError):
            service.create_preprocessing_operation(
                create_command(case).model_copy(update={"metadata": {"completion": {}}})
            )
        assert (
            DatasetQueryService(session).find_preprocessing_operation_by_workflow(case.workflow_id)
            is None
        )
        with pytest.raises(ValidationError):
            service.mark_preprocessing_running(
                MarkPreprocessingRunningCommand.model_construct(preprocessing_operation_id=None)
            )
        with pytest.raises(PreprocessingOperationNotFoundError):
            service.mark_preprocessing_running(
                MarkPreprocessingRunningCommand(preprocessing_operation_id=uuid.uuid4())
            )
        with pytest.raises(PreprocessingOperationNotFoundError):
            service.fail_preprocessing(
                FailPreprocessingCommand(
                    preprocessing_operation_id=uuid.uuid4(),
                    error_info=PreprocessingErrorInfo.for_code(
                        PreprocessingFailureCode.PREPARATION_FAILED
                    ),
                )
            )


def admitted_operation(case: PreparationCase) -> uuid.UUID:
    with Session(case.engine) as session, session.begin():
        service = DatasetCommandService(session)
        operation = service.create_preprocessing_operation(create_command(case))
        service.mark_preprocessing_running(
            MarkPreprocessingRunningCommand(preprocessing_operation_id=operation.id)
        )
    return operation.id


def completion_command(
    case: PreparationCase, operation_id: uuid.UUID
) -> CompletePreprocessingCommand:
    return CompletePreprocessingCommand(
        preprocessing_operation_id=operation_id,
        prepared_data_ref=PublishedPreparedDataDescriptor(
            artifact_ref=f"local://prepared/{case.workflow_id}/{operation_id}/{uuid.uuid4()}/artifact.bin",
            artifact_hash="sha256:" + "b" * 64,
            metadata={"overlap": ["descriptor"], "completion": {"nested": [True]}},
        ),
        completion=PreprocessingCompletionEnvelope(
            schema_version=1,
            preprocessing_summary="synthetic only",
            applied_config={"overlap": ["applied"], "completion": {"nested": [1]}},
            output_metadata={"overlap": ["output"], "completion": {"nested": [1.0]}},
        ),
    )


def test_completion_atomic_flush_rollback_commit_and_namespaces(case: PreparationCase) -> None:
    operation_id = admitted_operation(case)
    command = completion_command(case, operation_id)
    with Session(case.engine) as session:
        service = DatasetCommandService(session)
        completion = service.complete_preprocessing(command)
        artifact = completion.prepared_data_artifact
        assert completion.operation.status == PreprocessingStatus.SUCCEEDED
        assert (
            completion.operation.preprocessing_config == create_command(case).preprocessing_config
        )
        assert completion.operation.metadata["created"] == ("keep",)
        assert completion.operation.applied_config == command.completion.applied_config
        assert completion.operation.output_metadata == command.completion.output_metadata
        assert artifact.metadata == command.prepared_data_ref.metadata
        with Session(case.engine) as observer:
            query = DatasetQueryService(observer)
            assert (
                query.require_preprocessing_operation(operation_id).status
                == PreprocessingStatus.RUNNING
            )
            assert query.get_prepared_data_artifact(artifact.id) is None
        session.rollback()
        query = DatasetQueryService(session)
        assert (
            query.require_preprocessing_operation(operation_id).status
            == PreprocessingStatus.RUNNING
        )
        assert query.find_prepared_data_artifact_by_operation(operation_id) is None
        final = service.complete_preprocessing(command)
        session.commit()
    with Session(case.engine) as observer:
        query = DatasetQueryService(observer)
        assert query.require_preprocessing_operation(operation_id) == final.operation
        assert (
            query.require_prepared_data_artifact(final.prepared_data_artifact.id)
            == final.prepared_data_artifact
        )
        assert (
            query.find_prepared_data_artifact_by_operation(operation_id)
            == final.prepared_data_artifact
        )


def test_completion_requires_running_and_preserves_final_evidence(case: PreparationCase) -> None:
    operation_id, _ = seed_operation(case)
    command = completion_command(case, operation_id)
    with Session(case.engine) as session:
        service = DatasetCommandService(session)
        with pytest.raises(PreprocessingConflictError):
            service.complete_preprocessing(command)
        service.mark_preprocessing_running(
            MarkPreprocessingRunningCommand(preprocessing_operation_id=operation_id)
        )
        final = service.complete_preprocessing(command)
        session.commit()
        for repeated in (command, completion_command(case, operation_id)):
            with pytest.raises(PreprocessingConflictError):
                service.complete_preprocessing(repeated)
        with pytest.raises(PreprocessingConflictError):
            service.fail_preprocessing(
                FailPreprocessingCommand(
                    preprocessing_operation_id=operation_id,
                    error_info=PreprocessingErrorInfo.for_code(
                        PreprocessingFailureCode.EXECUTION_FAILED
                    ),
                )
            )
        with pytest.raises(PreprocessingConflictError):
            service.mark_preprocessing_running(
                MarkPreprocessingRunningCommand(preprocessing_operation_id=operation_id)
            )
        assert (
            DatasetQueryService(session).require_preprocessing_operation(operation_id)
            == final.operation
        )
        assert (
            DatasetQueryService(session).find_prepared_data_artifact_by_operation(operation_id)
            == final.prepared_data_artifact
        )


@pytest.mark.parametrize("corruption", ["workflow", "producer", "envelope", "hash", "metadata"])
def test_completion_revalidates_copied_nested_commands_before_mutation(
    case: PreparationCase, corruption: str
) -> None:
    operation_id = admitted_operation(case)
    good = completion_command(case, operation_id)
    if corruption in {"workflow", "producer"}:
        workflow = uuid.uuid4() if corruption == "workflow" else case.workflow_id
        producer = uuid.uuid4() if corruption == "producer" else operation_id
        descriptor = good.prepared_data_ref.model_copy(
            update={
                "artifact_ref": f"local://prepared/{workflow}/{producer}/{uuid.uuid4()}/artifact.bin"
            }
        )
        bad = good.model_copy(update={"prepared_data_ref": descriptor})
    elif corruption == "hash":
        bad = good.model_copy(
            update={
                "prepared_data_ref": good.prepared_data_ref.model_copy(
                    update={"artifact_hash": "fake"}
                )
            }
        )
    elif corruption == "metadata":
        bad = good.model_copy(
            update={
                "prepared_data_ref": good.prepared_data_ref.model_copy(
                    update={"metadata": {"invalid": float("inf")}}
                )
            }
        )
    else:
        bad = good.model_copy(
            update={"completion": good.completion.model_copy(update={"schema_version": True})}
        )
    with Session(case.engine) as session:
        before = DatasetQueryService(session).require_preprocessing_operation(operation_id)
        with pytest.raises(ValueError):
            DatasetCommandService(session).complete_preprocessing(bad)
        # Caller could commit after a rejected DTO; no partial completion was staged.
        session.commit()
        query = DatasetQueryService(session)
        assert query.require_preprocessing_operation(operation_id) == before
        assert query.find_prepared_data_artifact_by_operation(operation_id) is None


def test_completion_flush_error_propagates_and_caller_rollback_preserves_running(
    case: PreparationCase,
) -> None:
    operation_id = admitted_operation(case)

    def reject_artifact(
        connection: Connection,
        cursor: object,
        statement: str,
        parameters: object,
        context: object,
        executemany: bool,
    ) -> None:
        if statement.startswith("INSERT INTO prepared_data_artifacts"):
            raise OperationalError(
                "synthetic owned artifact insert failure", None, RuntimeError("injected")
            )

    event.listen(case.engine, "before_cursor_execute", reject_artifact)
    try:
        with Session(case.engine) as session:
            with pytest.raises(OperationalError):
                DatasetCommandService(session).complete_preprocessing(
                    completion_command(case, operation_id)
                )
            session.rollback()
    finally:
        event.remove(case.engine, "before_cursor_execute", reject_artifact)
    with Session(case.engine) as observer:
        query = DatasetQueryService(observer)
        assert (
            query.require_preprocessing_operation(operation_id).status
            == PreprocessingStatus.RUNNING
        )
        assert query.find_prepared_data_artifact_by_operation(operation_id) is None


def sqlstate(error: DBAPIError) -> str:
    assert error.orig is not None
    details = error.orig.args[0]
    assert isinstance(details, dict)
    return str(details["C"])


@pytest.mark.parametrize(
    "field", ["workflow_id", "source_dataset_version_id", "plugin_registration_id"]
)
def test_foreign_key_rejects_missing_exact_pins(case: PreparationCase, field: str) -> None:
    bad = create_command(case).model_copy(update={field: uuid.uuid4()})
    with Session(case.engine) as session:
        with pytest.raises(DBAPIError) as raised:
            DatasetCommandService(session).create_preprocessing_operation(bad)
        assert sqlstate(raised.value) == "23503"
        session.rollback()
        assert (
            DatasetQueryService(session).find_preprocessing_operation_by_workflow(case.workflow_id)
            is None
        )


def test_unique_workflow_and_producer_constraints_preserve_first_evidence(
    case: PreparationCase,
) -> None:
    operation_id = admitted_operation(case)
    with Session(case.engine) as session, session.begin():
        first = DatasetCommandService(session).complete_preprocessing(
            completion_command(case, operation_id)
        )
    with Session(case.engine) as session:
        session.add(
            PreprocessingOperation(
                workflow_id=case.workflow_id,
                source_dataset_version_id=case.source_id,
                plugin_registration_id=case.plugin_id,
                preprocessing_config={},
                status=PreprocessingStatus.CREATED,
                started_at=None,
                completed_at=None,
                error_info=None,
                metadata_={},
            )
        )
        with pytest.raises(IntegrityError) as duplicate_operation:
            session.flush()
        assert sqlstate(duplicate_operation.value) == "23505"
        session.rollback()
        descriptor = completion_command(case, operation_id).prepared_data_ref
        session.add(
            PreparedDataArtifact(
                preprocessing_operation_id=operation_id,
                artifact_ref=descriptor.artifact_ref,
                artifact_hash=descriptor.artifact_hash,
                metadata_={},
            )
        )
        with pytest.raises(IntegrityError) as duplicate_artifact:
            session.flush()
        assert sqlstate(duplicate_artifact.value) == "23505"
        session.rollback()
        query = DatasetQueryService(session)
        assert query.require_preprocessing_operation(operation_id) == first.operation
        assert (
            query.find_prepared_data_artifact_by_operation(operation_id)
            == first.prepared_data_artifact
        )


def test_fk_restrict_preserves_owned_workflow_and_source(case: PreparationCase) -> None:
    operation_id, _ = seed_operation(case)
    with Session(case.engine) as session:
        for model, identity in (
            (Workflow, case.workflow_id),
            (DatasetVersion, case.source_id),
            (PluginRegistration, case.plugin_id),
        ):
            with pytest.raises(DBAPIError) as raised:
                session.execute(delete(model).where(model.id == identity))
            assert sqlstate(raised.value) == "23503"
            session.rollback()
        assert (
            DatasetQueryService(session).require_preprocessing_operation(operation_id).status
            == PreprocessingStatus.CREATED
        )


def test_artifact_producer_fk_and_restricted_evidence_deletion(case: PreparationCase) -> None:
    operation_id = admitted_operation(case)
    command = completion_command(case, operation_id)
    with Session(case.engine) as session, session.begin():
        final = DatasetCommandService(session).complete_preprocessing(command)
    with Session(case.engine) as session:
        with pytest.raises(DBAPIError) as restricted:
            session.execute(
                delete(PreprocessingOperation).where(PreprocessingOperation.id == operation_id)
            )
        assert sqlstate(restricted.value) == "23503"
        session.rollback()
        session.add(
            PreparedDataArtifact(
                preprocessing_operation_id=uuid.uuid4(),
                artifact_ref=command.prepared_data_ref.artifact_ref,
                artifact_hash=command.prepared_data_ref.artifact_hash,
                metadata_={},
            )
        )
        with pytest.raises(DBAPIError) as missing_producer:
            session.flush()
        assert sqlstate(missing_producer.value) == "23503"
        session.rollback()
        assert (
            DatasetQueryService(session).require_preprocessing_operation(operation_id)
            == final.operation
        )
        assert (
            DatasetQueryService(session).find_prepared_data_artifact_by_operation(operation_id)
            == final.prepared_data_artifact
        )


def test_concurrent_creation_unique_race_has_one_committed_winner(
    case: PreparationCase, monkeypatch: pytest.MonkeyPatch
) -> None:
    barrier = Barrier(2)
    original = DatasetRepository.find_preprocessing_operation_by_workflow

    def both_absent(
        repository: DatasetRepository, workflow_id: uuid.UUID
    ) -> PreprocessingOperation | None:
        row = original(repository, workflow_id)
        assert row is None
        barrier.wait(timeout=10)
        return row

    monkeypatch.setattr(DatasetRepository, "find_preprocessing_operation_by_workflow", both_absent)

    def create(label: str) -> PreprocessingOperationSnapshot | None:
        with Session(case.engine) as session:
            try:
                with session.begin():
                    return DatasetCommandService(session).create_preprocessing_operation(
                        create_command(case).model_copy(update={"metadata": {"winner": label}})
                    )
            except IntegrityError as error:
                assert sqlstate(error) == "23505"
                return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(create, label) for label in ("first", "second")]
        results = [future.result(timeout=20) for future in futures]
    winners = [r for r in results if r is not None]
    assert len(winners) == 1
    with Session(case.engine) as observer:
        assert (
            DatasetQueryService(observer).require_preprocessing_operation(winners[0].id)
            == winners[0]
        )


@pytest.mark.parametrize("race", ["admission", "completion", "completion_failure"])
def test_concurrent_transitions_preserve_one_final_evidence(
    case: PreparationCase, race: str
) -> None:
    operation_id = seed_operation(case)[0] if race == "admission" else admitted_operation(case)
    barrier = Barrier(2)

    def contend(label: str) -> PreprocessingOperationSnapshot | PreprocessingCompletion | None:
        with Session(case.engine) as session:
            barrier.wait(timeout=10)
            try:
                with session.begin():
                    service = DatasetCommandService(session)
                    if race == "admission":
                        return service.mark_preprocessing_running(
                            MarkPreprocessingRunningCommand(preprocessing_operation_id=operation_id)
                        )
                    if race == "completion_failure" and label == "second":
                        return service.fail_preprocessing(
                            FailPreprocessingCommand(
                                preprocessing_operation_id=operation_id,
                                error_info=PreprocessingErrorInfo.for_code(
                                    PreprocessingFailureCode.EXECUTION_FAILED
                                ),
                            )
                        )
                    return service.complete_preprocessing(completion_command(case, operation_id))
            except PreprocessingConflictError:
                return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(contend, label) for label in ("first", "second")]
        results = [future.result(timeout=20) for future in futures]
    winners = [r for r in results if r is not None]
    assert len(winners) == 1
    winner = winners[0]
    with Session(case.engine) as session:
        query = DatasetQueryService(session)
        if isinstance(winner, PreprocessingCompletion):
            assert query.require_preprocessing_operation(operation_id) == winner.operation
            assert (
                query.find_prepared_data_artifact_by_operation(operation_id)
                == winner.prepared_data_artifact
            )
        else:
            assert query.require_preprocessing_operation(operation_id) == winner
            assert query.find_prepared_data_artifact_by_operation(operation_id) is None


@pytest.mark.parametrize("winner", ["success", "failure"])
def test_stale_finalization_cannot_rewrite_first_evidence(
    case: PreparationCase, winner: str
) -> None:
    operation_id = admitted_operation(case)
    failure = FailPreprocessingCommand(
        preprocessing_operation_id=operation_id,
        error_info=PreprocessingErrorInfo.for_code(PreprocessingFailureCode.EXECUTION_FAILED),
    )
    with Session(case.engine, expire_on_commit=False) as stale:
        cached = stale.get(PreprocessingOperation, operation_id)
        assert cached is not None and cached.status == PreprocessingStatus.RUNNING
        with Session(case.engine) as first, first.begin():
            service = DatasetCommandService(first)
            if winner == "success":
                service.complete_preprocessing(completion_command(case, operation_id))
            else:
                service.fail_preprocessing(failure)
        with pytest.raises(PreprocessingConflictError):
            DatasetCommandService(stale).complete_preprocessing(
                completion_command(case, operation_id)
            )
        with pytest.raises(PreprocessingConflictError):
            DatasetCommandService(stale).fail_preprocessing(failure)
        assert str(cached.status) == (
            PreprocessingStatus.SUCCEEDED.value
            if winner == "success"
            else PreprocessingStatus.FAILED.value
        )
        with Session(case.engine) as observer:
            assert DatasetQueryService(stale).require_preprocessing_operation(
                operation_id
            ) == DatasetQueryService(observer).require_preprocessing_operation(operation_id)


def test_completion_preserves_owned_prior_parent_evidence(case: PreparationCase) -> None:
    def prior_evidence(session: Session) -> tuple[object, ...]:
        workflow = session.get(Workflow, case.workflow_id)
        source = session.get(DatasetVersion, case.source_id)
        plugin = session.get(PluginRegistration, case.plugin_id)
        result = session.scalars(
            select(ValidationResult).where(ValidationResult.workflow_id == case.workflow_id)
        ).one()
        assert workflow is not None and source is not None and plugin is not None
        return (
            workflow.state,
            workflow.lifecycle_config,
            workflow.source_dataset_version_id,
            workflow.plugin_registration_id,
            workflow.quality_gate_policy_id,
            workflow.initiated_by,
            source.manifest_ref,
            source.content_identity,
            source.metadata_,
            plugin.artifact_ref,
            plugin.artifact_hash,
            plugin.status,
            result.id,
            result.valid,
            result.summary,
            result.metadata_,
        )

    with Session(case.engine) as observer:
        before = prior_evidence(observer)
    operation_id = admitted_operation(case)
    with Session(case.engine) as session, session.begin():
        DatasetCommandService(session).complete_preprocessing(
            completion_command(case, operation_id)
        )
    with Session(case.engine) as observer:
        assert prior_evidence(observer) == before
