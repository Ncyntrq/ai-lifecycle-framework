"""Pure immutable snapshot DTOs for TrainingRun and ModelVersion."""

import uuid
from typing import Self

from pydantic import AwareDatetime, Field, StrictStr, field_validator, model_validator

from ai_lifecycle.common.immutable_json import ImmutableJSONObject, json_object_value
from ai_lifecycle.model_lifecycle.contracts import (
    ImmutableMetricsMap,
    ProducedModelArtifactEvidence,
    TrainingCompletionEnvelope,
    TrainingErrorInfo,
    TrainingRunStatus,
    _ModelLifecycleDTO,
    published_model_identity,
    validate_sha256_digest,
)


class TrainingRunSnapshot(_ModelLifecycleDTO):
    id: uuid.UUID
    workflow_id: uuid.UUID
    source_dataset_version_id: uuid.UUID
    prepared_data_artifact_id: uuid.UUID | None = None
    plugin_registration_id: uuid.UUID
    training_config: ImmutableJSONObject
    status: TrainingRunStatus
    started_at: AwareDatetime | None
    completed_at: AwareDatetime | None
    error_info: TrainingErrorInfo | None
    metadata: ImmutableJSONObject = Field(default_factory=dict)
    training_summary: StrictStr | None = None
    training_metrics: ImmutableMetricsMap | None = None
    output_metadata: ImmutableJSONObject | None = None
    produced_model_artifact: ProducedModelArtifactEvidence | None = None

    @model_validator(mode="after")
    def require_consistent_evidence(self) -> Self:
        terminal = self.status in {TrainingRunStatus.SUCCEEDED, TrainingRunStatus.FAILED}
        if terminal != (self.completed_at is not None):
            raise ValueError("Only terminal training runs have completed_at")
        if self.status == TrainingRunStatus.CREATED and self.started_at is not None:
            raise ValueError("CREATED training runs have no admission timestamp")
        if self.status in {TrainingRunStatus.RUNNING, TrainingRunStatus.SUCCEEDED}:
            if self.started_at is None:
                raise ValueError("Admitted training runs require started_at")
        if self.started_at is not None and self.completed_at is not None:
            if self.completed_at < self.started_at:
                raise ValueError("Completion cannot precede admission")
        if (self.status == TrainingRunStatus.FAILED) != (self.error_info is not None):
            raise ValueError("Only FAILED training runs have error_info")
        if self.status == TrainingRunStatus.SUCCEEDED:
            envelope = TrainingCompletionEnvelope.model_validate(
                json_object_value(self.metadata.get("completion"))
            )
            if (
                self.training_summary != envelope.training_summary
                or self.training_metrics != envelope.training_metrics
                or self.output_metadata != envelope.output_metadata
                or self.produced_model_artifact != envelope.produced_model_artifact
            ):
                raise ValueError("Projected completion fields must match the stored envelope")
        elif "completion" in self.metadata or any(
            value is not None
            for value in (
                self.training_summary,
                self.training_metrics,
                self.output_metadata,
                self.produced_model_artifact,
            )
        ):
            raise ValueError("Unsuccessful training runs have no completion evidence")
        return self


class ModelVersionSnapshot(_ModelLifecycleDTO):
    id: uuid.UUID
    training_run_id: uuid.UUID
    model_artifact_ref: StrictStr
    model_artifact_hash: StrictStr
    created_at: AwareDatetime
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
            raise ValueError("Model artifact reference must belong to its producing TrainingRun")
        return self
