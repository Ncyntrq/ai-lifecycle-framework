import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_lifecycle.evaluation.models import QualityGatePolicy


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
