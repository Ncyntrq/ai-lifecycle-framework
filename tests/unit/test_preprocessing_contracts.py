import uuid
from collections.abc import Mapping
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any

import pytest
from pydantic import ValidationError

from ai_lifecycle.dataset.preprocessing_contracts import (
    CompletePreprocessingCommand,
    CreatePreprocessingOperationCommand,
    PreparedDataArtifactSnapshot,
    PreprocessingCompletion,
    PreprocessingCompletionEnvelope,
    PreprocessingErrorInfo,
    PreprocessingFailureCode,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
    PublishedPreparedDataDescriptor,
)
from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.plugin_management.schemas import (
    PluginRegistrationSnapshot,
    ResolvePluginCapabilityCommand,
)
from ai_lifecycle.plugin_management.verification_contracts import PluginCapabilityVerificationInput
from ai_lifecycle.workflow.preprocessing_contracts import (
    PreprocessingExecutionOutcome,
    _same_json_value,
)
from ai_lifecycle.workflow.schemas import LifecycleConfig, WorkflowFailureReason, WorkflowSnapshot
from ai_lifecycle.workflow.state import WorkflowState

WORKFLOW_ID, OPERATION_ID, SOURCE_ID, PLUGIN_ID, PUBLICATION_ID = (
    uuid.UUID(f"aaaaaaaa-aaaa-4aaa-8aaa-{index:012x}") for index in range(1, 6)
)
NOW = datetime.now(UTC)
CANONICAL_REF = f"local://prepared/{WORKFLOW_ID}/{OPERATION_ID}/{PUBLICATION_ID}/artifact.bin"


def operation_payload(status: PreprocessingStatus = PreprocessingStatus.CREATED) -> dict[str, Any]:
    return {
        "id": OPERATION_ID,
        "workflow_id": WORKFLOW_ID,
        "source_dataset_version_id": SOURCE_ID,
        "plugin_registration_id": PLUGIN_ID,
        "preprocessing_config": {"requested": [1, {"completion": "domain config"}]},
        "metadata": {"origin": {"nested": ["creation"]}},
        "status": status,
        "started_at": None if status == PreprocessingStatus.CREATED else NOW,
        "completed_at": NOW
        if status in {PreprocessingStatus.SUCCEEDED, PreprocessingStatus.FAILED}
        else None,
        "error_info": PreprocessingErrorInfo.for_code(PreprocessingFailureCode.PREPARATION_FAILED)
        if status == PreprocessingStatus.FAILED
        else None,
    }


def success_operation() -> PreprocessingOperationSnapshot:
    payload = operation_payload(PreprocessingStatus.SUCCEEDED)
    payload.update(
        preprocessing_summary="prepared",
        applied_config={"applied": [2, {"completion": "applied domain key"}]},
        output_metadata={"completion": {"nested": ["output"]}},
    )
    payload["metadata"]["completion"] = {
        "schema_version": 1,
        "preprocessing_summary": payload["preprocessing_summary"],
        "applied_config": payload["applied_config"],
        "output_metadata": payload["output_metadata"],
    }
    return PreprocessingOperationSnapshot.model_validate(payload)


def artifact_snapshot() -> PreparedDataArtifactSnapshot:
    return PreparedDataArtifactSnapshot(
        id=uuid.uuid4(),
        preprocessing_operation_id=OPERATION_ID,
        created_at=NOW,
        artifact_ref=CANONICAL_REF,
        artifact_hash="sha256:" + "a" * 64,
        metadata={"completion": {"nested": ["descriptor"]}},
    )


def workflow_snapshot(
    failed: bool = False, *, preprocessing_config: dict[str, Any] | None = None
) -> WorkflowSnapshot:
    return WorkflowSnapshot(
        id=WORKFLOW_ID,
        source_dataset_version_id=SOURCE_ID,
        evaluation_dataset_version_id=uuid.uuid4(),
        plugin_registration_id=PLUGIN_ID,
        quality_gate_policy_id=uuid.uuid4(),
        initiated_by=uuid.uuid4(),
        lifecycle_config={
            "validation_config": {},
            "training_config": {},
            "evaluation_config": {},
            "preprocessing_config": preprocessing_config,
        },
        state=WorkflowState.FAILED if failed else WorkflowState.IN_PROGRESS,
        created_at=NOW,
        started_at=NOW,
        completed_at=NOW if failed else None,
        failure_reason=WorkflowFailureReason(
            stage="PREPROCESSING",
            **PreprocessingErrorInfo.for_code(
                PreprocessingFailureCode.PREPARATION_FAILED
            ).model_dump(),
        )
        if failed
        else None,
    )


@pytest.mark.parametrize("config,enabled", [(None, False), ({}, True)])
def test_optional_configuration_retains_none_vs_empty_meaning(
    config: dict[str, Any] | None, enabled: bool
) -> None:
    lifecycle = LifecycleConfig(
        validation_config={}, training_config={}, evaluation_config={}, preprocessing_config=config
    )
    assert lifecycle.preprocessing_enabled is enabled
    payload = operation_payload()
    creation = {
        key: payload[key]
        for key in (
            "workflow_id",
            "source_dataset_version_id",
            "plugin_registration_id",
            "metadata",
        )
    }
    if config is None:
        with pytest.raises(ValidationError):
            CreatePreprocessingOperationCommand.model_validate(
                {**creation, "preprocessing_config": None}
            )
    else:
        assert (
            CreatePreprocessingOperationCommand(
                **creation, preprocessing_config=config
            ).preprocessing_config
            == {}
        )


def test_commands_detach_and_recursively_freeze_domain_data() -> None:
    payload = operation_payload()
    command = CreatePreprocessingOperationCommand.model_validate(
        {
            key: payload[key]
            for key in (
                "workflow_id",
                "source_dataset_version_id",
                "plugin_registration_id",
                "preprocessing_config",
                "metadata",
            )
        }
    )
    payload["metadata"]["origin"]["nested"].append("changed")
    payload["preprocessing_config"]["requested"][1]["completion"] = "changed"
    assert command.metadata["origin"]["nested"] == ("creation",)
    assert command.preprocessing_config["requested"][1]["completion"] == "domain config"
    with pytest.raises(TypeError):
        command.metadata["new"] = 1  # type: ignore[index]
    with pytest.raises(TypeError):
        command.metadata["origin"]["new"] = 1
    assert (
        CreatePreprocessingOperationCommand.model_validate_json(command.model_dump_json())
        == command
    )


@pytest.mark.parametrize("invalid", [float("nan"), float("inf"), b"bytes", {1, 2}, object()])
def test_metadata_rejects_non_finite_or_non_json_values(invalid: Any) -> None:
    with pytest.raises(ValidationError):
        PublishedPreparedDataDescriptor(
            artifact_ref=CANONICAL_REF,
            artifact_hash="sha256:" + "a" * 64,
            metadata={"nested": [invalid]},
        )


def test_creation_reserves_only_top_level_completion_key() -> None:
    payload = operation_payload()
    creation = {
        key: payload[key]
        for key in (
            "workflow_id",
            "source_dataset_version_id",
            "plugin_registration_id",
            "preprocessing_config",
        )
    }
    with pytest.raises(ValidationError, match="reserved"):
        CreatePreprocessingOperationCommand(**creation, metadata={"completion": None})
    assert CreatePreprocessingOperationCommand(**creation, metadata={"domain": {"completion": 1}})
    copied = CreatePreprocessingOperationCommand(**creation).model_copy(
        update={"metadata": {"completion": {}}}
    )
    with pytest.raises(ValidationError, match="reserved"):
        CreatePreprocessingOperationCommand.model_validate(copied)


@pytest.mark.parametrize(
    "change",
    [
        {"schema_version": True},
        {"schema_version": 1.0},
        {"schema_version": "1"},
        {"schema_version": 2},
        {"extra": 1},
        {"preprocessing_summary": 4},
        {"applied_config": None},
        {"output_metadata": {1: "invalid key"}},
    ],
)
def test_completion_envelope_rejects_malformed_evidence(change: dict[str, Any]) -> None:
    payload = {
        "schema_version": 1,
        "preprocessing_summary": "done",
        "applied_config": {},
        "output_metadata": {},
    }
    with pytest.raises(ValidationError):
        PreprocessingCompletionEnvelope.model_validate({**payload, **change})


def test_completion_envelope_requires_all_fields() -> None:
    with pytest.raises(ValidationError):
        PreprocessingCompletionEnvelope.model_validate({"schema_version": 1})


@pytest.mark.parametrize("status", list(PreprocessingStatus))
def test_snapshot_status_and_completion_evidence(status: PreprocessingStatus) -> None:
    snapshot = (
        success_operation()
        if status == PreprocessingStatus.SUCCEEDED
        else (PreprocessingOperationSnapshot.model_validate(operation_payload(status)))
    )
    assert (
        PreprocessingOperationSnapshot.model_validate_json(snapshot.model_dump_json()) == snapshot
    )
    if status == PreprocessingStatus.FAILED:
        payload = operation_payload(status)
        payload["started_at"] = None
        assert PreprocessingOperationSnapshot.model_validate(payload).started_at is None


@pytest.mark.parametrize(
    "status,change",
    [
        (PreprocessingStatus.CREATED, {"started_at": NOW}),
        (PreprocessingStatus.RUNNING, {"started_at": None}),
        (PreprocessingStatus.RUNNING, {"completed_at": NOW}),
        (PreprocessingStatus.FAILED, {"error_info": None}),
        (PreprocessingStatus.FAILED, {"completed_at": None}),
        (PreprocessingStatus.CREATED, {"metadata": {"completion": {}}}),
        (PreprocessingStatus.SUCCEEDED, {}),
    ],
)
def test_snapshot_rejects_impossible_evidence(
    status: PreprocessingStatus, change: dict[str, Any]
) -> None:
    with pytest.raises(ValidationError):
        PreprocessingOperationSnapshot.model_validate({**operation_payload(status), **change})


def test_success_keeps_requested_applied_output_and_descriptor_separate() -> None:
    completion = PreprocessingCompletion(
        operation=success_operation(), prepared_data_artifact=artifact_snapshot()
    )
    restored = PreprocessingCompletion.model_validate_json(completion.model_dump_json())
    assert restored == completion
    assert restored.operation.preprocessing_config != restored.operation.applied_config
    assert restored.operation.output_metadata["completion"]["nested"] == ("output",)  # type: ignore[index]
    assert restored.prepared_data_artifact.metadata["completion"]["nested"] == ("descriptor",)
    with pytest.raises(TypeError):
        restored.operation.metadata["completion"]["output_metadata"]["completion"]["nested"][0] = (
            "edit"
        )
    payload = restored.operation.model_dump()
    payload["applied_config"] = {"corrupt": True}
    with pytest.raises(ValidationError, match="Projected"):
        PreprocessingOperationSnapshot.model_validate(payload)


@pytest.mark.parametrize(
    "ref",
    [
        CANONICAL_REF.replace("prepared", "staging"),
        CANONICAL_REF + "?alias=1",
        CANONICAL_REF + "#alias",
        CANONICAL_REF.replace("artifact.bin", "../artifact.bin"),
        CANONICAL_REF.replace("artifact.bin", "artifact.bin.part"),
        "fake://prepared/output",
        CANONICAL_REF.replace(str(OPERATION_ID), str(OPERATION_ID).upper()),
        CANONICAL_REF.replace(str(OPERATION_ID), "%2f" + str(OPERATION_ID)),
    ],
)
def test_completion_accepts_only_canonical_published_references(ref: str) -> None:
    with pytest.raises(ValidationError):
        PublishedPreparedDataDescriptor(artifact_ref=ref, artifact_hash="sha256:" + "a" * 64)


def test_completion_rejects_wrong_producer_and_unsafe_constructed_descriptor() -> None:
    operation = success_operation()
    envelope = PreprocessingCompletionEnvelope.model_validate(operation.metadata["completion"])
    with pytest.raises(ValidationError, match="exact operation"):
        CompletePreprocessingCommand(
            preprocessing_operation_id=uuid.uuid4(),
            prepared_data_ref=PublishedPreparedDataDescriptor.model_validate(
                artifact_snapshot().model_dump(
                    exclude={"id", "created_at", "preprocessing_operation_id"}
                )
            ),
            completion=envelope,
        )
    unsafe = PublishedPreparedDataDescriptor.model_construct(
        artifact_ref=CANONICAL_REF, artifact_hash="fabricated", metadata={}
    )
    with pytest.raises(ValidationError, match="SHA-256"):
        CompletePreprocessingCommand(
            preprocessing_operation_id=OPERATION_ID, prepared_data_ref=unsafe, completion=envelope
        )


@pytest.mark.parametrize("code", list(PreprocessingFailureCode))
def test_preprocessing_failure_roundtrip_and_sanitized_message(
    code: PreprocessingFailureCode,
) -> None:
    error = PreprocessingErrorInfo.for_code(code)
    reason = WorkflowFailureReason(stage="PREPROCESSING", **error.model_dump())
    assert WorkflowFailureReason.model_validate_json(reason.model_dump_json()) == reason
    with pytest.raises(ValidationError):
        WorkflowFailureReason(stage="VALIDATION", **error.model_dump())
    with pytest.raises(ValidationError, match="safe message"):
        PreprocessingErrorInfo(code=code, message="secret/path/raw exception")
    with pytest.raises(ValidationError):
        PreprocessingErrorInfo.model_validate({"code": code, "traceback": "secret"})


def test_previous_failure_payload_shapes_are_unchanged() -> None:
    for code, stage in [
        ("PLUGIN_UNAVAILABLE", "PRE_EXECUTION"),
        ("VALIDATION_EXECUTION_FAILED", "VALIDATION"),
    ]:
        payload = {"code": code, "stage": stage, "message": "old", "required_capability": None}
        assert WorkflowFailureReason.model_validate(payload).model_dump(mode="json") == payload


def test_outcome_validates_disabled_success_failure_and_exact_pins() -> None:
    requested = operation_payload()["preprocessing_config"]
    workflow = workflow_snapshot(preprocessing_config=requested)
    assert PreprocessingExecutionOutcome(
        workflow=workflow_snapshot(), preprocessing_required=False, operation=None, artifact=None
    )
    assert PreprocessingExecutionOutcome(
        workflow=workflow,
        preprocessing_required=True,
        operation=success_operation(),
        artifact=artifact_snapshot(),
    )
    assert PreprocessingExecutionOutcome(
        workflow=workflow_snapshot(True, preprocessing_config=requested),
        preprocessing_required=True,
        operation=PreprocessingOperationSnapshot.model_validate(
            operation_payload(PreprocessingStatus.FAILED)
        ),
        artifact=None,
    )
    assert PreprocessingExecutionOutcome(
        workflow=workflow_snapshot(True, preprocessing_config={}),
        preprocessing_required=True,
        operation=None,
        artifact=None,
    )
    with pytest.raises(ValidationError):
        PreprocessingExecutionOutcome(
            workflow=workflow,
            preprocessing_required=True,
            operation=PreprocessingOperationSnapshot.model_validate(operation_payload()),
            artifact=None,
        )
    with pytest.raises(ValidationError, match="identity"):
        PreprocessingExecutionOutcome(
            workflow=workflow.model_copy(update={"source_dataset_version_id": uuid.uuid4()}),
            preprocessing_required=True,
            operation=success_operation(),
            artifact=artifact_snapshot(),
        )


@pytest.mark.parametrize("config", [None, {}, {"steps": [{"scale": 2}]}])
def test_outcome_required_flag_matches_pinned_configuration(
    config: dict[str, Any] | None,
) -> None:
    workflow = workflow_snapshot(config is not None, preprocessing_config=config)
    required = config is not None
    assert PreprocessingExecutionOutcome(
        workflow=workflow, preprocessing_required=required, operation=None, artifact=None
    )
    # IN_PROGRESS/no evidence would have hidden the enabled-as-disabled defect.
    opposite_workflow = workflow_snapshot(config is None, preprocessing_config=config)
    with pytest.raises(ValidationError, match="pinned.*configuration"):
        PreprocessingExecutionOutcome(
            workflow=opposite_workflow,
            preprocessing_required=not required,
            operation=None,
            artifact=None,
        )


@pytest.mark.parametrize("config", [{}, {"steps": [{"scale": 2}]}])
def test_successful_outcome_accepts_exact_requested_configuration(
    config: dict[str, Any],
) -> None:
    original = deepcopy(config)
    payload = success_operation().model_dump()
    payload["preprocessing_config"] = config
    operation = PreprocessingOperationSnapshot.model_validate(payload)
    outcome = PreprocessingExecutionOutcome(
        workflow=workflow_snapshot(preprocessing_config=config),
        preprocessing_required=True,
        operation=operation,
        artifact=artifact_snapshot(),
    )
    assert outcome.operation is not None
    assert outcome.operation.preprocessing_config != outcome.operation.applied_config
    assert config == original
    assert PreprocessingExecutionOutcome.model_validate_json(outcome.model_dump_json()) == outcome


@pytest.mark.parametrize("failed", [False, True])
@pytest.mark.parametrize(
    "pinned,requested",
    [
        ({}, {"extra": True}),
        ({"steps": [{"scale": 2}]}, {"steps": [{"scale": 3}]}),
        ({"steps": [1, 2]}, {"steps": [2, 1]}),
        ({"enabled": True}, {"enabled": 1}),
        ({"scale": 1}, {"scale": 1.0}),
    ],
)
def test_outcome_rejects_requested_configuration_mismatch_without_mutation(
    failed: bool, pinned: dict[str, Any], requested: dict[str, Any]
) -> None:
    original_pinned, original_requested = deepcopy(pinned), deepcopy(requested)
    payload = (
        operation_payload(PreprocessingStatus.FAILED)
        if failed
        else success_operation().model_dump()
    )
    payload["preprocessing_config"] = requested
    operation = PreprocessingOperationSnapshot.model_validate(payload)
    workflow = workflow_snapshot(failed, preprocessing_config=pinned)
    before_workflow, before_operation = workflow.model_dump(), operation.model_dump()
    with pytest.raises(ValidationError, match="requested.*pinned"):
        PreprocessingExecutionOutcome(
            workflow=workflow,
            preprocessing_required=True,
            operation=operation,
            artifact=None if failed else artifact_snapshot(),
        )
    assert workflow.model_dump() == before_workflow
    assert operation.model_dump() == before_operation
    assert pinned == original_pinned
    assert requested == original_requested


def test_configuration_object_key_order_does_not_change_pinning() -> None:
    payload = success_operation().model_dump()
    payload["preprocessing_config"] = {"first": {"a": 1, "b": 2}, "second": []}
    outcome = PreprocessingExecutionOutcome(
        workflow=workflow_snapshot(preprocessing_config={"second": [], "first": {"b": 2, "a": 1}}),
        preprocessing_required=True,
        operation=PreprocessingOperationSnapshot.model_validate(payload),
        artifact=artifact_snapshot(),
    )
    assert outcome.operation is not None


def test_invalid_historical_configuration_remains_snapshot_only() -> None:
    payload = workflow_snapshot(True, preprocessing_config={}).model_dump()
    payload["lifecycle_config"] = {"preprocessing_config": "invalid"}
    workflow = WorkflowSnapshot.model_validate(payload)
    assert WorkflowSnapshot.model_validate_json(workflow.model_dump_json()) == workflow
    with pytest.raises(ValidationError):
        PreprocessingExecutionOutcome(
            workflow=workflow, preprocessing_required=True, operation=None, artifact=None
        )


@pytest.mark.parametrize(
    "change",
    [
        {"source_dataset_version_id": uuid.uuid4()},
        {"plugin_registration_id": uuid.uuid4()},
        {"id": uuid.uuid4()},
    ],
)
def test_configuration_checks_preserve_exact_outcome_provenance(change: dict[str, Any]) -> None:
    with pytest.raises(ValidationError, match="identity"):
        PreprocessingExecutionOutcome(
            workflow=workflow_snapshot(
                preprocessing_config=operation_payload()["preprocessing_config"]
            ).model_copy(update=change),
            preprocessing_required=True,
            operation=success_operation(),
            artifact=artifact_snapshot(),
        )


@pytest.mark.parametrize(
    "left,right,equal",
    [
        ([True], [1], False),
        ([1], [1.0], False),
        ([1], (1,), True),
        ((True,), (1,), False),
        ([{"nested": ([1, None],)}], ({"nested": [(1, None)]},), True),
        ([{"nested": [True]}], ({"nested": (1,)},), False),
        ([1, 2], (2, 1), False),
        ([1], (1, 2), False),
        ({"a": [1], "b": {"c": "value"}}, {"b": {"c": "value"}, "a": (1,)}, True),
        ({"a": []}, {"b": ()}, False),
    ],
)
def test_json_comparison_accepts_array_representations_without_losing_scalar_types(
    left: Any, right: Any, equal: bool
) -> None:
    original_left, original_right = deepcopy(left), deepcopy(right)
    assert _same_json_value(left, right) is equal
    assert _same_json_value(right, left) is equal
    assert left == original_left
    assert right == original_right


@pytest.mark.parametrize(
    "invalid", [b"bytes", {1, 2}, object(), float("inf"), float("nan"), {1: 2}]
)
def test_json_comparison_does_not_accept_unsupported_values(invalid: Any) -> None:
    assert not _same_json_value(invalid, invalid)
    assert not _same_json_value([invalid], (invalid,))
    assert not _same_json_value({"nested": invalid}, {"nested": invalid})


def test_public_outcome_revalidates_raw_arrays_to_immutable_tuples() -> None:
    config = {"nested": [{"array": [True, 1, 1.0]}]}
    original = deepcopy(config)
    workflow = workflow_snapshot(preprocessing_config=config)
    lifecycle = LifecycleConfig.model_validate(workflow.lifecycle_config)
    payload = success_operation().model_dump()
    payload["preprocessing_config"] = config
    operation = PreprocessingOperationSnapshot.model_validate(payload)
    assert isinstance(workflow.lifecycle_config, Mapping)
    assert lifecycle.preprocessing_config is not None
    for frozen in (
        workflow.lifecycle_config["preprocessing_config"],
        lifecycle.preprocessing_config,
        operation.preprocessing_config,
    ):
        assert isinstance(frozen, Mapping)
        nested = frozen["nested"]
        assert isinstance(nested, tuple)
        assert isinstance(nested[0], Mapping)
        assert isinstance(nested[0]["array"], tuple)
    copied = operation.model_copy(update={"preprocessing_config": config})
    assert isinstance(copied.preprocessing_config["nested"], list)
    outcome = PreprocessingExecutionOutcome(
        workflow=workflow,
        preprocessing_required=True,
        operation=copied,
        artifact=artifact_snapshot(),
    )
    assert outcome.operation is not None
    assert isinstance(outcome.operation.preprocessing_config["nested"], tuple)
    assert config == original


def registration_snapshot() -> PluginRegistrationSnapshot:
    return PluginRegistrationSnapshot(
        id=PLUGIN_ID,
        plugin_id="test",
        version="1.0",
        name="test",
        domain_type="domain",
        capabilities=frozenset({PluginCapability.PREPROCESSING}),
        artifact_ref="python://release",
        artifact_hash="opaque executable hash",
        registration_metadata={"nested": [1, {"release": "exact"}]},
        status=PluginStatus.ACTIVE,
        validation_status=PluginValidationStatus.VALID,
        registered_at=NOW,
        registered_by=uuid.uuid4(),
    )


def test_verification_basis_detaches_snapshot_and_pins_requested_release() -> None:
    raw_metadata: dict[str, Any] = {"nested": [1, {"release": "exact"}]}
    registration = PluginRegistrationSnapshot(
        id=PLUGIN_ID,
        plugin_id="test",
        version="1.0",
        name="test",
        domain_type="domain",
        capabilities=frozenset({PluginCapability.PREPROCESSING}),
        artifact_ref="python://release",
        artifact_hash="opaque executable hash",
        registration_metadata=raw_metadata,
        status=PluginStatus.ACTIVE,
        validation_status=PluginValidationStatus.VALID,
        registered_at=NOW,
        registered_by=uuid.uuid4(),
    )
    command = ResolvePluginCapabilityCommand(
        plugin_id="test", version="1.0", required_capability=PluginCapability.PREPROCESSING
    )
    basis = PluginCapabilityVerificationInput.from_registration(registration, command)
    raw_metadata["nested"][1]["release"] = "mutated"
    assert registration.registration_metadata["nested"][1]["release"] == "exact"
    assert basis.registration_metadata["nested"][1]["release"] == "exact"
    with pytest.raises(TypeError):
        registration.registration_metadata["nested"][1]["release"] = "edit"
    with pytest.raises(TypeError):
        basis.registration_metadata["nested"][1]["release"] = "edit"
    assert PluginCapabilityVerificationInput.model_validate_json(basis.model_dump_json()) == basis
    with pytest.raises(ValueError, match="exact requested"):
        PluginCapabilityVerificationInput.from_registration(
            registration, command.model_copy(update={"version": "latest"})
        )


@pytest.mark.parametrize(
    "change",
    [
        {"status": PluginStatus.DISABLED},
        {"validation_status": PluginValidationStatus.INVALID},
        {"capabilities": frozenset({PluginCapability.VALIDATION})},
    ],
)
def test_verification_basis_rejects_ineligible_registration(change: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        PluginCapabilityVerificationInput.from_registration(
            registration_snapshot().model_copy(update=change),
            ResolvePluginCapabilityCommand(
                plugin_id="test", version="1.0", required_capability=PluginCapability.PREPROCESSING
            ),
        )
