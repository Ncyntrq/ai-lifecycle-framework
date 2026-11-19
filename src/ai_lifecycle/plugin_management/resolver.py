from pydantic import ValidationError
from sqlalchemy.orm import Session

from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.plugin_management.capability_handles import (
    build_capability_handle,
)
from ai_lifecycle.plugin_management.errors import (
    PluginResolutionError,
    PluginVersionNotFoundError,
)
from ai_lifecycle.plugin_management.models import (
    PluginStatus,
    PluginValidationStatus,
)
from ai_lifecycle.plugin_management.registration_validation import (
    PluginRegistrationValidator,
)
from ai_lifecycle.plugin_management.repository import (
    PluginRegistrationRepository,
)
from ai_lifecycle.plugin_management.schemas import (
    RegisterPluginCommand,
    ResolvedCapability,
    ResolvePluginCapabilityCommand,
)
from ai_lifecycle.plugin_management.verification_contracts import (
    PluginCapabilityVerificationInput,
)


class PluginResolver:
    def __init__(
        self,
        session: Session,
        validator: PluginRegistrationValidator | None = None,
    ) -> None:
        self._repository = PluginRegistrationRepository(session)
        self._validator = validator or PluginRegistrationValidator()

    def resolve_exact(
        self,
        command: ResolvePluginCapabilityCommand,
    ) -> ResolvedCapability:
        registration = self._repository.find_exact(
            command.plugin_id,
            command.version,
        )

        if registration is None:
            raise PluginVersionNotFoundError(
                command.plugin_id,
                command.version,
            )

        if registration.validation_status is not PluginValidationStatus.VALID:
            raise PluginResolutionError(
                command.plugin_id,
                command.version,
                "registration validation status is not VALID",
            )

        if registration.status is not PluginStatus.ACTIVE:
            raise PluginResolutionError(
                command.plugin_id,
                command.version,
                f"plugin status is {registration.status.value}, not ACTIVE",
            )

        declared_capabilities = frozenset(
            PluginCapability(capability) for capability in registration.capabilities
        )

        if command.required_capability not in declared_capabilities:
            raise PluginResolutionError(
                command.plugin_id,
                command.version,
                (f"required capability is not declared: {command.required_capability.value}"),
            )

        validation_command = RegisterPluginCommand(
            plugin_id=registration.plugin_id,
            version=registration.version,
            name=registration.name,
            domain_type=registration.domain_type,
            capabilities=declared_capabilities,
            artifact_ref=registration.artifact_ref,
            artifact_hash=registration.artifact_hash,
            registration_metadata=dict(registration.registration_metadata),
        )

        plugin = self._validator.validate(validation_command)

        handle = build_capability_handle(
            plugin,
            command.required_capability,
        )

        return ResolvedCapability(
            plugin_registration_id=registration.id,
            plugin_id=registration.plugin_id,
            version=registration.version,
            capability_type=command.required_capability,
            handle=handle,
        )


def verify_capability_snapshot(
    command: PluginCapabilityVerificationInput,
    *,
    validator: PluginRegistrationValidator | None = None,
) -> ResolvedCapability:
    """Verify and resolve a detached plugin registration snapshot without a DB Session."""
    try:
        checked = PluginCapabilityVerificationInput.model_validate(command)
    except (ValidationError, ValueError, TypeError) as exc:
        plugin_id = getattr(command, "plugin_id", "<invalid>")
        version = getattr(command, "version", "<invalid>")
        raise PluginResolutionError(
            plugin_id if isinstance(plugin_id, str) else "<invalid>",
            version if isinstance(version, str) else "<invalid>",
            f"invalid capability verification snapshot: {exc}",
        ) from exc

    validation_command = RegisterPluginCommand(
        plugin_id=checked.plugin_id,
        version=checked.version,
        name=checked.name,
        domain_type=checked.domain_type,
        capabilities=checked.capabilities,
        artifact_ref=checked.artifact_ref,
        artifact_hash=checked.artifact_hash,
        registration_metadata=dict(checked.registration_metadata),
    )
    plugin = (validator or PluginRegistrationValidator()).validate(validation_command)
    handle = build_capability_handle(plugin, checked.required_capability)
    return ResolvedCapability(
        plugin_registration_id=checked.plugin_registration_id,
        plugin_id=checked.plugin_id,
        version=checked.version,
        capability_type=checked.required_capability,
        handle=handle,
    )
