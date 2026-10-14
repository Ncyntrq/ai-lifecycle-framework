"""Pure Dataset preparation contracts; no persistence or artifact I/O."""

import re
import uuid
from enum import StrEnum
from typing import Any, Literal, Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictStr,
    field_validator,
    model_validator,
)

from ai_lifecycle.common.immutable_json import ImmutableJSONObject, json_object_value


class _PreparationDTO(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )


class PreprocessingStatus(StrEnum):
    CREATED = "CREATED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class PreprocessingFailureCode(StrEnum):
    INPUT_UNAVAILABLE = "PREPROCESSING_INPUT_UNAVAILABLE"
    PLUGIN_UNAVAILABLE = "PREPROCESSING_PLUGIN_UNAVAILABLE"
    CONTEXT_INVALID = "PREPROCESSING_CONTEXT_INVALID"
    PREPARATION_FAILED = "PREPROCESSING_PREPARATION_FAILED"
    EXECUTION_FAILED = "PREPROCESSING_EXECUTION_FAILED"
    OUTPUT_INVALID = "PREPROCESSING_OUTPUT_INVALID"
    ARTIFACT_INVALID = "PREPROCESSING_ARTIFACT_INVALID"
    PUBLICATION_FAILED = "PREPROCESSING_PUBLICATION_FAILED"


_SAFE_MESSAGES = {
    PreprocessingFailureCode.INPUT_UNAVAILABLE: "Preprocessing source input is unavailable.",
    PreprocessingFailureCode.PLUGIN_UNAVAILABLE: "Preprocessing plugin is unavailable.",
    PreprocessingFailureCode.CONTEXT_INVALID: "Preprocessing context is invalid.",
    PreprocessingFailureCode.PREPARATION_FAILED: "Preprocessing preparation failed.",
    PreprocessingFailureCode.EXECUTION_FAILED: "Preprocessing capability execution failed.",
    PreprocessingFailureCode.OUTPUT_INVALID: "Preprocessing output is invalid.",
    PreprocessingFailureCode.ARTIFACT_INVALID: "Preprocessing artifact is invalid.",
    PreprocessingFailureCode.PUBLICATION_FAILED: "Preprocessing artifact publication failed.",
}


class PreprocessingErrorInfo(_PreparationDTO):
    """Persistable diagnostics contain only a code and its fixed safe message."""

    code: PreprocessingFailureCode
    message: StrictStr

    @classmethod
    def for_code(cls, code: PreprocessingFailureCode) -> Self:
        return cls(code=code, message=_SAFE_MESSAGES[code])

    @model_validator(mode="after")
    def require_safe_message(self) -> Self:
        if self.message != _SAFE_MESSAGES[self.code]:
            raise ValueError("Preprocessing diagnostics require the fixed safe message")
        return self


class PreprocessingCompletionEnvelope(_PreparationDTO):
    schema_version: Literal[1]
    preprocessing_summary: StrictStr
    applied_config: ImmutableJSONObject
    output_metadata: ImmutableJSONObject

    @field_validator("schema_version", mode="before")
    @classmethod
    def require_version_one(cls, value: Any) -> Any:
        if type(value) is not int or value != 1:
            raise ValueError("Completion envelope schema_version must be integer 1")
        return value


class _PreprocessingContext(_PreparationDTO):
    workflow_id: uuid.UUID
    source_dataset_version_id: uuid.UUID
    plugin_registration_id: uuid.UUID
    preprocessing_config: ImmutableJSONObject
    metadata: ImmutableJSONObject = Field(default_factory=dict)


class CreatePreprocessingOperationCommand(_PreprocessingContext):
    @field_validator("metadata")
    @classmethod
    def reject_reserved_completion(cls, value: ImmutableJSONObject) -> ImmutableJSONObject:
        if "completion" in value:
            raise ValueError("Operation metadata key completion is reserved")
        return value


class MarkPreprocessingRunningCommand(_PreparationDTO):
    preprocessing_operation_id: uuid.UUID


def _published_identity(artifact_ref: str) -> tuple[uuid.UUID, uuid.UUID]:
    parts = artifact_ref.split("/")
    if len(parts) != 7 or parts[:3] != ["local:", "", "prepared"]:
        raise ValueError("Expected canonical local://prepared reference")
    if parts[6] != "artifact.bin":
        raise ValueError("Expected primary artifact filename artifact.bin")
    identifiers = tuple(uuid.UUID(part) for part in parts[3:6])
    if any(
        str(identifier) != part for identifier, part in zip(identifiers, parts[3:6], strict=True)
    ):
        raise ValueError("Artifact UUID segments must have canonical lowercase spelling")
    return identifiers[0], identifiers[1]


class PublishedPreparedDataDescriptor(_PreparationDTO):
    """Canonical publication description, not proof of filesystem durability."""

    artifact_ref: StrictStr
    artifact_hash: StrictStr
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @field_validator("artifact_ref")
    @classmethod
    def require_published_ref(cls, value: str) -> str:
        _published_identity(value)
        return value

    @field_validator("artifact_hash")
    @classmethod
    def require_computed_hash_spelling(cls, value: str) -> str:
        if re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None:
            raise ValueError("Expected canonical lowercase SHA-256 digest")
        return value


class CompletePreprocessingCommand(_PreparationDTO):
    preprocessing_operation_id: uuid.UUID
    prepared_data_ref: PublishedPreparedDataDescriptor
    completion: PreprocessingCompletionEnvelope

    @model_validator(mode="after")
    def require_producer_identity(self) -> Self:
        _, producer = _published_identity(self.prepared_data_ref.artifact_ref)
        if producer != self.preprocessing_operation_id:
            raise ValueError("Published reference must belong to the exact operation")
        return self


class FailPreprocessingCommand(_PreparationDTO):
    preprocessing_operation_id: uuid.UUID
    error_info: PreprocessingErrorInfo


class PreprocessingOperationSnapshot(_PreprocessingContext):
    id: uuid.UUID
    status: PreprocessingStatus
    started_at: AwareDatetime | None
    completed_at: AwareDatetime | None
    error_info: PreprocessingErrorInfo | None
    preprocessing_summary: StrictStr | None = None
    applied_config: ImmutableJSONObject | None = None
    output_metadata: ImmutableJSONObject | None = None

    @model_validator(mode="after")
    def require_consistent_evidence(self) -> Self:
        terminal = self.status in {PreprocessingStatus.SUCCEEDED, PreprocessingStatus.FAILED}
        if terminal != (self.completed_at is not None):
            raise ValueError("Only terminal operations have completed_at")
        if self.status == PreprocessingStatus.CREATED and self.started_at is not None:
            raise ValueError("CREATED operations have no admission timestamp")
        if self.status in {PreprocessingStatus.RUNNING, PreprocessingStatus.SUCCEEDED}:
            if self.started_at is None:
                raise ValueError("Admitted operations require started_at")
        if self.started_at is not None and self.completed_at is not None:
            if self.completed_at < self.started_at:
                raise ValueError("Completion cannot precede admission")
        if (self.status == PreprocessingStatus.FAILED) != (self.error_info is not None):
            raise ValueError("Only FAILED operations have error_info")
        if self.status == PreprocessingStatus.SUCCEEDED:
            envelope = PreprocessingCompletionEnvelope.model_validate(
                json_object_value(self.metadata.get("completion"))
            )
            if (
                self.preprocessing_summary != envelope.preprocessing_summary
                or self.applied_config != envelope.applied_config
                or self.output_metadata != envelope.output_metadata
            ):
                raise ValueError("Projected completion fields must match the stored envelope")
        elif "completion" in self.metadata or any(
            value is not None
            for value in (self.preprocessing_summary, self.applied_config, self.output_metadata)
        ):
            raise ValueError("Unsuccessful operations have no completion evidence")
        return self


class PreparedDataArtifactSnapshot(PublishedPreparedDataDescriptor):
    id: uuid.UUID
    preprocessing_operation_id: uuid.UUID
    created_at: AwareDatetime

    @model_validator(mode="after")
    def require_producer_identity(self) -> Self:
        _, producer = _published_identity(self.artifact_ref)
        if producer != self.preprocessing_operation_id:
            raise ValueError("Artifact reference must belong to its producing operation")
        return self


class PreprocessingCompletion(_PreparationDTO):
    operation: PreprocessingOperationSnapshot
    prepared_data_artifact: PreparedDataArtifactSnapshot

    @model_validator(mode="after")
    def require_success_and_provenance(self) -> Self:
        workflow, producer = _published_identity(self.prepared_data_artifact.artifact_ref)
        if (
            self.operation.status != PreprocessingStatus.SUCCEEDED
            or self.operation.id != producer
            or self.operation.workflow_id != workflow
        ):
            raise ValueError("Completion requires successful exact Workflow/producer provenance")
        return self
