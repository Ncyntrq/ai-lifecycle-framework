"""Unit tests for Model Lifecycle pure DTOs, snapshots, errors, and service contracts."""

import uuid
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import Any, cast
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from ai_lifecycle.dataset import (
    PreparedDataArtifactSnapshot,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
)
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.domain_contract import ArtifactDescriptor, PluginCapability
from ai_lifecycle.model_lifecycle import (
    CompleteTrainingRunCommand,
    CreateTrainingRunCommand,
    DuplicateModelVersionError,
    FailTrainingRunCommand,
    MarkTrainingRunningCommand,
    ModelLifecycleCommandService,
    ModelLifecycleQueryService,
    ModelRegistrationErrorInfo,
    ModelRegistrationFailureCode,
    ModelRegistrationNotEligibleError,
    ModelVersionNotFoundError,
    ModelVersionSnapshot,
    ProducedModelArtifactEvidence,
    PublishedModelArtifactDescriptor,
    RegisterModelVersionCommand,
    TrainingCompletionEnvelope,
    TrainingConflictError,
    TrainingErrorInfo,
    TrainingFailureCode,
    TrainingInputProvenanceError,
    TrainingRunNotFoundError,
    TrainingRunSnapshot,
    TrainingRunStatus,
    published_model_identity,
)
from ai_lifecycle.model_lifecycle import service as model_service_module
from ai_lifecycle.model_lifecycle.models import ModelVersion, TrainingRun
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot

WORKFLOW_ID, RUN_ID, SOURCE_ID, PLUGIN_ID, ARTIFACT_ID, OP_ID, PREP_ART_ID = (
    uuid.UUID(f"bbbbbbbb-bbbb-4bbb-8bbb-{index:012x}") for index in range(1, 8)
)
NOW = datetime.now(UTC)
CANONICAL_MODEL_REF = f"local://models/{WORKFLOW_ID}/{RUN_ID}/{ARTIFACT_ID}/model.bin"
STAGING_MODEL_REF = f"local://staging/{WORKFLOW_ID}/{RUN_ID}/{ARTIFACT_ID}/model.bin"
SHA256_A = "sha256:" + "a" * 64


def run_payload(status: TrainingRunStatus = TrainingRunStatus.CREATED) -> dict[str, Any]:
    return {
        "id": RUN_ID,
        "workflow_id": WORKFLOW_ID,
        "source_dataset_version_id": SOURCE_ID,
        "prepared_data_artifact_id": None,
        "plugin_registration_id": PLUGIN_ID,
        "training_config": {"epochs": 5, "nested": [1, {"completion": "allowed"}]},
        "metadata": {"origin": {"nested": ["created"]}},
        "status": status,
        "started_at": None if status == TrainingRunStatus.CREATED else NOW,
        "completed_at": NOW + timedelta(seconds=1)
        if status in {TrainingRunStatus.SUCCEEDED, TrainingRunStatus.FAILED}
        else None,
        "error_info": TrainingErrorInfo.for_code(TrainingFailureCode.EXECUTION_FAILED)
        if status == TrainingRunStatus.FAILED
        else None,
    }


def success_run_snapshot() -> TrainingRunSnapshot:
    payload = run_payload(TrainingRunStatus.SUCCEEDED)
    artifact = {
        "artifact_ref": STAGING_MODEL_REF,
        "artifact_hash": SHA256_A,
        "metadata": {"format": "weights-v1"},
    }
    envelope = {
        "schema_version": 1,
        "training_summary": "converged in 5 epochs",
        "training_metrics": {"loss": 0.125, "train_accuracy": 0.95},
        "output_metadata": {"device": "cpu", "history": [0.5, 0.125]},
        "produced_model_artifact": artifact,
    }
    payload["metadata"]["completion"] = deepcopy(envelope)
    payload.update(
        training_summary=envelope["training_summary"],
        training_metrics=deepcopy(envelope["training_metrics"]),
        output_metadata=deepcopy(envelope["output_metadata"]),
        produced_model_artifact=deepcopy(artifact),
    )
    return TrainingRunSnapshot.model_validate(payload)


def test_commands_detach_and_recursively_freeze_nested_payloads() -> None:
    config: dict[str, Any] = {"epochs": 10, "layers": [16, {"activation": "relu"}]}
    meta: dict[str, Any] = {"tags": ["cv", {"seed": 42}]}
    cmd = CreateTrainingRunCommand(
        workflow_id=WORKFLOW_ID,
        source_dataset_version_id=SOURCE_ID,
        prepared_data_artifact_id=PREP_ART_ID,
        plugin_registration_id=PLUGIN_ID,
        training_config=config,
        metadata=meta,
    )
    config["layers"][1]["activation"] = "mutated"
    meta["tags"].append("mutated")
    assert cmd.training_config["layers"][1]["activation"] == "relu"
    assert cmd.metadata["tags"] == ("cv", {"seed": 42})
    with pytest.raises(TypeError):
        cmd.training_config["epochs"] = 99  # type: ignore[index]
    with pytest.raises(TypeError):
        cmd.metadata["tags"][1]["seed"] = 0
    assert CreateTrainingRunCommand.model_validate_json(cmd.model_dump_json()) == cmd


def test_create_command_reserves_only_top_level_completion_metadata_key() -> None:
    base: dict[str, Any] = {
        "workflow_id": WORKFLOW_ID,
        "source_dataset_version_id": SOURCE_ID,
        "plugin_registration_id": PLUGIN_ID,
        "training_config": {},
    }
    with pytest.raises(ValidationError, match="reserved"):
        CreateTrainingRunCommand(**base, metadata={"completion": {}})
    nested = CreateTrainingRunCommand(**base, metadata={"nested": {"completion": 1}})
    assert nested.metadata["nested"]["completion"] == 1


@pytest.mark.parametrize(
    "bad_metrics",
    [
        {"loss": float("nan")},
        {"loss": float("inf")},
        {"loss": float("-inf")},
        {"loss": True},
        {"": 0.5},
        {"   ": 0.5},
        {"loss": "0.5"},
    ],
)
def test_completion_envelope_rejects_invalid_metrics(bad_metrics: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        TrainingCompletionEnvelope.model_validate(
            {
                "schema_version": 1,
                "training_summary": "ok",
                "training_metrics": bad_metrics,
                "output_metadata": {},
                "produced_model_artifact": {"artifact_ref": STAGING_MODEL_REF},
            }
        )


@pytest.mark.parametrize("bad_version", [True, 1.0, "1", 2, 0])
def test_completion_envelope_requires_strict_integer_version_one(bad_version: Any) -> None:
    with pytest.raises(ValidationError):
        TrainingCompletionEnvelope.model_validate(
            {
                "schema_version": bad_version,
                "training_summary": "ok",
                "training_metrics": {"loss": 0.1},
                "output_metadata": {},
                "produced_model_artifact": {"artifact_ref": STAGING_MODEL_REF},
            }
        )


def test_complete_command_accepts_domain_artifact_descriptor_and_freezes_metrics() -> None:
    descriptor = ArtifactDescriptor(
        artifact_ref=STAGING_MODEL_REF,
        artifact_hash=SHA256_A,
        metadata={"nested": [1, 2]},
    )
    cmd = CompleteTrainingRunCommand(
        training_run_id=RUN_ID,
        training_summary="trained",
        training_metrics={"loss": 1, "acc": 0.9},
        output_metadata={"epochs_ran": 3},
        produced_model_artifact=descriptor,
    )
    assert isinstance(cmd.produced_model_artifact, ProducedModelArtifactEvidence)
    assert cmd.training_metrics["loss"] == 1.0
    assert type(cmd.training_metrics["loss"]) is float
    with pytest.raises(TypeError):
        cmd.training_metrics["loss"] = 2.0  # type: ignore[index]
    envelope = cmd.to_envelope()
    assert CompleteTrainingRunCommand.from_envelope(RUN_ID, envelope) == cmd

    # CORE-16: to_artifact_descriptor() emits deep plain JSON dicts (no MappingProxyType).
    import json
    from types import MappingProxyType

    nested_evidence = ProducedModelArtifactEvidence(
        artifact_ref=STAGING_MODEL_REF,
        artifact_hash=SHA256_A,
        metadata={"nested": [{"k": "v"}]},
    )
    as_desc = nested_evidence.to_artifact_descriptor()
    assert type(as_desc.metadata) is dict
    assert not isinstance(as_desc.metadata["nested"][0], MappingProxyType)
    assert type(as_desc.metadata["nested"]) is list
    assert json.loads(json.dumps(as_desc.metadata)) == {"nested": [{"k": "v"}]}
    as_desc.metadata["nested"][0]["k"] = "changed"
    assert nested_evidence.metadata["nested"][0]["k"] == "v"


@pytest.mark.parametrize("code", list(TrainingFailureCode))
def test_training_error_info_enforces_fixed_safe_messages(code: TrainingFailureCode) -> None:
    info = TrainingErrorInfo.for_code(code)
    assert TrainingErrorInfo.model_validate_json(info.model_dump_json()) == info
    with pytest.raises(ValidationError, match="safe message"):
        TrainingErrorInfo(code=code, message="raw traceback / secret path")


@pytest.mark.parametrize("code", list(ModelRegistrationFailureCode))
def test_registration_error_info_enforces_fixed_safe_messages(
    code: ModelRegistrationFailureCode,
) -> None:
    info = ModelRegistrationErrorInfo.for_code(code)
    assert ModelRegistrationErrorInfo.model_validate_json(info.model_dump_json()) == info
    with pytest.raises(ValidationError, match="safe message"):
        ModelRegistrationErrorInfo(code=code, message="filesystem leak")


@pytest.mark.parametrize("status", list(TrainingRunStatus))
def test_training_run_snapshot_roundtrips_all_statuses(status: TrainingRunStatus) -> None:
    snap = (
        success_run_snapshot()
        if status == TrainingRunStatus.SUCCEEDED
        else TrainingRunSnapshot.model_validate(run_payload(status))
    )
    assert TrainingRunSnapshot.model_validate_json(snap.model_dump_json()) == snap


@pytest.mark.parametrize(
    "status,change",
    [
        (TrainingRunStatus.CREATED, {"started_at": NOW}),
        (TrainingRunStatus.RUNNING, {"started_at": None}),
        (TrainingRunStatus.RUNNING, {"completed_at": NOW}),
        (TrainingRunStatus.FAILED, {"error_info": None}),
        (TrainingRunStatus.FAILED, {"completed_at": None}),
        (TrainingRunStatus.CREATED, {"metadata": {"completion": {}}}),
        (TrainingRunStatus.SUCCEEDED, {}),
        (TrainingRunStatus.SUCCEEDED, {"started_at": NOW + timedelta(seconds=10)}),
    ],
)
def test_training_run_snapshot_rejects_inconsistent_state_evidence(
    status: TrainingRunStatus, change: dict[str, Any]
) -> None:
    with pytest.raises(ValidationError):
        TrainingRunSnapshot.model_validate({**run_payload(status), **change})


@pytest.mark.parametrize(
    "bad_ref",
    [
        CANONICAL_MODEL_REF.replace("models", "prepared"),
        CANONICAL_MODEL_REF.replace("models", "staging"),
        CANONICAL_MODEL_REF.replace("model.bin", "artifact.bin"),
        CANONICAL_MODEL_REF.replace("model.bin", "../model.bin"),
        CANONICAL_MODEL_REF.replace(str(RUN_ID), str(RUN_ID).upper()),
        "fake://models/out.bin",
    ],
)
def test_published_model_descriptor_and_version_reject_non_canonical_refs(bad_ref: str) -> None:
    with pytest.raises(ValidationError):
        PublishedModelArtifactDescriptor(artifact_ref=bad_ref, artifact_hash=SHA256_A)
    with pytest.raises(ValidationError):
        ModelVersionSnapshot(
            id=uuid.uuid4(),
            training_run_id=RUN_ID,
            model_artifact_ref=bad_ref,
            model_artifact_hash=SHA256_A,
            created_at=NOW,
        )


def test_model_version_registration_command_and_snapshot_require_exact_producer() -> None:
    pub = PublishedModelArtifactDescriptor(
        artifact_ref=CANONICAL_MODEL_REF,
        artifact_hash=SHA256_A,
        metadata={"arch": "linear-cv"},
    )
    assert published_model_identity(CANONICAL_MODEL_REF) == (WORKFLOW_ID, RUN_ID, ARTIFACT_ID)
    cmd = RegisterModelVersionCommand.from_published(RUN_ID, pub)
    assert cmd.model_artifact_ref == CANONICAL_MODEL_REF
    with pytest.raises(ValidationError, match="exact TrainingRun"):
        RegisterModelVersionCommand.from_published(uuid.uuid4(), pub)

    snap = ModelVersionSnapshot(
        id=uuid.uuid4(),
        training_run_id=RUN_ID,
        model_artifact_ref=CANONICAL_MODEL_REF,
        model_artifact_hash=SHA256_A,
        created_at=NOW,
        metadata={"arch": "linear-cv"},
    )
    assert ModelVersionSnapshot.model_validate_json(snap.model_dump_json()) == snap
    with pytest.raises(ValidationError, match="producing TrainingRun"):
        ModelVersionSnapshot(
            id=uuid.uuid4(),
            training_run_id=uuid.uuid4(),
            model_artifact_ref=CANONICAL_MODEL_REF,
            model_artifact_hash=SHA256_A,
            created_at=NOW,
        )


def test_command_and_query_service_invariants_in_memory(monkeypatch: pytest.MonkeyPatch) -> None:
    runs: dict[uuid.UUID, TrainingRun] = {}
    versions: dict[uuid.UUID, ModelVersion] = {}

    class FakeRunRepo:
        def __init__(self, _session: Session) -> None:
            pass

        def add(self, row: TrainingRun) -> None:
            runs[row.id] = row

        def get(self, run_id: uuid.UUID) -> TrainingRun | None:
            return runs.get(run_id)

        def get_for_update(self, run_id: uuid.UUID) -> TrainingRun | None:
            return runs.get(run_id)

        def find_by_workflow(self, workflow_id: uuid.UUID) -> TrainingRun | None:
            return next((r for r in runs.values() if r.workflow_id == workflow_id), None)

    class FakeVersionRepo:
        def __init__(self, _session: Session) -> None:
            pass

        def add(self, row: ModelVersion) -> None:
            versions[row.id] = row

        def get(self, version_id: uuid.UUID) -> ModelVersion | None:
            return versions.get(version_id)

        def find_by_training_run(self, run_id: uuid.UUID) -> ModelVersion | None:
            return next((v for v in versions.values() if v.training_run_id == run_id), None)

    prep_ref = f"local://prepared/{WORKFLOW_ID}/{OP_ID}/{PREP_ART_ID}/artifact.bin"
    good_op = PreprocessingOperationSnapshot(
        id=OP_ID,
        workflow_id=WORKFLOW_ID,
        source_dataset_version_id=SOURCE_ID,
        plugin_registration_id=PLUGIN_ID,
        preprocessing_config={},
        status=PreprocessingStatus.SUCCEEDED,
        started_at=NOW,
        completed_at=NOW,
        error_info=None,
        metadata={
            "completion": {
                "schema_version": 1,
                "preprocessing_summary": "ok",
                "applied_config": {},
                "output_metadata": {},
            }
        },
        preprocessing_summary="ok",
        applied_config={},
        output_metadata={},
    )
    good_art = PreparedDataArtifactSnapshot(
        id=PREP_ART_ID,
        preprocessing_operation_id=OP_ID,
        artifact_ref=prep_ref,
        artifact_hash=SHA256_A,
        created_at=NOW,
    )

    class FakeDatasetQuery:
        def __init__(self, _session: Session) -> None:
            pass

        def require_dataset_version(self, dv_id: uuid.UUID) -> DatasetVersionSnapshot:
            return DatasetVersionSnapshot(
                id=dv_id,
                dataset_id=uuid.uuid4(),
                version=1,
                manifest_ref="local://datasets/ds/v1/manifest.json",
                content_identity=SHA256_A,
                created_at=NOW,
                created_by=uuid.uuid4(),
                metadata={},
            )

        def get_prepared_data_artifact(
            self, art_id: uuid.UUID
        ) -> PreparedDataArtifactSnapshot | None:
            return good_art if art_id == PREP_ART_ID else None

        def get_preprocessing_operation(
            self, op_id: uuid.UUID
        ) -> PreprocessingOperationSnapshot | None:
            return good_op if op_id == OP_ID else None

    class FakePluginQuery:
        def __init__(self, _session: Session) -> None:
            pass

        def require_registration(self, reg_id: uuid.UUID) -> PluginRegistrationSnapshot:
            return PluginRegistrationSnapshot(
                id=reg_id,
                plugin_id="cv",
                version="1.0.0",
                name="CV",
                domain_type="cv",
                capabilities=frozenset({PluginCapability.TRAINING}),
                artifact_ref="python://cv:plugin",
                artifact_hash=SHA256_A,
                registration_metadata={},
                validation_status=PluginValidationStatus.VALID,
                status=PluginStatus.ACTIVE,
                registered_at=NOW,
                registered_by=uuid.uuid4(),
            )

    monkeypatch.setattr(model_service_module, "TrainingRunRepository", FakeRunRepo)
    monkeypatch.setattr(model_service_module, "ModelVersionRepository", FakeVersionRepo)
    monkeypatch.setattr(model_service_module, "DatasetQueryService", FakeDatasetQuery)
    monkeypatch.setattr(model_service_module, "PluginRegistryQueryService", FakePluginQuery)

    fake_session = cast(Session, MagicMock())
    commands = ModelLifecycleCommandService(fake_session)
    queries = ModelLifecycleQueryService(fake_session)

    # Reject missing PreparedDataArtifact provenance
    with pytest.raises(TrainingInputProvenanceError):
        commands.create_training_run(
            CreateTrainingRunCommand(
                workflow_id=WORKFLOW_ID,
                source_dataset_version_id=SOURCE_ID,
                prepared_data_artifact_id=uuid.uuid4(),
                plugin_registration_id=PLUGIN_ID,
                training_config={},
            )
        )

    # Reject mismatched source_dataset_version_id on PreparedDataArtifact
    with pytest.raises(TrainingInputProvenanceError):
        commands.create_training_run(
            CreateTrainingRunCommand(
                workflow_id=WORKFLOW_ID,
                source_dataset_version_id=uuid.uuid4(),
                prepared_data_artifact_id=PREP_ART_ID,
                plugin_registration_id=PLUGIN_ID,
                training_config={},
            )
        )

    created = commands.create_training_run(
        CreateTrainingRunCommand(
            workflow_id=WORKFLOW_ID,
            source_dataset_version_id=SOURCE_ID,
            prepared_data_artifact_id=PREP_ART_ID,
            plugin_registration_id=PLUGIN_ID,
            training_config={"lr": 0.01},
        )
    )
    assert created.status == TrainingRunStatus.CREATED
    assert queries.find_training_run_by_workflow(WORKFLOW_ID) == created

    # Duplicate workflow_id rejected
    with pytest.raises(TrainingConflictError):
        commands.create_training_run(
            CreateTrainingRunCommand(
                workflow_id=WORKFLOW_ID,
                source_dataset_version_id=SOURCE_ID,
                plugin_registration_id=PLUGIN_ID,
                training_config={},
            )
        )

    # Cannot register ModelVersion before SUCCEEDED
    ref_for_created = f"local://models/{WORKFLOW_ID}/{created.id}/{ARTIFACT_ID}/model.bin"
    with pytest.raises(ModelRegistrationNotEligibleError):
        commands.register_model_version(
            RegisterModelVersionCommand(
                training_run_id=created.id,
                model_artifact_ref=ref_for_created,
                model_artifact_hash=SHA256_A,
            )
        )

    # Unadmitted CREATED run rejects EXECUTION_FAILED code
    with pytest.raises(TrainingConflictError):
        commands.fail_training_run(
            FailTrainingRunCommand(
                training_run_id=created.id,
                error_info=TrainingErrorInfo.for_code(TrainingFailureCode.EXECUTION_FAILED),
            )
        )

    running = commands.mark_training_running(MarkTrainingRunningCommand(training_run_id=created.id))
    assert running.status == TrainingRunStatus.RUNNING

    succeeded = commands.complete_training_run(
        CompleteTrainingRunCommand(
            training_run_id=created.id,
            training_summary="done",
            training_metrics={"loss": 0.05},
            output_metadata={"steps": 10},
            produced_model_artifact=ArtifactDescriptor(
                artifact_ref=f"local://staging/{WORKFLOW_ID}/{created.id}/{ARTIFACT_ID}/model.bin",
                artifact_hash=SHA256_A,
            ),
        )
    )
    assert succeeded.status == TrainingRunStatus.SUCCEEDED

    # Wrong workflow_id in ref rejected on register_model_version
    wrong_wf_ref = f"local://models/{uuid.uuid4()}/{created.id}/{ARTIFACT_ID}/model.bin"
    with pytest.raises(ModelRegistrationNotEligibleError):
        commands.register_model_version(
            RegisterModelVersionCommand(
                training_run_id=created.id,
                model_artifact_ref=wrong_wf_ref,
                model_artifact_hash=SHA256_A,
            )
        )

    version = commands.register_model_version(
        RegisterModelVersionCommand(
            training_run_id=created.id,
            model_artifact_ref=ref_for_created,
            model_artifact_hash=SHA256_A,
            metadata={"registered": True},
        )
    )
    assert queries.require_model_version(version.id) == version
    assert queries.find_model_version_by_training_run(created.id) == version

    with pytest.raises(DuplicateModelVersionError):
        commands.register_model_version(
            RegisterModelVersionCommand(
                training_run_id=created.id,
                model_artifact_ref=ref_for_created,
                model_artifact_hash=SHA256_A,
            )
        )

    with pytest.raises(TrainingRunNotFoundError):
        queries.require_training_run(uuid.uuid4())
    with pytest.raises(ModelVersionNotFoundError):
        queries.require_model_version(uuid.uuid4())
