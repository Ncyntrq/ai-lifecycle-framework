"""FastAPI router for Dataset resources.

Preserves the architecture rule:
API routers NEVER import .models or .repository.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from ai_lifecycle.api.dependencies import (
    get_current_actor,
    get_dataset_command_service,
    get_dataset_query_service,
    get_db_session,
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
    session: Annotated[Session, Depends(get_db_session)],
    query_service: Annotated[DatasetQueryService, Depends(get_dataset_query_service)],
) -> list[DatasetSnapshot]:
    """List all registered datasets."""
    rows = session.execute(text("SELECT id FROM datasets ORDER BY created_at ASC")).fetchall()
    snapshots: list[DatasetSnapshot] = []
    for (dataset_id,) in rows:
        ds = query_service.get_dataset(uuid.UUID(str(dataset_id)))
        if ds is not None:
            snapshots.append(ds)
    return snapshots


@router.get(
    "/{dataset_id}",
    status_code=status.HTTP_200_OK,
    response_model=DatasetSnapshot,
)
def get_dataset(
    dataset_id: uuid.UUID,
    query_service: Annotated[DatasetQueryService, Depends(get_dataset_query_service)],
) -> DatasetSnapshot:
    """Get a Dataset by ID."""
    dataset = query_service.get_dataset(dataset_id)
    if dataset is None:
        raise DatasetNotFoundError(dataset_id)
    return dataset
