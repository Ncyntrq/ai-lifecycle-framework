from collections.abc import Sequence

from pydantic import ValidationError
from sqlalchemy.orm import Session

from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.domain_contract import (
    PluginCapability,
    QualityGatePolicyProvider,
    QualityGatePolicySpec,
)
from ai_lifecycle.plugin_management.capability_handles import (
    build_capability_handle,
)
from ai_lifecycle.plugin_management.errors import (
    PluginManagementError,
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
    PluginRegistrationSnapshot,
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
        resolved = self.resolve_all_exact(
            command.plugin_id,
            command.version,
            (command.required_capability,),
        )
        return resolved[command.required_capability]

    def resolve_all_exact(
        self,
        plugin_id: str,
        version: str,
        required_capabilities: Sequence[PluginCapability],
    ) -> dict[PluginCapability, ResolvedCapability]:
        """Resolve multiple required capabilities for one exact plugin with single-pass hashing."""
        capabilities_list = list(required_capabilities)
        if not capabilities_list:
            raise PluginResolutionError(
                plugin_id,
                version,
                "at least one required capability must be specified",
            )

        registration = self._repository.find_exact(
            plugin_id,
            version,
        )

        if registration is None:
            raise PluginVersionNotFoundError(
                plugin_id,
                version,
            )

        if registration.validation_status is not PluginValidationStatus.VALID:
            raise PluginResolutionError(
                plugin_id,
                version,
                "registration validation status is not VALID",
            )

        if registration.status is not PluginStatus.ACTIVE:
            raise PluginResolutionError(
                plugin_id,
                version,
                f"plugin status is {registration.status.value}, not ACTIVE",
            )

        declared_capabilities = frozenset(
            PluginCapability(capability) for capability in registration.capabilities
        )

        for required_capability in capabilities_list:
            if required_capability not in declared_capabilities:
                raise PluginResolutionError(
                    plugin_id,
                    version,
                    f"required capability is not declared: {required_capability.value}",
                    required_capability=required_capability,
                )

        validation_command = RegisterPluginCommand(
            plugin_id=registration.plugin_id,
            version=registration.version,
            name=registration.name,
            domain_type=registration.domain_type,
            capabilities=declared_capabilities,
            artifact_ref=registration.artifact_ref,
            artifact_hash=registration.artifact_hash,
            registration_metadata=json_object_value(registration.registration_metadata),
        )

        plugin = self._validator.validate(validation_command)

        resolved: dict[PluginCapability, ResolvedCapability] = {}
        for required_capability in capabilities_list:
            if required_capability in resolved:
                continue
            handle = build_capability_handle(plugin, required_capability)
            resolved[required_capability] = ResolvedCapability(
                plugin_registration_id=registration.id,
                plugin_id=registration.plugin_id,
                version=registration.version,
                capability_type=required_capability,
                handle=handle,
            )
        return resolved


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
        registration_metadata=json_object_value(checked.registration_metadata),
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


def verify_plugin_capabilities_snapshot(
    registration: PluginRegistrationSnapshot,
    required_capabilities: Sequence[PluginCapability],
    *,
    validator: PluginRegistrationValidator | None = None,
) -> dict[PluginCapability, ResolvedCapability]:
    """Verify and resolve multiple capabilities from a detached snapshot with 1x hashing."""
    try:
        checked = PluginRegistrationSnapshot.model_validate(registration)
    except (ValidationError, ValueError, TypeError) as exc:
        plugin_id = getattr(registration, "plugin_id", "<invalid>")
        version = getattr(registration, "version", "<invalid>")
        raise PluginResolutionError(
            plugin_id if isinstance(plugin_id, str) else "<invalid>",
            version if isinstance(version, str) else "<invalid>",
            f"invalid plugin registration snapshot: {exc}",
        ) from exc

    capabilities_list = list(required_capabilities)
    if not capabilities_list:
        raise PluginResolutionError(
            checked.plugin_id,
            checked.version,
            "at least one required capability must be specified",
        )

    if checked.validation_status is not PluginValidationStatus.VALID:
        raise PluginResolutionError(
            checked.plugin_id,
            checked.version,
            "registration validation status is not VALID",
        )

    if checked.status is not PluginStatus.ACTIVE:
        raise PluginResolutionError(
            checked.plugin_id,
            checked.version,
            f"plugin status is {checked.status.value}, not ACTIVE",
        )

    for required_capability in capabilities_list:
        if (
            not isinstance(required_capability, PluginCapability)
            or required_capability not in checked.capabilities
        ):
            cap_label = (
                required_capability.value
                if isinstance(required_capability, PluginCapability)
                else str(required_capability)
            )
            raise PluginResolutionError(
                checked.plugin_id,
                checked.version,
                f"required capability is not declared: {cap_label}",
                required_capability=(
                    required_capability
                    if isinstance(required_capability, PluginCapability)
                    else None
                ),
            )

    validation_command = RegisterPluginCommand(
        plugin_id=checked.plugin_id,
        version=checked.version,
        name=checked.name,
        domain_type=checked.domain_type,
        capabilities=checked.capabilities,
        artifact_ref=checked.artifact_ref,
        artifact_hash=checked.artifact_hash,
        registration_metadata=json_object_value(checked.registration_metadata),
    )
    plugin = (validator or PluginRegistrationValidator()).validate(validation_command)

    resolved: dict[PluginCapability, ResolvedCapability] = {}
    for required_capability in capabilities_list:
        if required_capability in resolved:
            continue
        handle = build_capability_handle(plugin, required_capability)
        resolved[required_capability] = ResolvedCapability(
            plugin_registration_id=checked.id,
            plugin_id=checked.plugin_id,
            version=checked.version,
            capability_type=required_capability,
            handle=handle,
        )
    return resolved


def resolve_recommended_policy(
    registration: PluginRegistrationSnapshot,
    *,
    validator: PluginRegistrationValidator | None = None,
) -> QualityGatePolicySpec:
    """Resolve and verify a registered plugin's QualityGatePolicyProvider recommendation."""
    resolved = verify_plugin_capabilities_snapshot(
        registration,
        (PluginCapability.QUALITY_GATE_POLICY,),
        validator=validator,
    )
    handle = resolved[PluginCapability.QUALITY_GATE_POLICY].handle
    if not isinstance(handle, QualityGatePolicyProvider):
        raise PluginResolutionError(
            registration.plugin_id,
            registration.version,
            "resolved handle does not implement QualityGatePolicyProvider",
            required_capability=PluginCapability.QUALITY_GATE_POLICY,
        )
    try:
        policy = handle.get_policy()
    except PluginManagementError:
        raise
    except Exception as exc:
        raise PluginResolutionError(
            registration.plugin_id,
            registration.version,
            f"failed to retrieve recommended quality gate policy: {exc}",
            required_capability=PluginCapability.QUALITY_GATE_POLICY,
        ) from exc
    if not isinstance(policy, QualityGatePolicySpec):
        raise PluginResolutionError(
            registration.plugin_id,
            registration.version,
            "plugin get_policy() did not return a QualityGatePolicySpec",
            required_capability=PluginCapability.QUALITY_GATE_POLICY,
        )
    return policy
