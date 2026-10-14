from ai_lifecycle.domain_contract import DomainPlugin, PluginMetadata
from ai_lifecycle.plugin_management.artifact_integrity import (
    LocalPluginArtifactHasher,
)
from ai_lifecycle.plugin_management.capability_validation import (
    validate_declared_capabilities,
)
from ai_lifecycle.plugin_management.errors import (
    InvalidPluginRegistrationError,
    PluginArtifactIntegrityError,
)
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader
from ai_lifecycle.plugin_management.schemas import RegisterPluginCommand


class PluginRegistrationValidator:
    def __init__(
        self,
        loader: LocalPythonPluginLoader | None = None,
        artifact_hasher: LocalPluginArtifactHasher | None = None,
    ) -> None:
        self._loader = loader or LocalPythonPluginLoader()
        self._artifact_hasher = artifact_hasher or LocalPluginArtifactHasher(self._loader)

    def validate(
        self,
        command: RegisterPluginCommand,
    ) -> DomainPlugin:
        self._validate_required_metadata(command)

        actual_hash = self._artifact_hasher.hash_reference(command.artifact_ref)

        if actual_hash != command.artifact_hash:
            raise PluginArtifactIntegrityError(
                command.artifact_ref,
                (
                    "registered artifact hash does not match "
                    f"actual artifact hash: expected {command.artifact_hash}, "
                    f"actual {actual_hash}"
                ),
            )

        loaded = self._loader.load(command.artifact_ref)

        if not isinstance(loaded, DomainPlugin):
            raise InvalidPluginRegistrationError("loaded object does not provide PluginMetadata")

        metadata = loaded.metadata

        if not isinstance(metadata, PluginMetadata):
            raise InvalidPluginRegistrationError("loaded plugin metadata is not PluginMetadata")

        mismatches: list[str] = []

        if metadata.plugin_id != command.plugin_id:
            mismatches.append("plugin_id")

        if metadata.version != command.version:
            mismatches.append("version")

        if metadata.name != command.name:
            mismatches.append("name")

        if metadata.domain_type != command.domain_type:
            mismatches.append("domain_type")

        if metadata.capabilities != command.capabilities:
            mismatches.append("capabilities")

        if mismatches:
            raise InvalidPluginRegistrationError(
                "loaded plugin metadata does not match registration command: "
                + ", ".join(mismatches)
            )

        validate_declared_capabilities(
            loaded,
            command.capabilities,
        )

        return loaded

    @staticmethod
    def _validate_required_metadata(
        command: RegisterPluginCommand,
    ) -> None:
        required_metadata = {
            "plugin_id": command.plugin_id,
            "version": command.version,
            "name": command.name,
            "domain_type": command.domain_type,
        }

        missing_fields = sorted(
            field_name for field_name, value in required_metadata.items() if not value.strip()
        )

        if missing_fields:
            raise InvalidPluginRegistrationError(
                "required metadata must be non-empty: " + ", ".join(missing_fields)
            )

        if not command.capabilities:
            raise InvalidPluginRegistrationError("at least one capability must be declared")
