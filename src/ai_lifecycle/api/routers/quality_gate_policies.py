"""FastAPI router for Quality Gate Policy resources.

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
    get_quality_gate_policy_command_service,
    get_quality_gate_policy_query_service,
)
from ai_lifecycle.api.schemas import RegisterQualityGatePolicyRequest
from ai_lifecycle.common.authorization import ActorContext
from ai_lifecycle.domain_contract import (
    CombinationRule,
    ComparisonOperator,
    QualityGateCondition,
)
from ai_lifecycle.evaluation.schemas import (
    QualityGatePolicySnapshot,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.service import (
    QualityGatePolicyCommandService,
    QualityGatePolicyQueryService,
)

router = APIRouter(prefix="/quality-gate-policies", tags=["quality-gate-policies"])


OPERATOR_MAP = {
    ">=": ComparisonOperator.GREATER_THAN_OR_EQUAL,
    ">": ComparisonOperator.GREATER_THAN,
    "<=": ComparisonOperator.LESS_THAN_OR_EQUAL,
    "<": ComparisonOperator.LESS_THAN,
    "==": ComparisonOperator.EQUAL,
    "=": ComparisonOperator.EQUAL,
}


def _to_comparison_operator(op: str) -> ComparisonOperator:
    if op in OPERATOR_MAP:
        return OPERATOR_MAP[op]
    return ComparisonOperator(op)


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
            operator=_to_comparison_operator(c.operator),
            threshold=c.threshold,
        )
        for c in request.conditions
    )
    command = RegisterQualityGatePolicyCommand(
        policy_key=request.policy_key,
        version=request.version,
        source_plugin_registration_id=request.source_plugin_registration_id,
        conditions=conditions,
        combination_rule=CombinationRule(request.combination_rule),
        metadata=request.metadata,
    )
    return command_service.register_policy(command, actor)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[QualityGatePolicySnapshot],
)
def list_policies(
    session: Annotated[Session, Depends(get_db_session)],
    query_service: Annotated[
        QualityGatePolicyQueryService, Depends(get_quality_gate_policy_query_service)
    ],
) -> list[QualityGatePolicySnapshot]:
    """List all registered Quality Gate Policies."""
    rows = session.execute(
        text("SELECT id FROM quality_gate_policies ORDER BY created_at ASC")
    ).fetchall()
    snapshots: list[QualityGatePolicySnapshot] = []
    for (policy_id,) in rows:
        policy = query_service.get_policy(uuid.UUID(str(policy_id)))
        if policy is not None:
            snapshots.append(policy)
    return snapshots


@router.get(
    "/{policy_id}",
    status_code=status.HTTP_200_OK,
    response_model=QualityGatePolicySnapshot,
)
def get_policy(
    policy_id: uuid.UUID,
    query_service: Annotated[
        QualityGatePolicyQueryService, Depends(get_quality_gate_policy_query_service)
    ],
) -> QualityGatePolicySnapshot:
    """Get a Quality Gate Policy by ID."""
    return query_service.require_policy(policy_id)
