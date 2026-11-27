"""FastAPI router for Dataset resources.

Preserves the architecture rule:
API routers NEVER import .models, .repository, or sqlalchemy.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from ai_lifecycle.api.dependencies import (
    get_current_actor,
    get_dataset_command_service,
    get_dataset_query_service,
)
from ai_lifecycle.api.schemas import CreateDatasetRequest
from ai_lifecycle.common.authorization import ActorContext
from ai_lifecycle.dataset.errors import DatasetNotFoundError
from ai_lifecycle.dataset.schemas import DatasetSnapshot, RegisterDatasetCommand
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=DatasetSnapshot,
)
def create_dataset(
    request: CreateDatasetRequest,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[DatasetCommandService, Depends(get_dataset_command_service)],
) -> DatasetSnapshot:
    """Register a new Dataset."""
    command = RegisterDatasetCommand(
        name=request.name,
        description=request.description,
        metadata=request.metadata,
    )
    return command_service.register_dataset(command, actor)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[DatasetSnapshot],
)
def list_datasets(
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[DatasetQueryService, Depends(get_dataset_query_service)],
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
) -> list[DatasetSnapshot]:
    """List registered datasets with deterministic bounded pagination."""
    return list(query_service.list_datasets(limit=limit, offset=offset))


@router.get(
    "/{dataset_id}",
    status_code=status.HTTP_200_OK,
    response_model=DatasetSnapshot,
)
def get_dataset(
    dataset_id: uuid.UUID,
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[DatasetQueryService, Depends(get_dataset_query_service)],
) -> DatasetSnapshot:
    """Get a Dataset by ID."""
    dataset = query_service.get_dataset(dataset_id)
    if dataset is None:
        raise DatasetNotFoundError(dataset_id)
    return dataset
