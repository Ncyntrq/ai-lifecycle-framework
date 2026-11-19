"""Pydantic request and response schemas for the FastAPI delivery layer.

API schemas provide HTTP-boundary validation and decouple HTTP request
representations from internal Core command objects.
"""

from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CreateDatasetRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=255)
    description: str = Field(default="", max_length=1000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class CreateDatasetVersionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dataset_id: uuid.UUID
    manifest_ref: str = Field(min_length=1)
    content_identity: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class RegisterPluginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plugin_id: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=255)
    domain_type: str = Field(min_length=1, max_length=100)
    capabilities: list[str] = Field(min_length=1)
    artifact_ref: str = Field(min_length=1)
    artifact_hash: str = Field(min_length=1)
    registration_metadata: dict[str, Any] = Field(default_factory=dict)


class QualityGateConditionSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metric: str = Field(min_length=1)
    operator: str = Field(min_length=1)
    threshold: float


class RegisterQualityGatePolicyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_key: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=50)
    source_plugin_registration_id: uuid.UUID | None = None
    conditions: list[QualityGateConditionSchema] = Field(min_length=1)
    combination_rule: str = Field(default="ALL")
    metadata: dict[str, Any] = Field(default_factory=dict)


class CreateWorkflowRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_dataset_version_id: uuid.UUID
    evaluation_dataset_version_id: uuid.UUID
    plugin_registration_id: uuid.UUID
    quality_gate_policy_id: uuid.UUID
    lifecycle_config: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class SubmitReviewDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str = Field(pattern="^(APPROVE|REJECT)$")
    workflow_id: uuid.UUID | None = None
    comment: str | None = Field(default=None, max_length=4000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    detail: Any
    error_code: str
