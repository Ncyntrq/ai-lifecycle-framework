import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_lifecycle.evaluation.models import (
    EvaluationResult,
    EvaluationRun,
    QualityGatePolicy,
    QualityGateResult,
)


class QualityGatePolicyRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, policy: QualityGatePolicy) -> None:
        self._session.add(policy)

    def get(self, policy_id: uuid.UUID) -> QualityGatePolicy | None:
        return self._session.get(QualityGatePolicy, policy_id, populate_existing=True)

    def get_for_update(self, policy_id: uuid.UUID) -> QualityGatePolicy | None:
        statement = (
            select(QualityGatePolicy)
            .where(QualityGatePolicy.id == policy_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        return self._session.scalar(statement)

    def find_exact(self, policy_key: str, version: str) -> QualityGatePolicy | None:
        statement = (
            select(QualityGatePolicy)
            .where(QualityGatePolicy.policy_key == policy_key, QualityGatePolicy.version == version)
            .execution_options(populate_existing=True)
        )
        return self._session.scalar(statement)

    def list_policies(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[QualityGatePolicy]:
        statement = (
            select(QualityGatePolicy)
            .order_by(QualityGatePolicy.created_at.asc(), QualityGatePolicy.id.asc())
            .limit(limit)
            .offset(offset)
            .execution_options(populate_existing=True)
        )
        return list(self._session.scalars(statement).all())


class EvaluationRunRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, run: EvaluationRun) -> None:
        self._session.add(run)

    def get(
        self, evaluation_run_id: uuid.UUID, *, for_update: bool = False
    ) -> EvaluationRun | None:
        statement = (
            select(EvaluationRun)
            .where(EvaluationRun.id == evaluation_run_id)
            .execution_options(populate_existing=True)
        )
        if for_update:
            statement = statement.with_for_update()
        return self._session.scalars(statement).one_or_none()

    def get_for_update(self, evaluation_run_id: uuid.UUID) -> EvaluationRun | None:
        return self.get(evaluation_run_id, for_update=True)

    def find_by_workflow(
        self, workflow_id: uuid.UUID, *, for_update: bool = False
    ) -> EvaluationRun | None:
        statement = (
            select(EvaluationRun)
            .where(EvaluationRun.workflow_id == workflow_id)
            .execution_options(populate_existing=True)
        )
        if for_update:
            statement = statement.with_for_update()
        return self._session.scalars(statement).one_or_none()

    def get_evaluation_evidence(
        self,
        *,
        evaluation_run_id: uuid.UUID | None = None,
        workflow_id: uuid.UUID | None = None,
        evaluation_result_id: uuid.UUID | None = None,
    ) -> tuple[EvaluationRun, EvaluationResult | None] | None:
        """Read run and optional result in one statement to avoid split reads."""
        if (
            sum(
                value is not None
                for value in (evaluation_run_id, workflow_id, evaluation_result_id)
            )
            != 1
        ):
            raise ValueError("Exactly one evaluation evidence identity is required")
        statement = (
            select(EvaluationRun, EvaluationResult)
            .outerjoin(EvaluationResult, EvaluationResult.evaluation_run_id == EvaluationRun.id)
            .execution_options(populate_existing=True)
        )
        if evaluation_run_id is not None:
            statement = statement.where(EvaluationRun.id == evaluation_run_id)
        elif workflow_id is not None:
            statement = statement.where(EvaluationRun.workflow_id == workflow_id)
        else:
            statement = statement.where(EvaluationResult.id == evaluation_result_id)
        result = self._session.execute(statement).one_or_none()
        return None if result is None else (result[0], result[1])


class EvaluationResultRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, result: EvaluationResult) -> None:
        self._session.add(result)

    def get(
        self, evaluation_result_id: uuid.UUID, *, for_update: bool = False
    ) -> EvaluationResult | None:
        statement = (
            select(EvaluationResult)
            .where(EvaluationResult.id == evaluation_result_id)
            .execution_options(populate_existing=True)
        )
        if for_update:
            statement = statement.with_for_update()
        return self._session.scalars(statement).one_or_none()

    def get_for_update(self, evaluation_result_id: uuid.UUID) -> EvaluationResult | None:
        return self.get(evaluation_result_id, for_update=True)

    def find_by_run(self, evaluation_run_id: uuid.UUID) -> EvaluationResult | None:
        statement = (
            select(EvaluationResult)
            .where(EvaluationResult.evaluation_run_id == evaluation_run_id)
            .execution_options(populate_existing=True)
        )
        return self._session.scalars(statement).one_or_none()


class QualityGateResultRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, result: QualityGateResult) -> None:
        self._session.add(result)

    def get(self, quality_gate_result_id: uuid.UUID) -> QualityGateResult | None:
        statement = (
            select(QualityGateResult)
            .where(QualityGateResult.id == quality_gate_result_id)
            .execution_options(populate_existing=True)
        )
        return self._session.scalars(statement).one_or_none()

    def find_by_evaluation_result(
        self, evaluation_result_id: uuid.UUID
    ) -> QualityGateResult | None:
        statement = (
            select(QualityGateResult)
            .where(QualityGateResult.evaluation_result_id == evaluation_result_id)
            .execution_options(populate_existing=True)
        )
        return self._session.scalars(statement).one_or_none()
