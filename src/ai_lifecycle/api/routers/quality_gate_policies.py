"""FastAPI router for Quality Gate Policy resources.

Preserves the architecture rule:
API routers NEVER import .models, .repository, or sqlalchemy.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from ai_lifecycle.api.dependencies import (
    get_current_actor,
    get_quality_gate_policy_command_service,
    get_quality_gate_policy_query_service,
)
from ai_lifecycle.api.schemas import RegisterQualityGatePolicyRequest
from ai_lifecycle.common.authorization import ActorContext
from ai_lifecycle.domain_contract import QualityGateCondition
from ai_lifecycle.evaluation.schemas import (
    QualityGatePolicySnapshot,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.service import (
    QualityGatePolicyCommandService,
    QualityGatePolicyQueryService,
)

router = APIRouter(prefix="/quality-gate-policies", tags=["quality-gate-policies"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=QualityGatePolicySnapshot,
)
def register_policy(
    request: RegisterQualityGatePolicyRequest,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[
        QualityGatePolicyCommandService, Depends(get_quality_gate_policy_command_service)
    ],
) -> QualityGatePolicySnapshot:
    """Register a new QualityGatePolicy."""
    conditions = tuple(
        QualityGateCondition(
            metric=c.metric,
            operator=c.operator,
            threshold=c.threshold,
        )
        for c in request.conditions
    )
    command = RegisterQualityGatePolicyCommand(
        policy_key=request.policy_key,
        version=request.version,
        source_plugin_registration_id=request.source_plugin_registration_id,
        conditions=conditions,
        combination_rule=request.combination_rule,
        metadata=request.metadata,
    )
    return command_service.register_policy(command, actor)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[QualityGatePolicySnapshot],
)
def list_policies(
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[
        QualityGatePolicyQueryService, Depends(get_quality_gate_policy_query_service)
    ],
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
) -> list[QualityGatePolicySnapshot]:
    """List registered Quality Gate Policies with deterministic bounded pagination."""
    return list(query_service.list_policies(limit=limit, offset=offset))


@router.get(
    "/{policy_id}",
    status_code=status.HTTP_200_OK,
    response_model=QualityGatePolicySnapshot,
)
def get_policy(
    policy_id: uuid.UUID,
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[
        QualityGatePolicyQueryService, Depends(get_quality_gate_policy_query_service)
    ],
) -> QualityGatePolicySnapshot:
    """Get a Quality Gate Policy by ID."""
    return query_service.require_policy(policy_id)


@router.post(
    "/{policy_id}/disable",
    status_code=status.HTTP_200_OK,
    response_model=QualityGatePolicySnapshot,
)
def disable_policy(
    policy_id: uuid.UUID,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[
        QualityGatePolicyCommandService, Depends(get_quality_gate_policy_command_service)
    ],
) -> QualityGatePolicySnapshot:
    """Disable an active Quality Gate Policy."""
    return command_service.disable_policy(policy_id, actor)
