from collections.abc import Iterable

from ai_lifecycle.domain_contract import (
    EvaluationCapability,
    PluginCapability,
    PreprocessingCapability,
    QualityGatePolicyProvider,
    TrainingCapability,
    ValidationCapability,
)
from ai_lifecycle.plugin_management.errors import (
    MissingCapabilityImplementationError,
)


def supports_capability(
    plugin: object,
    capability: PluginCapability,
) -> bool:
    if capability is PluginCapability.VALIDATION:
        return isinstance(plugin, ValidationCapability)

    if capability is PluginCapability.PREPROCESSING:
        return isinstance(plugin, PreprocessingCapability)

    if capability is PluginCapability.TRAINING:
        return isinstance(plugin, TrainingCapability)

    if capability is PluginCapability.EVALUATION:
        return isinstance(plugin, EvaluationCapability)

    if capability is PluginCapability.QUALITY_GATE_POLICY:
        return isinstance(plugin, QualityGatePolicyProvider)

    return False


def validate_declared_capabilities(
    plugin: object,
    declared_capabilities: Iterable[PluginCapability],
) -> None:
    for capability in declared_capabilities:
        if not supports_capability(plugin, capability):
            raise MissingCapabilityImplementationError(capability.value)
