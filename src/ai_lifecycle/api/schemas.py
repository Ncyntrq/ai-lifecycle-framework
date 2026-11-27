"""Pydantic request and response schemas for the FastAPI delivery layer.

API schemas provide HTTP-boundary validation and decouple HTTP request
representations from internal Core command objects.
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    StrictBool,
    StringConstraints,
    field_validator,
    model_validator,
)

from ai_lifecycle.domain_contract import (
    CombinationRule,
    ComparisonOperator,
    PluginCapability,
)
from ai_lifecycle.human_review.contracts import ReviewDecisionType
from ai_lifecycle.workflow.schemas import LifecycleConfig

NonBlankStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
NonBlankStr100 = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
NonBlankStr128 = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=128)
]
NonBlankStr255 = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]

_OPERATOR_ALIASES: dict[str, ComparisonOperator] = {
    ">=": ComparisonOperator.GREATER_THAN_OR_EQUAL,
    ">": ComparisonOperator.GREATER_THAN,
    "<=": ComparisonOperator.LESS_THAN_OR_EQUAL,
    "<": ComparisonOperator.LESS_THAN,
    "==": ComparisonOperator.EQUAL,
    "=": ComparisonOperator.EQUAL,
}


class CreateDatasetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: NonBlankStr255
    description: str = Field(default="", max_length=1000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CreateDatasetVersionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: uuid.UUID
    manifest_ref: NonBlankStr
    content_identity: NonBlankStr
    metadata: dict[str, Any] = Field(default_factory=dict)


class RegisterPluginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plugin_id: NonBlankStr255
    version: NonBlankStr100
    name: NonBlankStr255
    domain_type: NonBlankStr255
    capabilities: list[PluginCapability] = Field(min_length=1)
    artifact_ref: NonBlankStr
    artifact_hash: NonBlankStr255
    registration_metadata: dict[str, Any] = Field(default_factory=dict)


class QualityGateConditionSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metric: NonBlankStr
    operator: ComparisonOperator
    threshold: float = Field(allow_inf_nan=False)

    @field_validator("operator", mode="before")
    @classmethod
    def normalize_operator(cls, value: Any) -> Any:
        if isinstance(value, ComparisonOperator):
            return value
        if isinstance(value, str):
            stripped = value.strip()
            if stripped in _OPERATOR_ALIASES:
                return _OPERATOR_ALIASES[stripped]
            return stripped
        return value

    @field_validator("threshold", mode="before")
    @classmethod
    def reject_bool_threshold(cls, value: Any) -> Any:
        if isinstance(value, bool):
            raise ValueError("threshold must be a finite number, not a boolean")
        return value


class RegisterQualityGatePolicyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_key: NonBlankStr255
    version: NonBlankStr100
    source_plugin_registration_id: uuid.UUID | None = None
    conditions: list[QualityGateConditionSchema] = Field(min_length=1)
    combination_rule: CombinationRule = CombinationRule.ALL
    metadata: dict[str, Any] = Field(default_factory=dict)


class LifecycleConfigRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    validation_config: dict[str, JsonValue] = Field(default_factory=dict)
    training_config: dict[str, JsonValue] = Field(default_factory=dict)
    evaluation_config: dict[str, JsonValue] = Field(default_factory=dict)
    preprocessing_config: dict[str, JsonValue] | None = None
    preprocessing_enabled: StrictBool | None = None

    @model_validator(mode="after")
    def resolve_preprocessing_contract(self) -> Self:
        config_explicitly_provided = "preprocessing_config" in self.model_fields_set
        if self.preprocessing_enabled is False and self.preprocessing_config is not None:
            raise ValueError(
                "preprocessing_enabled=false conflicts with a non-null preprocessing_config"
            )
        if (
            self.preprocessing_enabled is True
            and config_explicitly_provided
            and self.preprocessing_config is None
        ):
            raise ValueError("preprocessing_enabled=true conflicts with preprocessing_config=null")
        return self

    def to_domain_config(self) -> LifecycleConfig:
        prep_cfg = self.preprocessing_config
        if self.preprocessing_enabled is True and prep_cfg is None:
            prep_cfg = {}
        elif self.preprocessing_enabled is False:
            prep_cfg = None
        return LifecycleConfig(
            validation_config=self.validation_config,
            training_config=self.training_config,
            evaluation_config=self.evaluation_config,
            preprocessing_config=prep_cfg,
        )


class CreateWorkflowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_dataset_version_id: uuid.UUID
    evaluation_dataset_version_id: uuid.UUID
    plugin_registration_id: uuid.UUID
    quality_gate_policy_id: uuid.UUID
    lifecycle_config: LifecycleConfigRequest = Field(default_factory=LifecycleConfigRequest)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SubmitReviewDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: ReviewDecisionType
    workflow_id: uuid.UUID | None = None
    comment: str | None = Field(default=None, max_length=4000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ReadinessResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ready", "not_ready"]
    database: Literal["ok", "unavailable", "schema_drift"]
    alembic_current: list[str]
    alembic_heads: list[str]
    schema_current: bool


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    detail: Any
    error_code: str
