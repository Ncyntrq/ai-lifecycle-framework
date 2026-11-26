import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from ai_lifecycle.common.immutable_json import ImmutableJSONObject


class RegisterDatasetCommand(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", validate_default=True)

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
    description: str
    metadata: ImmutableJSONObject = Field(default_factory=dict)


class CreateDatasetVersionCommand(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", validate_default=True)

    dataset_id: uuid.UUID
    manifest_ref: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    content_identity: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    metadata: ImmutableJSONObject = Field(default_factory=dict)


class DatasetSnapshot(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", validate_default=True)

    id: uuid.UUID
    name: str
    description: str
    created_at: datetime
    created_by: uuid.UUID
    metadata: ImmutableJSONObject


class DatasetVersionSnapshot(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", validate_default=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    version: int
    manifest_ref: str
    content_identity: str
    created_at: datetime
    created_by: uuid.UUID
    metadata: ImmutableJSONObject
