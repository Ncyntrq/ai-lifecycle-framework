import pytest

from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.plugin_management.artifact_integrity import (
    LocalPluginArtifactHasher,
)
from ai_lifecycle.plugin_management.errors import (
    InvalidPluginRegistrationError,
    PluginArtifactIntegrityError,
)
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader
from ai_lifecycle.plugin_management.registration_validation import (
    PluginRegistrationValidator,
)
from ai_lifecycle.plugin_management.schemas import RegisterPluginCommand

ARTIFACT_REF = "python://ai_lifecycle_plugins.fake_demo:plugin"


def make_valid_command() -> RegisterPluginCommand:
    artifact_hash = LocalPluginArtifactHasher().hash_reference(ARTIFACT_REF)

    return RegisterPluginCommand(
        plugin_id="fake-demo",
        version="1.0.0",
        name="Deterministic Fake Demo Plugin",
        domain_type="test",
        capabilities=frozenset(
            {
                PluginCapability.VALIDATION,
                PluginCapability.PREPROCESSING,
                PluginCapability.TRAINING,
                PluginCapability.EVALUATION,
                PluginCapability.QUALITY_GATE_POLICY,
            }
        ),
        artifact_ref=ARTIFACT_REF,
        artifact_hash=artifact_hash,
        registration_metadata={
            "purpose": "framework-test",
        },
    )


def test_valid_plugin_registration_passes_validation() -> None:
    command = make_valid_command()
    validator = PluginRegistrationValidator()

    plugin = validator.validate(command)

    assert plugin.metadata.plugin_id == command.plugin_id
    assert plugin.metadata.version == command.version


def test_plugin_metadata_mismatch_is_rejected() -> None:
    valid_command = make_valid_command()

    command = valid_command.model_copy(
        update={
            "version": "9.9.9",
        }
    )

    validator = PluginRegistrationValidator()

    with pytest.raises(
        InvalidPluginRegistrationError,
        match="version",
    ):
        validator.validate(command)


def test_plugin_artifact_hash_mismatch_is_rejected() -> None:
    valid_command = make_valid_command()

    command = valid_command.model_copy(
        update={
            "artifact_hash": "sha256:" + "0" * 64,
        }
    )

    validator = PluginRegistrationValidator()

    with pytest.raises(PluginArtifactIntegrityError):
        validator.validate(command)


class InvalidMetadataPlugin:
    @property
    def metadata(self) -> object:
        return {
            "plugin_id": "fake-demo",
        }


class InvalidMetadataLoader(LocalPythonPluginLoader):
    def load(self, artifact_ref: str) -> object:
        return InvalidMetadataPlugin()


@pytest.mark.parametrize(
    ("field_name", "invalid_value"),
    [
        ("plugin_id", ""),
        ("version", " "),
        ("name", ""),
        ("domain_type", "   "),
    ],
)
def test_required_metadata_must_be_non_empty(
    field_name: str,
    invalid_value: str,
) -> None:
    command = make_valid_command().model_copy(
        update={
            field_name: invalid_value,
        }
    )

    with pytest.raises(
        InvalidPluginRegistrationError,
        match=field_name,
    ):
        PluginRegistrationValidator().validate(command)


def test_registration_requires_at_least_one_capability() -> None:
    command = make_valid_command().model_copy(
        update={
            "capabilities": frozenset(),
        }
    )

    with pytest.raises(
        InvalidPluginRegistrationError,
        match="at least one capability",
    ):
        PluginRegistrationValidator().validate(command)


def test_metadata_object_must_be_plugin_metadata() -> None:
    command = make_valid_command()

    validator = PluginRegistrationValidator(
        loader=InvalidMetadataLoader(),
    )

    with pytest.raises(
        InvalidPluginRegistrationError,
        match="PluginMetadata",
    ):
        validator.validate(command)


def test_core12_register_plugin_command_freezes_metadata_and_rejects_non_finite_floats() -> None:
    from typing import Any

    from pydantic import ValidationError

    raw: dict[str, Any] = {"nested": [{"k": "v"}]}
    cmd = make_valid_command().model_copy(update={})
    cmd2 = RegisterPluginCommand(
        plugin_id=cmd.plugin_id,
        version=cmd.version,
        name=cmd.name,
        domain_type=cmd.domain_type,
        capabilities=cmd.capabilities,
        artifact_ref=cmd.artifact_ref,
        artifact_hash=cmd.artifact_hash,
        registration_metadata=raw,
    )
    raw["nested"][0]["k"] = "mutated"
    assert cmd2.registration_metadata["nested"][0]["k"] == "v"
    with pytest.raises(TypeError):
        cmd2.registration_metadata["nested"][0]["k"] = "boom"

    for bad in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValidationError, match="finite"):
            RegisterPluginCommand(
                plugin_id=cmd.plugin_id,
                version=cmd.version,
                name=cmd.name,
                domain_type=cmd.domain_type,
                capabilities=cmd.capabilities,
                artifact_ref=cmd.artifact_ref,
                artifact_hash=cmd.artifact_hash,
                registration_metadata={"bad": bad},
            )
