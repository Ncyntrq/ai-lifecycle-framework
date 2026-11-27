"""FastAPI router for Workflow lifecycle management.

Preserves the architecture rule:
API routers NEVER import .models, .repository, or sqlalchemy.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from ai_lifecycle.api.dependencies import (
    get_current_actor,
    get_orchestrator,
    get_workflow_command_service,
    get_workflow_query_service,
)
from ai_lifecycle.api.schemas import CreateWorkflowRequest
from ai_lifecycle.common.authorization import ActorContext
from ai_lifecycle.workflow.orchestrator import (
    WorkflowOrchestrationOutcome,
    WorkflowOrchestrator,
)
from ai_lifecycle.workflow.schemas import (
    CreateWorkflowCommand,
    WorkflowSnapshot,
)
from ai_lifecycle.workflow.service import (
    WorkflowCommandService,
    WorkflowQueryService,
)
from ai_lifecycle.workflow.stage_projection import WorkflowStageView
from ai_lifecycle.workflow.state import WorkflowState

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=WorkflowSnapshot,
)
def create_workflow(
    request: CreateWorkflowRequest,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[WorkflowCommandService, Depends(get_workflow_command_service)],
) -> WorkflowSnapshot:
    """Create a new Workflow instance."""
    lifecycle_cfg = request.lifecycle_config.to_domain_config()

    command = CreateWorkflowCommand(
        source_dataset_version_id=request.source_dataset_version_id,
        evaluation_dataset_version_id=request.evaluation_dataset_version_id,
        plugin_registration_id=request.plugin_registration_id,
        quality_gate_policy_id=request.quality_gate_policy_id,
        lifecycle_config=lifecycle_cfg,
        metadata=request.metadata,
    )
    return command_service.create_workflow(command, actor)


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[WorkflowSnapshot],
)
def list_workflows(
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[WorkflowQueryService, Depends(get_workflow_query_service)],
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
    state: Annotated[WorkflowState | None, Query()] = None,
) -> list[WorkflowSnapshot]:
    """List workflows with deterministic bounded pagination and optional state filter."""
    return list(query_service.list_workflows(limit=limit, offset=offset, state=state))


@router.get(
    "/{workflow_id}",
    status_code=status.HTTP_200_OK,
    response_model=WorkflowSnapshot,
)
def get_workflow(
    workflow_id: uuid.UUID,
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[WorkflowQueryService, Depends(get_workflow_query_service)],
) -> WorkflowSnapshot:
    """Get a Workflow snapshot by ID."""
    return query_service.require_workflow(workflow_id)


@router.post(
    "/{workflow_id}/start",
    status_code=status.HTTP_200_OK,
    response_model=WorkflowSnapshot,
)
def start_workflow(
    workflow_id: uuid.UUID,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    command_service: Annotated[WorkflowCommandService, Depends(get_workflow_command_service)],
) -> WorkflowSnapshot:
    """Start workflow execution (CREATED -> IN_PROGRESS or FAILED)."""
    return command_service.start_workflow(workflow_id, actor)


@router.post(
    "/{workflow_id}/run",
    status_code=status.HTTP_200_OK,
    response_model=WorkflowOrchestrationOutcome,
)
def run_workflow(
    workflow_id: uuid.UUID,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    orchestrator: Annotated[WorkflowOrchestrator, Depends(get_orchestrator)],
) -> WorkflowOrchestrationOutcome:
    """Orchestrate workflow execution sequentially until review or terminal state.

    Never returns 500 for business outcomes like VALIDATION_FAILED, GATE_FAILED,
    or FAILED; always returns HTTP 200 with WorkflowOrchestrationOutcome DTO.
    """
    return orchestrator.run_until_review_or_terminal(workflow_id, actor)


@router.get(
    "/{workflow_id}/stage",
    status_code=status.HTTP_200_OK,
    response_model=WorkflowStageView,
)
def get_workflow_stage(
    workflow_id: uuid.UUID,
    _actor: Annotated[ActorContext, Depends(get_current_actor)],
    query_service: Annotated[WorkflowQueryService, Depends(get_workflow_query_service)],
) -> WorkflowStageView:
    """Derive current lifecycle display stage projection."""
    return query_service.derive_current_stage(workflow_id)
