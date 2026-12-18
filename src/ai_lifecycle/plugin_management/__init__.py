"""Public Plugin Management interfaces; persistence models stay module-local."""

from ai_lifecycle.plugin_management.discovery import (
    AvailablePluginDescriptor,
    PluginDiscoveryService,
)
from ai_lifecycle.plugin_management.resolver import (
    PluginResolver,
    resolve_recommended_policy,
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
    "AvailablePluginDescriptor",
    "PluginCapabilityVerificationInput",
    "PluginDiscoveryService",
    "PluginRegistrationSnapshot",
    "PluginResolver",
    "RegisterPluginCommand",
    "ResolvePluginCapabilityCommand",
    "ResolvedCapability",
    "resolve_recommended_policy",
    "verify_capability_snapshot",
    "verify_plugin_capabilities_snapshot",
]
