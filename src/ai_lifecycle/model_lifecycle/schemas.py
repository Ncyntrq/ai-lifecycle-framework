"""Pure Model Lifecycle command and publication DTOs."""

import uuid
from collections.abc import Mapping
from typing import Any, Self

from pydantic import Field, StrictStr, field_validator, model_validator

from ai_lifecycle.common.immutable_json import ImmutableJSONObject
from ai_lifecycle.domain_contract import ArtifactDescriptor
from ai_lifecycle.model_lifecycle.contracts import (
    ImmutableMetricsMap,
    ProducedModelArtifactEvidence,
    TrainingCompletionEnvelope,
    TrainingErrorInfo,
    _ModelLifecycleDTO,
    published_model_identity,
    validate_sha256_digest,
)


class CreateTrainingRunCommand(_ModelLifecycleDTO):
    workflow_id: uuid.UUID
    source_dataset_version_id: uuid.UUID
    prepared_data_artifact_id: uuid.UUID | None = None
    plugin_registration_id: uuid.UUID
    training_config: ImmutableJSONObject
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @field_validator("metadata")
    @classmethod
    def reject_reserved_completion(cls, value: ImmutableJSONObject) -> ImmutableJSONObject:
        if "completion" in value:
            raise ValueError("TrainingRun metadata key completion is reserved")
        return value


class MarkTrainingRunningCommand(_ModelLifecycleDTO):
    training_run_id: uuid.UUID


class CompleteTrainingRunCommand(_ModelLifecycleDTO):
    training_run_id: uuid.UUID
    training_summary: StrictStr
    training_metrics: ImmutableMetricsMap = Field(default_factory=dict)
    output_metadata: ImmutableJSONObject = Field(default_factory=dict)
    produced_model_artifact: ProducedModelArtifactEvidence | ArtifactDescriptor

    @field_validator("produced_model_artifact", mode="after")
    @classmethod
    def normalize_produced_artifact(
        cls, value: ProducedModelArtifactEvidence | ArtifactDescriptor
    ) -> ProducedModelArtifactEvidence:
        if isinstance(value, ProducedModelArtifactEvidence):
            return value
        return ProducedModelArtifactEvidence.model_validate(value.model_dump(warnings=False))

    @classmethod
    def from_envelope(
        cls, training_run_id: uuid.UUID, completion: TrainingCompletionEnvelope
    ) -> Self:
        checked = TrainingCompletionEnvelope.model_validate(completion)
        return cls(
            training_run_id=training_run_id,
            training_summary=checked.training_summary,
            training_metrics=checked.training_metrics,
            output_metadata=checked.output_metadata,
            produced_model_artifact=checked.produced_model_artifact,
        )

    def to_envelope(self) -> TrainingCompletionEnvelope:
        assert isinstance(self.produced_model_artifact, ProducedModelArtifactEvidence)
        return TrainingCompletionEnvelope(
            schema_version=1,
            training_summary=self.training_summary,
            training_metrics=self.training_metrics,
            output_metadata=self.output_metadata,
            produced_model_artifact=self.produced_model_artifact,
        )


class FailTrainingRunCommand(_ModelLifecycleDTO):
    training_run_id: uuid.UUID
    error_info: TrainingErrorInfo


class PublishedModelArtifactDescriptor(_ModelLifecycleDTO):
    """Canonical publication description under local://models/.../model.bin."""

    artifact_ref: StrictStr
    artifact_hash: StrictStr
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @field_validator("artifact_ref")
    @classmethod
    def require_published_ref(cls, value: str) -> str:
        published_model_identity(value)
        return value

    @field_validator("artifact_hash")
    @classmethod
    def require_computed_hash_spelling(cls, value: str) -> str:
        return validate_sha256_digest(value)


class RegisterModelVersionCommand(_ModelLifecycleDTO):
    training_run_id: uuid.UUID
    model_artifact_ref: StrictStr
    model_artifact_hash: StrictStr
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @field_validator("model_artifact_ref")
    @classmethod
    def require_published_ref(cls, value: str) -> str:
        published_model_identity(value)
        return value

    @field_validator("model_artifact_hash")
    @classmethod
    def require_computed_hash_spelling(cls, value: str) -> str:
        return validate_sha256_digest(value)

    @model_validator(mode="after")
    def require_producer_identity(self) -> Self:
        _, producer_run_id, _ = published_model_identity(self.model_artifact_ref)
        if producer_run_id != self.training_run_id:
            raise ValueError(
                "Published model artifact reference must belong to the exact TrainingRun"
            )
        return self

    @classmethod
    def from_published(
        cls,
        training_run_id: uuid.UUID,
        artifact: PublishedModelArtifactDescriptor,
        *,
        metadata: Mapping[str, Any] | None = None,
    ) -> Self:
        checked = PublishedModelArtifactDescriptor.model_validate(artifact)
        return cls(
            training_run_id=training_run_id,
            model_artifact_ref=checked.artifact_ref,
            model_artifact_hash=checked.artifact_hash,
            metadata=checked.metadata if metadata is None else metadata,
        )
