from enum import StrEnum
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ContractModel(BaseModel):
    model_config = ConfigDict(frozen=True)


class PluginCapability(StrEnum):
    VALIDATION = "VALIDATION"
    PREPROCESSING = "PREPROCESSING"
    TRAINING = "TRAINING"
    EVALUATION = "EVALUATION"
    QUALITY_GATE_POLICY = "QUALITY_GATE_POLICY"


class PluginMetadata(ContractModel):
    plugin_id: str
    name: str
    version: str
    domain_type: str
    capabilities: frozenset[PluginCapability]


class ArtifactDescriptor(ContractModel):
    artifact_ref: str
    artifact_hash: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class ValidationInput(ContractModel):
    dataset_ref: ArtifactDescriptor | None = None
    artifact_ref: ArtifactDescriptor | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    validation_context: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def require_exactly_one_input_reference(self) -> Self:
        references = (self.dataset_ref, self.artifact_ref)

        if sum(reference is not None for reference in references) != 1:
            raise ValueError("ValidationInput requires exactly one of dataset_ref or artifact_ref")

        return self


class ValidationOutput(ContractModel):
    valid: bool
    violations: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    summary: str
    output_metadata: dict[str, Any] = Field(default_factory=dict)


class PreprocessingInput(ContractModel):
    source_data_ref: ArtifactDescriptor
    preprocessing_config: dict[str, Any] = Field(default_factory=dict)
    execution_context: dict[str, Any] = Field(default_factory=dict)


class PreprocessingOutput(ContractModel):
    prepared_data_ref: ArtifactDescriptor
    preprocessing_summary: str
    applied_config: dict[str, Any] = Field(default_factory=dict)
    output_metadata: dict[str, Any] = Field(default_factory=dict)


class TrainingInput(ContractModel):
    dataset_ref: ArtifactDescriptor | None = None
    prepared_data_ref: ArtifactDescriptor | None = None
    training_config: dict[str, Any] = Field(default_factory=dict)
    run_context: dict[str, Any] = Field(default_factory=dict)
    domain_parameters: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def require_exactly_one_input_reference(self) -> Self:
        references = (self.dataset_ref, self.prepared_data_ref)

        if sum(reference is not None for reference in references) != 1:
            raise ValueError(
                "TrainingInput requires exactly one of dataset_ref or prepared_data_ref"
            )

        return self


class TrainingOutput(ContractModel):
    produced_model_artifact: ArtifactDescriptor
    training_summary: str
    training_metrics: dict[str, float] = Field(default_factory=dict)
    output_metadata: dict[str, Any] = Field(default_factory=dict)


class EvaluationInput(ContractModel):
    model_ref: ArtifactDescriptor
    evaluation_data_ref: ArtifactDescriptor
    evaluation_config: dict[str, Any] = Field(default_factory=dict)
    evaluation_context: dict[str, Any] = Field(default_factory=dict)


class EvaluationOutput(ContractModel):
    metrics: dict[str, float]
    summary: str
    artifacts: tuple[ArtifactDescriptor, ...] = ()
    output_metadata: dict[str, Any] = Field(default_factory=dict)


class ComparisonOperator(StrEnum):
    GREATER_THAN_OR_EQUAL = "GREATER_THAN_OR_EQUAL"
    GREATER_THAN = "GREATER_THAN"
    LESS_THAN_OR_EQUAL = "LESS_THAN_OR_EQUAL"
    LESS_THAN = "LESS_THAN"
    EQUAL = "EQUAL"


class CombinationRule(StrEnum):
    ALL = "ALL"


class QualityGateCondition(ContractModel):
    metric: str
    operator: ComparisonOperator
    threshold: float


class QualityGatePolicySpec(ContractModel):
    policy_id: str
    version: str
    conditions: tuple[QualityGateCondition, ...]
    combination_rule: CombinationRule = CombinationRule.ALL
