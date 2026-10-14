"""Offline schema/projection evidence only; synthetic refs prove no file durability."""

import re
import runpy
import uuid
from collections.abc import Callable
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from io import StringIO
from pathlib import Path
from typing import Any, cast

import pytest
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from pydantic import ValidationError
from sqlalchemy import DateTime, Enum, ForeignKeyConstraint, Table, UniqueConstraint
from sqlalchemy.dialects import postgresql
from sqlalchemy.engine import Engine
from sqlalchemy.schema import CreateTable

from ai_lifecycle.dataset.models import PreparedDataArtifact, PreprocessingOperation
from ai_lifecycle.dataset.preprocessing_contracts import (
    PreparedDataArtifactSnapshot,
    PreprocessingCompletion,
    PreprocessingErrorInfo,
    PreprocessingFailureCode,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
)
from ai_lifecycle.dataset.preprocessing_snapshots import (
    to_prepared_data_artifact_snapshot,
    to_preprocessing_operation_snapshot,
)
from ai_lifecycle.evaluation import models as evaluation_models  # noqa: F401
from ai_lifecycle.plugin_management import models as plugin_models  # noqa: F401
from ai_lifecycle.workflow import models as workflow_models  # noqa: F401

ROOT = Path(__file__).resolve().parents[2]
REVISION_PATH = ROOT / "migrations/versions/b62f4e9a730c_create_preprocessing_tables.py"
NOW = datetime(2026, 10, 10, tzinfo=UTC)
WORKFLOW_ID, OPERATION_ID, SOURCE_ID, PLUGIN_ID, PUBLICATION_ID = (
    uuid.UUID(f"bbbbbbbb-bbbb-4bbb-8bbb-{index:012x}") for index in range(1, 6)
)
ARTIFACT_REF = f"local://prepared/{WORKFLOW_ID}/{OPERATION_ID}/{PUBLICATION_ID}/artifact.bin"


@pytest.fixture(autouse=True)
def forbid_database_connections(monkeypatch: pytest.MonkeyPatch) -> None:
    def reject(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("Offline schema tests must never connect to a database")

    monkeypatch.setattr(Engine, "connect", reject)
    monkeypatch.setattr(Engine, "raw_connection", reject)


def operation_row(status: PreprocessingStatus) -> PreprocessingOperation:
    metadata: dict[str, Any] = {"origin": {"nested": ["creation"]}}
    if status == PreprocessingStatus.SUCCEEDED:
        metadata["completion"] = {
            "schema_version": 1,
            "preprocessing_summary": "prepared",
            "applied_config": {"completion": ["applied", {"value": 2}]},
            "output_metadata": {"completion": ["output", {"value": 3}]},
        }
    return PreprocessingOperation(
        id=OPERATION_ID,
        workflow_id=WORKFLOW_ID,
        source_dataset_version_id=SOURCE_ID,
        plugin_registration_id=PLUGIN_ID,
        preprocessing_config={"completion": ["requested", {"value": 1}]},
        status=status,
        started_at=NOW if status != PreprocessingStatus.CREATED else None,
        completed_at=NOW + timedelta(seconds=1)
        if status in {PreprocessingStatus.SUCCEEDED, PreprocessingStatus.FAILED}
        else None,
        error_info=PreprocessingErrorInfo.for_code(
            PreprocessingFailureCode.PREPARATION_FAILED
        ).model_dump(mode="json")
        if status == PreprocessingStatus.FAILED
        else None,
        metadata_=metadata,
    )


def artifact_row() -> PreparedDataArtifact:
    return PreparedDataArtifact(
        id=uuid.uuid4(),
        preprocessing_operation_id=OPERATION_ID,
        artifact_ref=ARTIFACT_REF,
        artifact_hash="sha256:" + "a" * 64,
        created_at=NOW + timedelta(seconds=1),
        metadata_={"completion": ["descriptor", {"value": 4}]},
    )


def normalize_sql(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().removesuffix(";")


def table_ddl_signature(sql: str) -> tuple[str, list[str]]:
    """Compare declarations, ignoring only semantically irrelevant constraint order."""
    name, body = normalize_sql(sql).split("(", 1)
    body = body.removesuffix(")").strip()
    depth, start = 0, 0
    declarations: list[str] = []
    for position, char in enumerate(body):
        if char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == "," and depth == 0:
            declarations.append(body[start:position].strip())
            start = position + 1
    declarations.append(body[start:].strip())
    return name.strip(), sorted(declarations)


def test_additive_revision_matches_postgresql_orm_ddl_offline() -> None:
    """Exercise actual revision operations using Alembic's SQL-only context."""
    revision = runpy.run_path(str(REVISION_PATH))
    assert revision["revision"] == "b62f4e9a730c"
    assert revision["down_revision"] == "e72a9c418b06"
    config = Config()
    config.set_main_option("script_location", str(ROOT / "migrations"))
    scripts = ScriptDirectory.from_config(config)
    assert scripts.get_heads() == ["b62f4e9a730c"]
    assert scripts.get_revision("b62f4e9a730c") is not None

    output = StringIO()
    context = MigrationContext.configure(
        dialect_name="postgresql", opts={"as_sql": True, "output_buffer": output}
    )
    with Operations.context(context):
        revision["upgrade"]()
    emitted = [normalize_sql(sql) for sql in output.getvalue().split(";") if sql.strip()]
    expected = [
        normalize_sql(
            str(CreateTable(cast(Table, model.__table__)).compile(dialect=context.dialect))
        )
        for model in (PreprocessingOperation, PreparedDataArtifact)
    ]
    assert [table_ddl_signature(sql) for sql in emitted] == [
        table_ddl_signature(sql) for sql in expected
    ]
    assert all(sql.startswith("CREATE TABLE ") for sql in emitted)

    output.seek(0)
    output.truncate(0)
    with Operations.context(context):
        revision["downgrade"]()
    assert [normalize_sql(sql) for sql in output.getvalue().split(";") if sql.strip()] == [
        "DROP TABLE prepared_data_artifacts",
        "DROP TABLE preprocessing_operations",
    ]


def test_schema_pins_references_and_limits_official_producer_cardinality() -> None:
    operation = cast(Table, PreprocessingOperation.__table__)
    artifact = cast(Table, PreparedDataArtifact.__table__)
    unique_operation = {
        tuple(column.name for column in constraint.columns)
        for constraint in operation.constraints
        if isinstance(constraint, UniqueConstraint)
    }
    unique_artifact = {
        tuple(column.name for column in constraint.columns)
        for constraint in artifact.constraints
        if isinstance(constraint, UniqueConstraint)
    }
    assert ("workflow_id",) in unique_operation
    assert ("preprocessing_operation_id",) in unique_artifact
    assert {(fk.parent.name, fk.target_fullname, fk.ondelete) for fk in operation.foreign_keys} == {
        ("workflow_id", "workflows.id", "RESTRICT"),
        ("source_dataset_version_id", "dataset_versions.id", "RESTRICT"),
        ("plugin_registration_id", "plugin_registrations.id", "RESTRICT"),
    }
    assert {(fk.parent.name, fk.target_fullname, fk.ondelete) for fk in artifact.foreign_keys} == {
        ("preprocessing_operation_id", "preprocessing_operations.id", "RESTRICT")
    }
    for table in (operation, artifact):
        for constraint in table.constraints:
            if isinstance(constraint, ForeignKeyConstraint):
                # Resolve table-string FKs against registered baseline metadata, no SQL.
                assert all(element.column is not None for element in constraint.elements)
        assert all(isinstance(column.type, postgresql.UUID) for column in table.primary_key)
    assert set(artifact.c.keys()) == {
        "id",
        "preprocessing_operation_id",
        "artifact_ref",
        "artifact_hash",
        "created_at",
        "metadata",
    }
    assert not {"applied_config", "output_metadata", "preprocessing_summary"} & set(
        operation.c.keys()
    )
    assert isinstance(operation.c.status.type, Enum)
    assert operation.c.status.type.enums == [status.value for status in PreprocessingStatus]
    assert not operation.c.status.type.native_enum
    assert operation.c.status.type.create_constraint
    assert operation.c.error_info.nullable
    assert isinstance(operation.c.error_info.type, postgresql.JSONB)
    assert operation.c.error_info.type.none_as_null
    assert not operation.c.preprocessing_config.nullable
    assert not artifact.c.artifact_hash.nullable
    for column in (operation.c.started_at, operation.c.completed_at, artifact.c.created_at):
        assert isinstance(column.type, DateTime)
        assert column.type.timezone


@pytest.mark.parametrize("status", list(PreprocessingStatus))
def test_operation_projection_preserves_all_statuses_and_json_roundtrip(
    status: PreprocessingStatus,
) -> None:
    row = operation_row(status)
    snapshot = to_preprocessing_operation_snapshot(row)
    assert snapshot.status == status
    assert snapshot.id == OPERATION_ID
    assert snapshot.workflow_id == WORKFLOW_ID
    assert snapshot.source_dataset_version_id == SOURCE_ID
    assert snapshot.plugin_registration_id == PLUGIN_ID
    assert snapshot.preprocessing_config == {"completion": ("requested", {"value": 1})}
    assert (
        PreprocessingOperationSnapshot.model_validate_json(snapshot.model_dump_json()) == snapshot
    )
    assert (snapshot.preprocessing_summary is not None) == (status == PreprocessingStatus.SUCCEEDED)


def test_classified_created_failure_does_not_invent_admission() -> None:
    row = operation_row(PreprocessingStatus.FAILED)
    row.started_at = None
    snapshot = to_preprocessing_operation_snapshot(row)
    assert snapshot.started_at is None
    assert snapshot.completed_at is not None
    assert snapshot.error_info == PreprocessingErrorInfo.for_code(
        PreprocessingFailureCode.PREPARATION_FAILED
    )


def test_success_projection_detaches_all_four_json_namespaces() -> None:
    row, artifact = operation_row(PreprocessingStatus.SUCCEEDED), artifact_row()
    original_row, original_artifact = deepcopy(row.metadata_), deepcopy(artifact.metadata_)
    operation = to_preprocessing_operation_snapshot(row)
    descriptor = to_prepared_data_artifact_snapshot(artifact)
    completion = PreprocessingCompletion(operation=operation, prepared_data_artifact=descriptor)
    serialized = completion.model_dump(mode="json")
    assert operation.applied_config == {"completion": ("applied", {"value": 2})}
    assert operation.output_metadata == {"completion": ("output", {"value": 3})}
    assert descriptor.metadata == {"completion": ("descriptor", {"value": 4})}
    assert row.metadata_ == original_row and artifact.metadata_ == original_artifact

    row.preprocessing_config["completion"][1]["value"] = 10
    row.metadata_["origin"]["nested"].append("changed")
    row.metadata_["completion"]["applied_config"]["completion"][1]["value"] = 20
    row.metadata_["completion"]["output_metadata"]["completion"][1]["value"] = 30
    artifact.metadata_["completion"][1]["value"] = 40
    assert completion.model_dump(mode="json") == serialized
    assert PreprocessingCompletion.model_validate_json(completion.model_dump_json()) == completion
    assert (
        PreparedDataArtifactSnapshot.model_validate_json(descriptor.model_dump_json()) == descriptor
    )
    with pytest.raises(TypeError):
        operation.metadata["origin"]["nested"][0] = "mutated"
    with pytest.raises(TypeError):
        descriptor.metadata["completion"][1]["value"] = 50
    serialized["operation"]["metadata"]["completion"]["applied_config"].clear()
    assert operation.applied_config == {"completion": ("applied", {"value": 2})}


@pytest.mark.parametrize(
    "corrupt",
    [
        lambda row: row.metadata_.pop("completion"),
        lambda row: row.metadata_["completion"].update(schema_version=2),
        lambda row: row.metadata_["completion"].update(schema_version=True),
        lambda row: row.metadata_["completion"].update(schema_version="1"),
        lambda row: row.metadata_["completion"].update(extra="discard me"),
        lambda row: row.metadata_["completion"].pop("applied_config"),
        lambda row: row.metadata_["completion"].update(preprocessing_summary=5),
        lambda row: row.metadata_["completion"].update(output_metadata={"value": float("nan")}),
        lambda row: row.metadata_["completion"].update(applied_config={"value": object()}),
        lambda row: setattr(row, "started_at", None),
        lambda row: setattr(row, "completed_at", None),
        lambda row: setattr(row, "completed_at", NOW - timedelta(seconds=1)),
        lambda row: setattr(row, "started_at", NOW.replace(tzinfo=None)),
        lambda row: setattr(row, "error_info", {"code": "raw error", "message": "private path"}),
        lambda row: setattr(row, "preprocessing_config", None),
    ],
)
def test_corrupt_success_evidence_is_rejected_not_repaired(
    corrupt: Callable[[PreprocessingOperation], Any],
) -> None:
    row = operation_row(PreprocessingStatus.SUCCEEDED)
    corrupt(row)
    with pytest.raises(ValidationError):
        to_preprocessing_operation_snapshot(row)


@pytest.mark.parametrize(
    "status", [PreprocessingStatus.CREATED, PreprocessingStatus.RUNNING, PreprocessingStatus.FAILED]
)
def test_non_success_cannot_project_completion_envelope(status: PreprocessingStatus) -> None:
    row = operation_row(status)
    row.metadata_["completion"] = operation_row(PreprocessingStatus.SUCCEEDED).metadata_[
        "completion"
    ]
    with pytest.raises(ValidationError):
        to_preprocessing_operation_snapshot(row)


@pytest.mark.parametrize(
    "changes",
    [
        {"artifact_ref": ARTIFACT_REF.replace(str(OPERATION_ID), str(uuid.uuid4()))},
        {"artifact_ref": "local://staging/not-official/output.bin"},
        {"artifact_hash": "sha256:" + "A" * 64},
        {"created_at": NOW.replace(tzinfo=None)},
        {"metadata_": {"unsupported": object()}},
    ],
)
def test_corrupt_artifact_projection_rejects_invalid_evidence(changes: dict[str, Any]) -> None:
    row = artifact_row()
    for field, value in changes.items():
        setattr(row, field, value)
    with pytest.raises(ValidationError):
        to_prepared_data_artifact_snapshot(row)
