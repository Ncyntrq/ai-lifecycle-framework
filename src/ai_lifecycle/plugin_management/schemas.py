import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.plugin_management.models import (
    PluginStatus,
    PluginValidationStatus,
)


class PluginManagementModel(BaseModel):
    model_config = ConfigDict(frozen=True)


class RegisterPluginCommand(PluginManagementModel):
    plugin_id: str
    version: str
    name: str
    domain_type: str
    capabilities: frozenset[PluginCapability]
    artifact_ref: str
    artifact_hash: str
    registration_metadata: dict[str, Any] = Field(default_factory=dict)


class PluginRegistrationSnapshot(PluginManagementModel):
    id: uuid.UUID
    plugin_id: str
    version: str
    name: str
    domain_type: str
    capabilities: frozenset[PluginCapability]
    artifact_ref: str
    artifact_hash: str
    registration_metadata: dict[str, Any]
    validation_status: PluginValidationStatus
    status: PluginStatus
    registered_at: datetime
    registered_by: uuid.UUID


class ResolvePluginCapabilityCommand(PluginManagementModel):
    plugin_id: str
    version: str
    required_capability: PluginCapability


class ResolvedCapability(PluginManagementModel):
    plugin_registration_id: uuid.UUID
    plugin_id: str
    version: str
    capability_type: PluginCapability
    handle: object
