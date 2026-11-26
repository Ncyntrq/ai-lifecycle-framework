"""Public Plugin Management interfaces; persistence models stay module-local."""

from ai_lifecycle.plugin_management.resolver import (
    PluginResolver,
    verify_capability_snapshot,
    verify_plugin_capabilities_snapshot,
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

__all__ = [
    "PluginCapabilityVerificationInput",
    "PluginRegistrationSnapshot",
    "PluginResolver",
    "RegisterPluginCommand",
    "ResolvedCapability",
    "ResolvePluginCapabilityCommand",
    "verify_capability_snapshot",
    "verify_plugin_capabilities_snapshot",
]
