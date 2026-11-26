import uuid

from ai_lifecycle.domain_contract import PluginCapability


class PluginManagementError(Exception):
    """Base error for the Plugin Management module."""


class PluginRegistrationNotFoundError(PluginManagementError):
    def __init__(self, plugin_registration_id: uuid.UUID) -> None:
        super().__init__(f"PluginRegistration not found: {plugin_registration_id}")


class DuplicatePluginVersionError(PluginManagementError):
    def __init__(self, plugin_id: str, version: str) -> None:
        super().__init__(f"Plugin version already registered: {plugin_id}:{version}")


class InvalidPluginRegistrationError(PluginManagementError):
    def __init__(self, reason: str) -> None:
        super().__init__(f"Invalid plugin registration: {reason}")


class InvalidPluginArtifactReferenceError(PluginManagementError):
    def __init__(self, artifact_ref: str, reason: str) -> None:
        super().__init__(f"Invalid plugin artifact reference {artifact_ref!r}: {reason}")


class PluginArtifactLoadError(PluginManagementError):
    def __init__(self, artifact_ref: str, reason: str) -> None:
        super().__init__(f"Failed to load plugin artifact {artifact_ref!r}: {reason}")


class PluginArtifactIntegrityError(PluginManagementError):
    def __init__(self, artifact_ref: str, reason: str) -> None:
        super().__init__(f"Plugin artifact integrity failure {artifact_ref!r}: {reason}")


class MissingCapabilityImplementationError(PluginManagementError):
    def __init__(self, capability: str) -> None:
        self.capability = capability
        super().__init__(f"Declared capability has no compatible implementation: {capability}")


class InvalidPluginStatusTransitionError(PluginManagementError):
    def __init__(
        self,
        plugin_registration_id: uuid.UUID,
        reason: str,
    ) -> None:
        super().__init__(f"Invalid plugin status transition for {plugin_registration_id}: {reason}")


class PluginVersionNotFoundError(PluginManagementError):
    def __init__(self, plugin_id: str, version: str) -> None:
        super().__init__(f"Plugin version not found: {plugin_id}:{version}")


class PluginResolutionError(PluginManagementError):
    def __init__(
        self,
        plugin_id: str,
        version: str,
        reason: str,
        required_capability: PluginCapability | None = None,
    ) -> None:
        self.required_capability = required_capability
        super().__init__(f"Cannot resolve plugin {plugin_id}:{version}: {reason}")
