import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ai_lifecycle.dataset.models import (
    Dataset,
    DatasetVersion,
    PreparedDataArtifact,
    PreprocessingOperation,
)


class DatasetRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add_preprocessing_operation(self, operation: PreprocessingOperation) -> None:
        self._session.add(operation)

    def add_prepared_data_artifact(self, artifact: PreparedDataArtifact) -> None:
        self._session.add(artifact)

    def get_preprocessing_operation(
        self, operation_id: uuid.UUID, *, for_update: bool = False
    ) -> PreprocessingOperation | None:
        statement = (
            select(PreprocessingOperation)
            .where(PreprocessingOperation.id == operation_id)
            .execution_options(populate_existing=True)
        )
        if for_update:
            statement = statement.with_for_update()
        return self._session.scalars(statement).one_or_none()

    def find_preprocessing_operation_by_workflow(
        self, workflow_id: uuid.UUID
    ) -> PreprocessingOperation | None:
        statement = (
            select(PreprocessingOperation)
            .where(PreprocessingOperation.workflow_id == workflow_id)
            .execution_options(populate_existing=True)
        )
        return self._session.scalars(statement).one_or_none()

    def get_prepared_data_artifact(self, artifact_id: uuid.UUID) -> PreparedDataArtifact | None:
        statement = (
            select(PreparedDataArtifact)
            .where(PreparedDataArtifact.id == artifact_id)
            .execution_options(populate_existing=True)
        )
        return self._session.scalars(statement).one_or_none()

    def find_prepared_data_artifact_by_operation(
        self, operation_id: uuid.UUID
    ) -> PreparedDataArtifact | None:
        statement = (
            select(PreparedDataArtifact)
            .where(PreparedDataArtifact.preprocessing_operation_id == operation_id)
            .execution_options(populate_existing=True)
        )
        return self._session.scalars(statement).one_or_none()

    def get_preprocessing_evidence(
        self,
        *,
        operation_id: uuid.UUID | None = None,
        workflow_id: uuid.UUID | None = None,
        artifact_id: uuid.UUID | None = None,
    ) -> tuple[PreprocessingOperation, PreparedDataArtifact | None] | None:
        """Read the pair in one statement, avoiding a concurrent-completion split read."""
        if sum(value is not None for value in (operation_id, workflow_id, artifact_id)) != 1:
            raise ValueError("Exactly one preparation evidence identity is required")
        statement = (
            select(PreprocessingOperation, PreparedDataArtifact)
            .outerjoin(
                PreparedDataArtifact,
                PreparedDataArtifact.preprocessing_operation_id == PreprocessingOperation.id,
            )
            .execution_options(populate_existing=True)
        )
        if operation_id is not None:
            statement = statement.where(PreprocessingOperation.id == operation_id)
        elif workflow_id is not None:
            statement = statement.where(PreprocessingOperation.workflow_id == workflow_id)
        else:
            statement = statement.where(PreparedDataArtifact.id == artifact_id)
        result = self._session.execute(statement).one_or_none()
        return None if result is None else (result[0], result[1])

    def add_dataset(self, dataset: Dataset) -> None:
        self._session.add(dataset)

    def get_dataset(self, dataset_id: uuid.UUID) -> Dataset | None:
        return self._session.get(Dataset, dataset_id, populate_existing=True)

    def list_datasets(self, limit: int = 100, offset: int = 0) -> list[Dataset]:
        statement = (
            select(Dataset)
            .order_by(Dataset.created_at.asc(), Dataset.id.asc())
            .limit(limit)
            .offset(offset)
            .execution_options(populate_existing=True)
        )
        return list(self._session.scalars(statement).all())

    def find_dataset_by_name(self, name: str) -> Dataset | None:
        statement = (
            select(Dataset)
            .where(Dataset.name == name)
            .order_by(Dataset.created_at.asc(), Dataset.id.asc())
            .limit(1)
            .execution_options(populate_existing=True)
        )
        return self._session.scalar(statement)

    def get_dataset_for_update(self, dataset_id: uuid.UUID) -> Dataset | None:
        statement = (
            select(Dataset)
            .where(Dataset.id == dataset_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return self._session.scalar(statement)

    def add_dataset_version(self, dataset_version: DatasetVersion) -> None:
        self._session.add(dataset_version)

    def get_dataset_version(
        self,
        dataset_version_id: uuid.UUID,
    ) -> DatasetVersion | None:
        return self._session.get(DatasetVersion, dataset_version_id, populate_existing=True)

    def list_dataset_versions(
        self,
        dataset_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DatasetVersion]:
        statement = (
            select(DatasetVersion)
            .where(DatasetVersion.dataset_id == dataset_id)
            .order_by(DatasetVersion.version.asc(), DatasetVersion.id.asc())
            .limit(limit)
            .offset(offset)
            .execution_options(populate_existing=True)
        )
        return list(self._session.scalars(statement).all())

    def find_dataset_version_by_content(
        self,
        dataset_id: uuid.UUID,
        manifest_ref: str,
        content_identity: str,
    ) -> DatasetVersion | None:
        statement = (
            select(DatasetVersion)
            .where(
                DatasetVersion.dataset_id == dataset_id,
                DatasetVersion.manifest_ref == manifest_ref,
                DatasetVersion.content_identity == content_identity,
            )
            .order_by(DatasetVersion.version.asc(), DatasetVersion.id.asc())
            .limit(1)
            .execution_options(populate_existing=True)
        )
        return self._session.scalar(statement)

    def next_version_number(self, dataset_id: uuid.UUID) -> int:
        statement = select(func.max(DatasetVersion.version)).where(
            DatasetVersion.dataset_id == dataset_id
        )

        current_version = self._session.scalar(statement)

        if current_version is None:
            return 1

        return int(current_version) + 1
