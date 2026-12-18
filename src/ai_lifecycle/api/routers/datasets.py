"""FastAPI router for Dataset resources.

Preserves the architecture rule:
API routers NEVER import .models, .repository, or sqlalchemy.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status

from ai_lifecycle.api.dependencies import (
    get_current_actor,
    get_dataset_command_service,
    get_dataset_query_service,
)
from ai_lifecycle.api.schemas import CreateDatasetRequest, NonBlankStr255
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.dataset.errors import DatasetNotFoundError, DatasetUploadTooLargeError
from ai_lifecycle.dataset.schemas import (
    CreateDatasetVersionCommand,
    DatasetSnapshot,
    DatasetVersionSnapshot,
    RegisterDatasetCommand,
)
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService
from ai_lifecycle.dataset.upload import extract_and_seal_dataset_zip
from ai_lifecycle.infrastructure.config import get_settings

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


@router.get(
    "/{dataset_id}/versions",
    status_code=status.HTTP_200_OK,
    response_model=list[DatasetVersionSnapshot],
)
def list_dataset_versions(
    dataset_id: uuid.UUID,
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[DatasetQueryService, Depends(get_dataset_query_service)],
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
) -> list[DatasetVersionSnapshot]:
    """List registered DatasetVersions for a Dataset with deterministic pagination."""
    return list(query_service.list_dataset_versions(dataset_id, limit=limit, offset=offset))


@router.post(
    "/{dataset_id}/versions/upload",
    status_code=status.HTTP_201_CREATED,
    response_model=DatasetVersionSnapshot,
)
async def upload_dataset_version_zip(
    dataset_id: uuid.UUID,
    request: Request,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[DatasetCommandService, Depends(get_dataset_command_service)],
    query_service: Annotated[DatasetQueryService, Depends(get_dataset_query_service)],
    split: Annotated[NonBlankStr255 | None, Query()] = None,
    note: Annotated[NonBlankStr255 | None, Query()] = None,
) -> DatasetVersionSnapshot:
    """Upload a dataset ZIP archive (manifest.json + images) and create a DatasetVersion."""
    require_role(actor, Role.ML_ENGINEER)
    if query_service.get_dataset(dataset_id) is None:
        raise DatasetNotFoundError(dataset_id)

    settings = get_settings()
    max_bytes = settings.max_dataset_upload_bytes
    chunks: list[bytes] = []
    total_read = 0
    async for chunk in request.stream():
        if not chunk:
            continue
        total_read += len(chunk)
        if total_read > max_bytes:
            raise DatasetUploadTooLargeError(f"Uploaded archive exceeds limit ({max_bytes} bytes)")
        chunks.append(chunk)

    manifest_ref, content_identity, upload_meta = extract_and_seal_dataset_zip(
        b"".join(chunks),
        artifact_root=settings.artifact_root,
        dataset_id=dataset_id,
        max_compressed_bytes=max_bytes,
    )
    if split is not None:
        upload_meta["split"] = split
    if note is not None:
        upload_meta["note"] = note

    command = CreateDatasetVersionCommand(
        dataset_id=dataset_id,
        manifest_ref=manifest_ref,
        content_identity=content_identity,
        metadata=upload_meta,
    )
    return command_service.create_dataset_version(command, actor)
