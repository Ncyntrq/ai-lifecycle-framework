"""Pure Model Lifecycle status, failure-code, and completion contracts."""

import math
import re
import uuid
from collections.abc import Mapping
from enum import StrEnum
from types import MappingProxyType
from typing import Annotated, Any, Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    PlainValidator,
    StrictStr,
    field_validator,
    model_validator,
)

from ai_lifecycle.common.immutable_json import ImmutableJSONObject, json_object_value
from ai_lifecycle.domain_contract import ArtifactDescriptor

_SHA256_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")


def _validate_metrics_map(value: Any) -> Mapping[str, float]:
    if not isinstance(value, Mapping):
        raise ValueError("Metrics must be a string-keyed mapping of finite numbers")
    normalized: dict[str, float] = {}
    for key, raw in value.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Metric names must be non-blank strings")
        if type(raw) not in (int, float):
            raise ValueError("Metric values must be finite int or float scalars")
        number = float(raw)
        if not math.isfinite(number):
            raise ValueError("Metric values must be finite numbers")
        normalized[key] = number
    return MappingProxyType(normalized)


def _serialize_metrics_map(value: Mapping[str, float]) -> dict[str, float]:
    return {key: float(item) for key, item in value.items()}


ImmutableMetricsMap = Annotated[
    Mapping[str, float],
    PlainValidator(_validate_metrics_map),
    PlainSerializer(_serialize_metrics_map, return_type=dict[str, float]),
]


def published_model_identity(artifact_ref: str) -> tuple[uuid.UUID, uuid.UUID, uuid.UUID]:
    """Validate canonical local://models/<workflow_id>/<training_run_id>/<artifact_id>/model.bin."""
    parts = artifact_ref.split("/")
    if len(parts) != 7 or parts[:3] != ["local:", "", "models"]:
        raise ValueError("Expected canonical local://models reference")
    if parts[6] != "model.bin":
        raise ValueError("Expected primary model artifact filename model.bin")
    identifiers = tuple(uuid.UUID(part) for part in parts[3:6])
    if any(
        str(identifier) != part for identifier, part in zip(identifiers, parts[3:6], strict=True)
    ):
        raise ValueError("Model artifact UUID segments must have canonical lowercase spelling")
    return identifiers[0], identifiers[1], identifiers[2]


def validate_sha256_digest(value: str) -> str:
    if _SHA256_DIGEST_RE.fullmatch(value) is None:
        raise ValueError("Expected canonical lowercase SHA-256 digest")
    return value


class _ModelLifecycleDTO(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )


class TrainingRunStatus(StrEnum):
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class TrainingFailureCode(StrEnum):
    INPUT_UNAVAILABLE = "TRAINING_INPUT_UNAVAILABLE"
    PLUGIN_UNAVAILABLE = "TRAINING_PLUGIN_UNAVAILABLE"
    CONTEXT_INVALID = "TRAINING_CONTEXT_INVALID"
    PREPARATION_FAILED = "TRAINING_PREPARATION_FAILED"
    EXECUTION_FAILED = "TRAINING_EXECUTION_FAILED"
    OUTPUT_INVALID = "TRAINING_OUTPUT_INVALID"


_TRAINING_SAFE_MESSAGES: dict[TrainingFailureCode, str] = {
    TrainingFailureCode.INPUT_UNAVAILABLE: "Training input is unavailable.",
    TrainingFailureCode.PLUGIN_UNAVAILABLE: "Training plugin is unavailable.",
    TrainingFailureCode.CONTEXT_INVALID: "Training context is invalid.",
    TrainingFailureCode.PREPARATION_FAILED: "Training preparation failed.",
    TrainingFailureCode.EXECUTION_FAILED: "Training capability execution failed.",
    TrainingFailureCode.OUTPUT_INVALID: "Training output is invalid.",
}


class TrainingErrorInfo(_ModelLifecycleDTO):
    """Persistable training diagnostics contain only a code and its fixed safe message."""

    code: TrainingFailureCode
    message: StrictStr

    @classmethod
    def for_code(cls, code: TrainingFailureCode) -> Self:
        return cls(code=code, message=_TRAINING_SAFE_MESSAGES[code])

    @model_validator(mode="after")
    def require_safe_message(self) -> Self:
        if self.message != _TRAINING_SAFE_MESSAGES[self.code]:
            raise ValueError("Training diagnostics require the fixed safe message")
        return self


class ModelRegistrationFailureCode(StrEnum):
    ARTIFACT_INVALID = "MODEL_REGISTRATION_ARTIFACT_INVALID"
    PUBLICATION_FAILED = "MODEL_REGISTRATION_PUBLICATION_FAILED"
    REGISTRATION_FAILED = "MODEL_REGISTRATION_REGISTRATION_FAILED"


_MODEL_REGISTRATION_SAFE_MESSAGES: dict[ModelRegistrationFailureCode, str] = {
    ModelRegistrationFailureCode.ARTIFACT_INVALID: "Model artifact is invalid.",
    ModelRegistrationFailureCode.PUBLICATION_FAILED: "Model artifact publication failed.",
    ModelRegistrationFailureCode.REGISTRATION_FAILED: "Model version registration failed.",
}


class ModelRegistrationErrorInfo(_ModelLifecycleDTO):
    """Persistable registration diagnostics contain only a code and its fixed safe message."""

    code: ModelRegistrationFailureCode
    message: StrictStr

    @classmethod
    def for_code(cls, code: ModelRegistrationFailureCode) -> Self:
        return cls(code=code, message=_MODEL_REGISTRATION_SAFE_MESSAGES[code])

    @model_validator(mode="after")
    def require_safe_message(self) -> Self:
        if self.message != _MODEL_REGISTRATION_SAFE_MESSAGES[self.code]:
            raise ValueError("Model registration diagnostics require the fixed safe message")
        return self


class ProducedModelArtifactEvidence(_ModelLifecycleDTO):
    """Immutable completion evidence for TrainingOutput.produced_model_artifact."""

    artifact_ref: StrictStr
    artifact_hash: StrictStr | None = None
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @model_validator(mode="before")
    @classmethod
    def accept_domain_descriptor(cls, value: Any) -> Any:
        if isinstance(value, ArtifactDescriptor):
            return value.model_dump(warnings=False)
        return value

    @field_validator("artifact_ref")
    @classmethod
    def require_non_blank_ref(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Produced model artifact_ref must be non-blank")
        return value

    @field_validator("artifact_hash")
    @classmethod
    def require_non_blank_hash_if_present(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("Produced model artifact_hash must be non-blank when provided")
        return value

    def to_artifact_descriptor(self) -> ArtifactDescriptor:
        return ArtifactDescriptor(
            artifact_ref=self.artifact_ref,
            artifact_hash=self.artifact_hash,
            metadata=json_object_value(self.metadata),
        )


class TrainingCompletionEnvelope(_ModelLifecycleDTO):
    schema_version: Literal[1] = 1
    training_summary: StrictStr
    training_metrics: ImmutableMetricsMap
    output_metadata: ImmutableJSONObject
    produced_model_artifact: ProducedModelArtifactEvidence

    @field_validator("schema_version", mode="before")
    @classmethod
    def require_version_one(cls, value: Any) -> Any:
        if type(value) is not int or value != 1:
            raise ValueError("Completion envelope schema_version must be integer 1")
        return value
