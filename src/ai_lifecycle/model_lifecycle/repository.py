"""Private persistence repositories for TrainingRun and ModelVersion."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_lifecycle.model_lifecycle.models import ModelVersion, TrainingRun


class TrainingRunRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, training_run: TrainingRun) -> None:
        self._session.add(training_run)

    def get(self, training_run_id: uuid.UUID) -> TrainingRun | None:
        return self._session.get(TrainingRun, training_run_id, populate_existing=True)

    def get_for_update(self, training_run_id: uuid.UUID) -> TrainingRun | None:
        statement = (
            select(TrainingRun)
            .where(TrainingRun.id == training_run_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return self._session.scalar(statement)

    def find_by_workflow(self, workflow_id: uuid.UUID) -> TrainingRun | None:
        statement = (
            select(TrainingRun)
            .where(TrainingRun.workflow_id == workflow_id)
            .execution_options(populate_existing=True)
        )
        return self._session.scalar(statement)


class ModelVersionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, model_version: ModelVersion) -> None:
        self._session.add(model_version)

    def get(self, model_version_id: uuid.UUID) -> ModelVersion | None:
        return self._session.get(ModelVersion, model_version_id, populate_existing=True)

    def find_by_training_run(self, training_run_id: uuid.UUID) -> ModelVersion | None:
        statement = (
            select(ModelVersion)
            .where(ModelVersion.training_run_id == training_run_id)
            .execution_options(populate_existing=True)
        )
        return self._session.scalar(statement)
