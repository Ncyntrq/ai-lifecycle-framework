import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_lifecycle.workflow.models import ValidationResult, Workflow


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
