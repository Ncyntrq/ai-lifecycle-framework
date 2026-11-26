"""Module-local persistence repositories for Human Review."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_lifecycle.human_review.contracts import ReviewTaskStatus
from ai_lifecycle.human_review.models import ReviewDecision, ReviewTask


class ReviewTaskRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, review_task: ReviewTask) -> None:
        self._session.add(review_task)

    def get(self, review_task_id: uuid.UUID, *, for_update: bool = False) -> ReviewTask | None:
        statement = (
            select(ReviewTask)
            .where(ReviewTask.id == review_task_id)
            .execution_options(populate_existing=True)
        )
        if for_update:
            statement = statement.with_for_update()
        return self._session.scalars(statement).one_or_none()

    def get_for_update(self, review_task_id: uuid.UUID) -> ReviewTask | None:
        return self.get(review_task_id, for_update=True)

    def find_by_quality_gate_result(
        self, quality_gate_result_id: uuid.UUID, *, for_update: bool = False
    ) -> ReviewTask | None:
        statement = (
            select(ReviewTask)
            .where(ReviewTask.quality_gate_result_id == quality_gate_result_id)
            .execution_options(populate_existing=True)
        )
        if for_update:
            statement = statement.with_for_update()
        return self._session.scalars(statement).one_or_none()

    def list_pending(self, *, limit: int | None = None) -> list[ReviewTask]:
        statement = (
            select(ReviewTask)
            .where(ReviewTask.status == ReviewTaskStatus.PENDING)
            .order_by(ReviewTask.created_at.asc(), ReviewTask.id.asc())
            .execution_options(populate_existing=True)
        )
        if limit is not None:
            statement = statement.limit(limit)
        return list(self._session.scalars(statement).all())

    def list_pending_evidence(
        self, *, limit: int | None = None
    ) -> list[tuple[ReviewTask, ReviewDecision | None]]:
        """Read PENDING ReviewTasks and optional ReviewDecisions in one MVCC statement."""
        statement = (
            select(ReviewTask, ReviewDecision)
            .outerjoin(ReviewDecision, ReviewDecision.review_task_id == ReviewTask.id)
            .where(ReviewTask.status == ReviewTaskStatus.PENDING)
            .order_by(ReviewTask.created_at.asc(), ReviewTask.id.asc())
            .execution_options(populate_existing=True)
        )
        if limit is not None:
            statement = statement.limit(limit)
        return [(row[0], row[1]) for row in self._session.execute(statement).all()]

    def get_review_evidence(
        self,
        *,
        review_task_id: uuid.UUID | None = None,
        quality_gate_result_id: uuid.UUID | None = None,
        review_decision_id: uuid.UUID | None = None,
    ) -> tuple[ReviewTask, ReviewDecision | None] | None:
        """Read ReviewTask and optional ReviewDecision in one statement to avoid split reads."""
        if (
            sum(
                value is not None
                for value in (review_task_id, quality_gate_result_id, review_decision_id)
            )
            != 1
        ):
            raise ValueError("Exactly one review evidence identity is required")
        statement = (
            select(ReviewTask, ReviewDecision)
            .outerjoin(ReviewDecision, ReviewDecision.review_task_id == ReviewTask.id)
            .execution_options(populate_existing=True)
        )
        if review_task_id is not None:
            statement = statement.where(ReviewTask.id == review_task_id)
        elif quality_gate_result_id is not None:
            statement = statement.where(ReviewTask.quality_gate_result_id == quality_gate_result_id)
        else:
            statement = statement.where(ReviewDecision.id == review_decision_id)
        row = self._session.execute(statement).one_or_none()
        return None if row is None else (row[0], row[1])


class ReviewDecisionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, review_decision: ReviewDecision) -> None:
        self._session.add(review_decision)

    def get(self, review_decision_id: uuid.UUID) -> ReviewDecision | None:
        statement = (
            select(ReviewDecision)
            .where(ReviewDecision.id == review_decision_id)
            .execution_options(populate_existing=True)
        )
        return self._session.scalars(statement).one_or_none()

    def find_by_task(self, review_task_id: uuid.UUID) -> ReviewDecision | None:
        statement = (
            select(ReviewDecision)
            .where(ReviewDecision.review_task_id == review_task_id)
            .execution_options(populate_existing=True)
        )
        return self._session.scalars(statement).one_or_none()
