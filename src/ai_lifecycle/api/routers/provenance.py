"""FastAPI router for Provenance DAG reconstruction and Audit Events.

Preserves the architecture rule:
API routers NEVER import .models or .repository.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from ai_lifecycle.api.dependencies import (
    get_audit_query_service,
    get_provenance_query_service,
)
from ai_lifecycle.audit_provenance.provenance import ProvenanceQueryService
from ai_lifecycle.audit_provenance.schemas import (
    AuditEventSnapshot,
    AuditEventType,
    ModelProvenanceView,
    ReviewDecisionProvenanceView,
    WorkflowProvenanceView,
)
from ai_lifecycle.audit_provenance.service import AuditQueryService

router = APIRouter(prefix="/provenance", tags=["provenance"])


@router.get(
    "/workflows/{workflow_id}",
    status_code=status.HTTP_200_OK,
    response_model=WorkflowProvenanceView,
)
def get_workflow_provenance(
    workflow_id: uuid.UUID,
    query_service: Annotated[ProvenanceQueryService, Depends(get_provenance_query_service)],
) -> WorkflowProvenanceView:
    """Reconstruct full lifecycle DAG starting from a Workflow root."""
    return query_service.get_workflow_provenance(workflow_id)


@router.get(
    "/models/{model_version_id}",
    status_code=status.HTTP_200_OK,
    response_model=ModelProvenanceView,
)
def get_model_provenance(
    model_version_id: uuid.UUID,
    query_service: Annotated[ProvenanceQueryService, Depends(get_provenance_query_service)],
) -> ModelProvenanceView:
    """Reconstruct producing lineage and downstream DAG for a ModelVersion."""
    return query_service.get_model_provenance(model_version_id)


@router.get(
    "/review-decisions/{review_decision_id}",
    status_code=status.HTTP_200_OK,
    response_model=ReviewDecisionProvenanceView,
)
def get_review_decision_provenance(
    review_decision_id: uuid.UUID,
    query_service: Annotated[ProvenanceQueryService, Depends(get_provenance_query_service)],
) -> ReviewDecisionProvenanceView:
    """Reconstruct complete upstream lineage for a ReviewDecision root."""
    return query_service.get_review_decision_provenance(review_decision_id)


@router.get(
    "/audit-events",
    status_code=status.HTTP_200_OK,
    response_model=list[AuditEventSnapshot],
)
def list_audit_events(
    query_service: Annotated[AuditQueryService, Depends(get_audit_query_service)],
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    target_type: Annotated[str | None, Query()] = None,
    event_type: Annotated[str | None, Query()] = None,
    actor_id: Annotated[uuid.UUID | None, Query()] = None,
) -> list[AuditEventSnapshot]:
    """List append-only audit events with optional filtering."""
    ev_type = AuditEventType(event_type) if event_type else None
    return list(
        query_service.list_events(
            limit=limit,
            target_type=target_type,
            event_type=ev_type,
            actor_id=actor_id,
        )
    )
