import uuid
from typing import Any, cast

import pytest
from pydantic import ValidationError

from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.workflow import CreateWorkflowCommand, LifecycleConfig


def configuration_payload() -> dict[str, Any]:
    return {
        "validation_config": {},
        "training_config": {"parameters": {"sizes": [1, 2]}},
        "evaluation_config": {},
    }


def command_payload() -> dict[str, Any]:
    return {
        "source_dataset_version_id": uuid.uuid4(),
        "evaluation_dataset_version_id": uuid.uuid4(),
        "plugin_registration_id": uuid.uuid4(),
        "quality_gate_policy_id": uuid.uuid4(),
        "lifecycle_config": configuration_payload(),
        "metadata": {"tags": ["original"]},
    }


@pytest.mark.parametrize("field", ["validation_config", "training_config", "evaluation_config"])
def test_required_stage_configuration_cannot_be_omitted(field: str) -> None:
    payload = configuration_payload()
    del payload[field]
    with pytest.raises(ValidationError, match=field):
        LifecycleConfig.model_validate(payload)


@pytest.mark.parametrize("field", ["validation_config", "training_config", "evaluation_config"])
@pytest.mark.parametrize("invalid", [None, [], "config", 1])
def test_required_configuration_must_be_a_json_object(field: str, invalid: object) -> None:
    payload = configuration_payload()
    payload[field] = invalid
    with pytest.raises(ValidationError, match=field):
        LifecycleConfig.model_validate(payload)


@pytest.mark.parametrize("invalid", [set(), object(), float("nan"), float("inf")])
def test_configuration_rejects_non_json_or_non_finite_values(invalid: object) -> None:
    payload = configuration_payload()
    payload["training_config"] = {"value": invalid}
    with pytest.raises(ValidationError):
        LifecycleConfig.model_validate(payload)


@pytest.mark.parametrize("preprocessing", [None, {}, {"size": 16}])
def test_preprocessing_presence_controls_required_capability(
    preprocessing: dict[str, Any] | None,
) -> None:
    payload = configuration_payload()
    payload["preprocessing_config"] = preprocessing
    configuration = LifecycleConfig.model_validate(payload)
    assert configuration.preprocessing_enabled is (preprocessing is not None)
    assert (PluginCapability.PREPROCESSING in configuration.required_capabilities) is (
        preprocessing is not None
    )
    assert {
        PluginCapability.VALIDATION,
        PluginCapability.TRAINING,
        PluginCapability.EVALUATION,
    } <= (set(configuration.required_capabilities))
    assert PluginCapability.QUALITY_GATE_POLICY not in configuration.required_capabilities


def test_nested_configuration_and_metadata_are_detached_immutable_and_serializable() -> None:
    payload = command_payload()
    command = CreateWorkflowCommand.model_validate(payload)
    payload["lifecycle_config"]["training_config"]["parameters"]["sizes"].append(3)
    payload["metadata"]["tags"].append("changed")
    assert command.lifecycle_config.training_config["parameters"]["sizes"] == (1, 2)
    assert command.metadata["tags"] == ("original",)

    with pytest.raises(ValidationError, match="frozen"):
        command.plugin_registration_id = uuid.uuid4()
    with pytest.raises(TypeError):
        cast(dict[str, Any], command.lifecycle_config.training_config)["epochs"] = 4
    with pytest.raises(TypeError):
        command.lifecycle_config.training_config["parameters"]["sizes"][0] = 4
    with pytest.raises(TypeError):
        cast(dict[str, Any], command.metadata)["tag"] = "changed"

    serialized = command.model_dump(mode="json")
    assert serialized["lifecycle_config"]["training_config"]["parameters"]["sizes"] == [1, 2]
    assert CreateWorkflowCommand.model_validate(serialized) == command


def test_both_dataset_roles_are_required() -> None:
    payload = command_payload()
    del payload["evaluation_dataset_version_id"]
    with pytest.raises(ValidationError, match="evaluation_dataset_version_id"):
        CreateWorkflowCommand.model_validate(payload)


@pytest.mark.parametrize("field", ["initiated_by", "state", "started_at"])
def test_caller_cannot_inject_identity_or_lifecycle_state(field: str) -> None:
    payload = command_payload()
    payload[field] = "caller-controlled"
    with pytest.raises(ValidationError, match="Extra inputs"):
        CreateWorkflowCommand.model_validate(payload)


def test_configuration_rejects_extra_pipeline_fields() -> None:
    payload = configuration_payload()
    payload["pipeline"] = ["train", "approve"]
    with pytest.raises(ValidationError, match="Extra inputs"):
        LifecycleConfig.model_validate(payload)
