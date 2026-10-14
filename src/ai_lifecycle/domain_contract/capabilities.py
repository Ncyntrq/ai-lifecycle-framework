from typing import Protocol, runtime_checkable

from ai_lifecycle.domain_contract.schemas import (
    EvaluationInput,
    EvaluationOutput,
    PluginMetadata,
    PreprocessingInput,
    PreprocessingOutput,
    QualityGatePolicySpec,
    TrainingInput,
    TrainingOutput,
    ValidationInput,
    ValidationOutput,
)


@runtime_checkable
class DomainPlugin(Protocol):
    @property
    def metadata(self) -> PluginMetadata: ...


@runtime_checkable
class ValidationCapability(Protocol):
    def validate(self, input: ValidationInput) -> ValidationOutput: ...


@runtime_checkable
class PreprocessingCapability(Protocol):
    def preprocess(
        self,
        input: PreprocessingInput,
    ) -> PreprocessingOutput: ...


@runtime_checkable
class TrainingCapability(Protocol):
    def train(self, input: TrainingInput) -> TrainingOutput: ...


@runtime_checkable
class EvaluationCapability(Protocol):
    def evaluate(self, input: EvaluationInput) -> EvaluationOutput: ...


@runtime_checkable
class QualityGatePolicyProvider(Protocol):
    def get_policy(self) -> QualityGatePolicySpec: ...
