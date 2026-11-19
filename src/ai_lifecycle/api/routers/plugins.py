"""FastAPI router for Plugin registration resources.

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
    get_db_session,
    get_plugin_command_service,
    get_plugin_query_service,
)
from ai_lifecycle.api.schemas import RegisterPluginRequest
from ai_lifecycle.common.authorization import ActorContext
from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.plugin_management.schemas import (
    PluginRegistrationSnapshot,
    RegisterPluginCommand,
)
from ai_lifecycle.plugin_management.service import (
    PluginRegistryCommandService,
    PluginRegistryQueryService,
)

router = APIRouter(prefix="/plugins", tags=["plugins"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=PluginRegistrationSnapshot,
)
def register_plugin(
    request: RegisterPluginRequest,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[PluginRegistryCommandService, Depends(get_plugin_command_service)],
) -> PluginRegistrationSnapshot:
    """Register a new plugin artifact and capability manifest."""
    command = RegisterPluginCommand(
        plugin_id=request.plugin_id,
        version=request.version,
        name=request.name,
        domain_type=request.domain_type,
        capabilities=frozenset(PluginCapability(c) for c in request.capabilities),
        artifact_ref=request.artifact_ref,
        artifact_hash=request.artifact_hash,
        registration_metadata=request.registration_metadata,
    )
    return command_service.register_plugin(command, actor)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[PluginRegistrationSnapshot],
)
def list_plugins(
    session: Annotated[Session, Depends(get_db_session)],
    query_service: Annotated[PluginRegistryQueryService, Depends(get_plugin_query_service)],
) -> list[PluginRegistrationSnapshot]:
    """List all registered plugins."""
    rows = session.execute(
        text("SELECT id FROM plugin_registrations ORDER BY registered_at ASC")
    ).fetchall()
    snapshots: list[PluginRegistrationSnapshot] = []
    for (plugin_id,) in rows:
        reg = query_service.get_registration(uuid.UUID(str(plugin_id)))
        if reg is not None:
            snapshots.append(reg)
    return snapshots


@router.get(
    "/{plugin_registration_id}",
    status_code=status.HTTP_200_OK,
    response_model=PluginRegistrationSnapshot,
)
def get_plugin(
    plugin_registration_id: uuid.UUID,
    query_service: Annotated[PluginRegistryQueryService, Depends(get_plugin_query_service)],
) -> PluginRegistrationSnapshot:
    """Get a plugin registration by ID."""
    return query_service.require_registration(plugin_registration_id)


@router.post(
    "/{plugin_registration_id}/enable",
    status_code=status.HTTP_200_OK,
    response_model=PluginRegistrationSnapshot,
)
def enable_plugin(
    plugin_registration_id: uuid.UUID,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[PluginRegistryCommandService, Depends(get_plugin_command_service)],
) -> PluginRegistrationSnapshot:
    """Enable a disabled plugin."""
    return command_service.enable_plugin(plugin_registration_id, actor)


@router.post(
    "/{plugin_registration_id}/disable",
    status_code=status.HTTP_200_OK,
    response_model=PluginRegistrationSnapshot,
)
def disable_plugin(
    plugin_registration_id: uuid.UUID,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[PluginRegistryCommandService, Depends(get_plugin_command_service)],
) -> PluginRegistrationSnapshot:
    """Disable an active plugin."""
    return command_service.disable_plugin(plugin_registration_id, actor)
