import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.state import WorkflowState


class WorkflowRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, workflow: Workflow) -> None:
        self._session.add(workflow)

    def get(self, workflow_id: uuid.UUID) -> Workflow | None:
        return self._session.get(Workflow, workflow_id, populate_existing=True)

    def get_for_update(self, workflow_id: uuid.UUID) -> Workflow | None:
        statement = (
            select(Workflow)
            .where(Workflow.id == workflow_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return self._session.scalar(statement)

    def list_workflows(
        self,
        limit: int = 100,
        offset: int = 0,
        *,
        state: WorkflowState | None = None,
    ) -> list[Workflow]:
        statement = select(Workflow)
        if state is not None:
            statement = statement.where(Workflow.state == state)
        statement = (
            statement.order_by(Workflow.created_at.asc(), Workflow.id.asc())
            .limit(limit)
            .offset(offset)
            .execution_options(populate_existing=True)
        )
        return list(self._session.scalars(statement).all())

    def find_created_matching(
        self,
        *,
        source_dataset_version_id: uuid.UUID,
        evaluation_dataset_version_id: uuid.UUID,
        plugin_registration_id: uuid.UUID,
        quality_gate_policy_id: uuid.UUID,
        initiated_by: uuid.UUID,
    ) -> Workflow | None:
        statement = (
            select(Workflow)
            .where(
                Workflow.state == WorkflowState.CREATED,
                Workflow.source_dataset_version_id == source_dataset_version_id,
                Workflow.evaluation_dataset_version_id == evaluation_dataset_version_id,
                Workflow.plugin_registration_id == plugin_registration_id,
                Workflow.quality_gate_policy_id == quality_gate_policy_id,
                Workflow.initiated_by == initiated_by,
            )
            .order_by(Workflow.created_at.asc(), Workflow.id.asc())
            .limit(1)
            .execution_options(populate_existing=True)
        )
        return self._session.scalar(statement)


class ValidationResultRepository:
    """Append and read official evidence; no evidence update operation."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, result: ValidationResult) -> None:
        self._session.add(result)

    def get(self, result_id: uuid.UUID) -> ValidationResult | None:
        return self._session.get(ValidationResult, result_id, populate_existing=True)

    def find_by_workflow(self, workflow_id: uuid.UUID) -> ValidationResult | None:
        return self._session.scalar(
            select(ValidationResult)
            .where(ValidationResult.workflow_id == workflow_id)
            .execution_options(populate_existing=True)
        )
