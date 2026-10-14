from dataclasses import dataclass

from ai_lifecycle.domain_contract import (
    EvaluationCapability,
    EvaluationInput,
    EvaluationOutput,
    PluginCapability,
    PreprocessingCapability,
    PreprocessingInput,
    PreprocessingOutput,
    QualityGatePolicyProvider,
    QualityGatePolicySpec,
    TrainingCapability,
    TrainingInput,
    TrainingOutput,
    ValidationCapability,
    ValidationInput,
    ValidationOutput,
)
from ai_lifecycle.plugin_management.errors import (
    MissingCapabilityImplementationError,
)


@dataclass(frozen=True, slots=True)
class ValidationCapabilityHandle:
    _delegate: ValidationCapability

    def validate(
        self,
        input: ValidationInput,
    ) -> ValidationOutput:
        return self._delegate.validate(input)


@dataclass(frozen=True, slots=True)
class PreprocessingCapabilityHandle:
    _delegate: PreprocessingCapability

    def preprocess(
        self,
        input: PreprocessingInput,
    ) -> PreprocessingOutput:
        return self._delegate.preprocess(input)


@dataclass(frozen=True, slots=True)
class TrainingCapabilityHandle:
    _delegate: TrainingCapability

    def train(
        self,
        input: TrainingInput,
    ) -> TrainingOutput:
        return self._delegate.train(input)


@dataclass(frozen=True, slots=True)
class EvaluationCapabilityHandle:
    _delegate: EvaluationCapability

    def evaluate(
        self,
        input: EvaluationInput,
    ) -> EvaluationOutput:
        return self._delegate.evaluate(input)


@dataclass(frozen=True, slots=True)
class QualityGatePolicyHandle:
    _delegate: QualityGatePolicyProvider

    def get_policy(self) -> QualityGatePolicySpec:
        return self._delegate.get_policy()


def build_capability_handle(
    plugin: object,
    capability: PluginCapability,
) -> object:
    if capability is PluginCapability.VALIDATION:
        if not isinstance(plugin, ValidationCapability):
            raise MissingCapabilityImplementationError(capability.value)

        return ValidationCapabilityHandle(plugin)

    if capability is PluginCapability.PREPROCESSING:
        if not isinstance(plugin, PreprocessingCapability):
            raise MissingCapabilityImplementationError(capability.value)

        return PreprocessingCapabilityHandle(plugin)

    if capability is PluginCapability.TRAINING:
        if not isinstance(plugin, TrainingCapability):
            raise MissingCapabilityImplementationError(capability.value)

        return TrainingCapabilityHandle(plugin)

    if capability is PluginCapability.EVALUATION:
        if not isinstance(plugin, EvaluationCapability):
            raise MissingCapabilityImplementationError(capability.value)

        return EvaluationCapabilityHandle(plugin)

    if capability is PluginCapability.QUALITY_GATE_POLICY:
        if not isinstance(plugin, QualityGatePolicyProvider):
            raise MissingCapabilityImplementationError(capability.value)

        return QualityGatePolicyHandle(plugin)

    raise MissingCapabilityImplementationError(capability.value)
