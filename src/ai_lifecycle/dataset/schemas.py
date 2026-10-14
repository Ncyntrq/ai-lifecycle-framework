import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class RegisterDatasetCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    description: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class CreateDatasetVersionCommand(BaseModel):
    model_config = ConfigDict(frozen=True)

    dataset_id: uuid.UUID
    manifest_ref: str
    content_identity: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class DatasetSnapshot(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: uuid.UUID
    name: str
    description: str
    created_at: datetime
    created_by: uuid.UUID
    metadata: dict[str, Any]


class DatasetVersionSnapshot(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: uuid.UUID
    dataset_id: uuid.UUID
    version: int
    manifest_ref: str
    content_identity: str
    created_at: datetime
    created_by: uuid.UUID
    metadata: dict[str, Any]
