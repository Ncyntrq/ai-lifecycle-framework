"""FastAPI router for Plugin registration resources.

Preserves the architecture rule:
API routers NEVER import .models, .repository, or sqlalchemy.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from ai_lifecycle.api.dependencies import (
    get_current_actor,
    get_plugin_command_service,
    get_plugin_discovery_service,
    get_plugin_query_service,
    get_recommended_policy_resolver,
)
from ai_lifecycle.api.schemas import (
    AvailablePluginResponse,
    InspectPluginRequest,
    QualityGateConditionSchema,
    RecommendedQualityGatePolicyResponse,
    RegisterPluginRequest,
)
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.domain_contract import QualityGatePolicySpec
from ai_lifecycle.plugin_management.discovery import PluginDiscoveryService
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
        capabilities=frozenset(request.capabilities),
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
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[PluginRegistryQueryService, Depends(get_plugin_query_service)],
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
) -> list[PluginRegistrationSnapshot]:
    """List registered plugins with deterministic bounded pagination."""
    return list(query_service.list_registrations(limit=limit, offset=offset))


@router.get(
    "/available",
    status_code=status.HTTP_200_OK,
    response_model=list[AvailablePluginResponse],
)
def list_available_plugins(
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    discovery_service: Annotated[PluginDiscoveryService, Depends(get_plugin_discovery_service)],
    query_service: Annotated[PluginRegistryQueryService, Depends(get_plugin_query_service)],
    include_demo: Annotated[bool, Query()] = False,
) -> list[AvailablePluginResponse]:
    """Discover installed local plugins with computed metadata and SHA-256 hashes (ADMIN)."""
    require_role(actor, Role.ADMIN)
    registered_pairs = {
        (reg.plugin_id, reg.version) for reg in query_service.list_registrations(limit=1000)
    }
    descriptors = discovery_service.discover_available(
        include_demo=include_demo,
        registered_pairs=registered_pairs,
    )
    return [
        AvailablePluginResponse(
            plugin_id=d.plugin_id,
            version=d.version,
            name=d.name,
            domain_type=d.domain_type,
            capabilities=list(d.capabilities),
            artifact_ref=d.artifact_ref,
            artifact_hash=d.artifact_hash,
            is_demo=d.is_demo,
            already_registered=d.already_registered,
        )
        for d in descriptors
    ]


@router.post(
    "/inspect",
    status_code=status.HTTP_200_OK,
    response_model=AvailablePluginResponse,
)
def inspect_plugin_reference(
    request: InspectPluginRequest,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    discovery_service: Annotated[PluginDiscoveryService, Depends(get_plugin_discovery_service)],
    query_service: Annotated[PluginRegistryQueryService, Depends(get_plugin_query_service)],
) -> AvailablePluginResponse:
    """Inspect a plugin artifact reference and return verified metadata and hash (ADMIN)."""
    require_role(actor, Role.ADMIN)
    registered_pairs = {
        (reg.plugin_id, reg.version) for reg in query_service.list_registrations(limit=1000)
    }
    d = discovery_service.inspect_reference(
        request.artifact_ref,
        registered_pairs=registered_pairs,
    )
    return AvailablePluginResponse(
        plugin_id=d.plugin_id,
        version=d.version,
        name=d.name,
        domain_type=d.domain_type,
        capabilities=list(d.capabilities),
        artifact_ref=d.artifact_ref,
        artifact_hash=d.artifact_hash,
        is_demo=d.is_demo,
        already_registered=d.already_registered,
    )


@router.get(
    "/{plugin_registration_id}",
    status_code=status.HTTP_200_OK,
    response_model=PluginRegistrationSnapshot,
)
def get_plugin(
    plugin_registration_id: uuid.UUID,
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[PluginRegistryQueryService, Depends(get_plugin_query_service)],
) -> PluginRegistrationSnapshot:
    """Get a plugin registration by ID."""
    return query_service.require_registration(plugin_registration_id)


@router.get(
    "/{plugin_registration_id}/recommended-policy",
    status_code=status.HTTP_200_OK,
    response_model=RecommendedQualityGatePolicyResponse,
)
def get_plugin_recommended_policy(
    plugin_registration_id: uuid.UUID,
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[PluginRegistryQueryService, Depends(get_plugin_query_service)],
    policy_resolver: Annotated[
        Callable[[PluginRegistrationSnapshot], QualityGatePolicySpec],
        Depends(get_recommended_policy_resolver),
    ],
) -> RecommendedQualityGatePolicyResponse:
    """Resolve and return the plugin's declared default quality gate policy suggestion."""
    registration = query_service.require_registration(plugin_registration_id)
    policy = policy_resolver(registration)
    return RecommendedQualityGatePolicyResponse(
        plugin_registration_id=registration.id,
        plugin_id=registration.plugin_id,
        plugin_version=registration.version,
        policy_key=policy.policy_id,
        version=policy.version,
        conditions=[
            QualityGateConditionSchema(
                metric=cond.metric,
                operator=cond.operator,
                threshold=cond.threshold,
            )
            for cond in policy.conditions
        ],
        combination_rule=policy.combination_rule,
    )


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
