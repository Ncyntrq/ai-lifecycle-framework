"""FastAPI router for Human Review tasks and decisions.

Preserves the architecture rule:
API routers NEVER import .models, .repository, or sqlalchemy.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from ai_lifecycle.api.dependencies import (
    get_current_actor,
    get_human_review_query_service,
    get_workflow_command_service,
)
from ai_lifecycle.api.schemas import SubmitReviewDecisionRequest
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.human_review.schemas import (
    ReviewTaskEvidenceView,
    ReviewTaskSnapshot,
)
from ai_lifecycle.human_review.service import HumanReviewQueryService
from ai_lifecycle.workflow.review_contracts import (
    HumanReviewDecisionOutcome,
    SubmitWorkflowReviewCommand,
)
from ai_lifecycle.workflow.service import WorkflowCommandService

router = APIRouter(prefix="/review-tasks", tags=["review-tasks"])


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[ReviewTaskSnapshot],
)
def list_pending_review_tasks(
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[HumanReviewQueryService, Depends(get_human_review_query_service)],
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
) -> list[ReviewTaskSnapshot]:
    """List pending review tasks awaiting human reviewer decision."""
    return list(query_service.list_pending_review_tasks(limit=limit))


@router.get(
    "/{review_task_id}",
    status_code=status.HTTP_200_OK,
    response_model=ReviewTaskSnapshot,
)
def get_review_task(
    review_task_id: uuid.UUID,
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[HumanReviewQueryService, Depends(get_human_review_query_service)],
) -> ReviewTaskSnapshot:
    """Get a ReviewTask by ID."""
    return query_service.require_review_task(review_task_id)


@router.get(
    "/{review_task_id}/detail",
    status_code=status.HTTP_200_OK,
    response_model=ReviewTaskEvidenceView,
)
def get_review_task_detail(
    review_task_id: uuid.UUID,
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[HumanReviewQueryService, Depends(get_human_review_query_service)],
) -> ReviewTaskEvidenceView:
    """Get assembled review evidence projection for a ReviewTask."""
    return query_service.get_review_task_detail(review_task_id)


@router.post(
    "/{review_task_id}/decisions",
    status_code=status.HTTP_200_OK,
    response_model=HumanReviewDecisionOutcome,
)
def submit_review_decision(
    review_task_id: uuid.UUID,
    request: SubmitReviewDecisionRequest,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[WorkflowCommandService, Depends(get_workflow_command_service)],
    query_service: Annotated[HumanReviewQueryService, Depends(get_human_review_query_service)],
) -> HumanReviewDecisionOutcome:
    """Submit a human review decision (APPROVE or REJECT).

    Enforces Role.REVIEWER before any DB lookup to eliminate 404 existence oracles.
    Returns HTTP 200 with HumanReviewDecisionOutcome DTO even for REJECT outcomes
    (negative business decision, never 500!).
    """
    require_role(actor, Role.REVIEWER)

    wf_id = request.workflow_id
    if wf_id is None:
        detail = query_service.get_review_task_detail(review_task_id)
        wf_id = detail.workflow_id

    command = SubmitWorkflowReviewCommand(
        workflow_id=wf_id,
        review_task_id=review_task_id,
        decision=request.decision,
        comment=request.comment,
        metadata=request.metadata,
    )
    return command_service.submit_review_decision(command, actor)
