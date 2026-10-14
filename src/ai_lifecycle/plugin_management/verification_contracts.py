"""Detached input to the future Session-free capability verification boundary."""

import uuid
from typing import Self

from pydantic import BaseModel, ConfigDict, StrictStr, model_validator

from ai_lifecycle.common.immutable_json import ImmutableJSONObject
from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.plugin_management.models import (
    PluginStatus,
    PluginValidationStatus,
)
from ai_lifecycle.plugin_management.schemas import (
    PluginRegistrationSnapshot,
    ResolvePluginCapabilityCommand,
)


class PluginCapabilityVerificationInput(BaseModel):
    """Exact executable basis; building this DTO performs no loading or hashing."""

    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )

    plugin_registration_id: uuid.UUID
    plugin_id: StrictStr
    version: StrictStr
    name: StrictStr
    domain_type: StrictStr
    capabilities: frozenset[PluginCapability]
    artifact_ref: StrictStr
    artifact_hash: StrictStr
    registration_metadata: ImmutableJSONObject
    status: PluginStatus
    validation_status: PluginValidationStatus
    required_capability: PluginCapability

    @classmethod
    def from_registration(
        cls, registration: PluginRegistrationSnapshot, command: ResolvePluginCapabilityCommand
    ) -> Self:
        if (registration.plugin_id, registration.version) != (command.plugin_id, command.version):
            raise ValueError("Verification requires the exact requested plugin ID and version")
        return cls(
            plugin_registration_id=registration.id,
            plugin_id=registration.plugin_id,
            version=registration.version,
            name=registration.name,
            domain_type=registration.domain_type,
            capabilities=registration.capabilities,
            artifact_ref=registration.artifact_ref,
            artifact_hash=registration.artifact_hash,
            registration_metadata=registration.registration_metadata,
            status=registration.status,
            validation_status=registration.validation_status,
            required_capability=command.required_capability,
        )

    @model_validator(mode="after")
    def require_eligible_basis(self) -> Self:
        if (
            self.status != PluginStatus.ACTIVE
            or self.validation_status != PluginValidationStatus.VALID
        ):
            raise ValueError("Capability verification requires an ACTIVE/VALID registration")
        if self.required_capability not in self.capabilities:
            raise ValueError("Registration must declare the requested capability")
        return self
