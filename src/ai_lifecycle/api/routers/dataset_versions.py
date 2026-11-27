"""FastAPI router for DatasetVersion resources.

Preserves the architecture rule:
API routers NEVER import .models or .repository.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from ai_lifecycle.api.dependencies import (
    get_current_actor,
    get_dataset_command_service,
    get_dataset_query_service,
)
from ai_lifecycle.api.schemas import CreateDatasetVersionRequest
from ai_lifecycle.common.authorization import ActorContext
from ai_lifecycle.dataset.schemas import (
    CreateDatasetVersionCommand,
    DatasetVersionSnapshot,
)
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService

router = APIRouter(prefix="/dataset-versions", tags=["dataset-versions"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=DatasetVersionSnapshot,
)
def create_dataset_version(
    request: CreateDatasetVersionRequest,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[DatasetCommandService, Depends(get_dataset_command_service)],
) -> DatasetVersionSnapshot:
    """Create a new version for an existing Dataset."""
    command = CreateDatasetVersionCommand(
        dataset_id=request.dataset_id,
        manifest_ref=request.manifest_ref,
        content_identity=request.content_identity,
        metadata=request.metadata,
    )
    return command_service.create_dataset_version(command, actor)


@router.get(
    "/{dataset_version_id}",
    status_code=status.HTTP_200_OK,
    response_model=DatasetVersionSnapshot,
)
def get_dataset_version(
    dataset_version_id: uuid.UUID,
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[DatasetQueryService, Depends(get_dataset_query_service)],
) -> DatasetVersionSnapshot:
    """Get a DatasetVersion by ID."""
    return query_service.require_dataset_version(dataset_version_id)
