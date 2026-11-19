"""Public command and query services for the Human Review module."""

import uuid
from copy import deepcopy
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.evaluation.contracts import QualityGateDecision
from ai_lifecycle.evaluation.service import EvaluationQueryService, QualityGatePolicyQueryService
from ai_lifecycle.human_review.contracts import ReviewTaskStatus
from ai_lifecycle.human_review.errors import (
    DuplicateReviewDecisionError,
    DuplicateReviewTaskError,
    ReviewDecisionNotFoundError,
    ReviewerMismatchError,
    ReviewTaskAlreadyCompletedError,
    ReviewTaskNotEligibleError,
    ReviewTaskNotFoundError,
)
from ai_lifecycle.human_review.models import ReviewDecision, ReviewTask
from ai_lifecycle.human_review.repository import ReviewDecisionRepository, ReviewTaskRepository
from ai_lifecycle.human_review.schemas import (
    CreateReviewTaskCommand,
    RecordReviewDecisionCommand,
    ReviewCompletion,
    ReviewDecisionSnapshot,
    ReviewTaskEvidenceView,
    ReviewTaskSnapshot,
)
from ai_lifecycle.model_lifecycle.service import ModelLifecycleQueryService
from ai_lifecycle.plugin_management.service import PluginRegistryQueryService


def to_review_task_snapshot(task: ReviewTask) -> ReviewTaskSnapshot:
    return ReviewTaskSnapshot(
        id=task.id,
        quality_gate_result_id=task.quality_gate_result_id,
        status=task.status,
        created_at=task.created_at,
        completed_at=task.completed_at,
        metadata=deepcopy(task.metadata_),
    )


def to_review_decision_snapshot(decision: ReviewDecision) -> ReviewDecisionSnapshot:
    return ReviewDecisionSnapshot(
        id=decision.id,
        review_task_id=decision.review_task_id,
        decision=decision.decision,
        reviewer_id=decision.reviewer_id,
        decided_at=decision.decided_at,
        comment=decision.comment,
        metadata=deepcopy(decision.metadata_),
    )


class HumanReviewCommandService:
    """Flush-only Human Review commands; callers own commit/rollback and Workflow state."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._task_repo = ReviewTaskRepository(session)
        self._decision_repo = ReviewDecisionRepository(session)
        self._eval_query = EvaluationQueryService(session)

    def create_review_task(self, command: CreateReviewTaskCommand) -> ReviewTaskSnapshot:
        checked = CreateReviewTaskCommand.model_validate(command)
        gate_result = self._eval_query.require_quality_gate_result(checked.quality_gate_result_id)
        if gate_result.decision is not QualityGateDecision.PASS:
            raise ReviewTaskNotEligibleError(checked.quality_gate_result_id)

        if self._task_repo.find_by_quality_gate_result(checked.quality_gate_result_id) is not None:
            raise DuplicateReviewTaskError(checked.quality_gate_result_id)

        task = ReviewTask(
            id=uuid.uuid4(),
            quality_gate_result_id=gate_result.id,
            status=ReviewTaskStatus.PENDING,
            created_at=datetime.now(UTC),
            completed_at=None,
            metadata_=json_object_value(checked.metadata),
        )
        snapshot = to_review_task_snapshot(task)
        self._task_repo.add(task)
        self._session.flush()
        return snapshot

    def record_decision(
        self, command: RecordReviewDecisionCommand, actor: ActorContext
    ) -> ReviewCompletion:
        require_role(actor, Role.REVIEWER)
        checked = RecordReviewDecisionCommand.model_validate(command)
        if checked.reviewer_id != actor.actor_id:
            raise ReviewerMismatchError(
                "RecordReviewDecisionCommand.reviewer_id must match authenticated actor_id"
            )

        task = self._task_repo.get_for_update(checked.review_task_id)
        if task is None:
            raise ReviewTaskNotFoundError(checked.review_task_id)

        if self._decision_repo.find_by_task(task.id) is not None:
            raise DuplicateReviewDecisionError(task.id)
        if task.status is not ReviewTaskStatus.PENDING:
            raise ReviewTaskAlreadyCompletedError(task.id)

        to_review_task_snapshot(task)
        gate_result = self._eval_query.require_quality_gate_result(task.quality_gate_result_id)
        if gate_result.decision is not QualityGateDecision.PASS:
            raise ReviewTaskNotEligibleError(task.quality_gate_result_id)

        now = datetime.now(UTC)
        decided_at = max(now, task.created_at) if task.created_at.tzinfo is not None else now
        candidate_task = ReviewTaskSnapshot.model_validate(
            to_review_task_snapshot(task).model_copy(
                update={
                    "status": ReviewTaskStatus.COMPLETED,
                    "completed_at": decided_at,
                }
            )
        )
        decision_row = ReviewDecision(
            id=uuid.uuid4(),
            review_task_id=task.id,
            decision=checked.decision,
            reviewer_id=actor.actor_id,
            decided_at=decided_at,
            comment=checked.comment,
            metadata_=json_object_value(checked.metadata),
        )
        ReviewCompletion(
            review_task=candidate_task,
            review_decision=to_review_decision_snapshot(decision_row),
        )

        task.status = ReviewTaskStatus.COMPLETED
        task.completed_at = decided_at
        self._decision_repo.add(decision_row)
        self._session.flush()
        return ReviewCompletion(
            review_task=to_review_task_snapshot(task),
            review_decision=to_review_decision_snapshot(decision_row),
        )


class HumanReviewQueryService:
    """Read-only queries for ReviewTask, ReviewDecision, and assembled review evidence."""

    def __init__(self, session: Session) -> None:
        self._task_repo = ReviewTaskRepository(session)
        self._decision_repo = ReviewDecisionRepository(session)
        self._eval_query = EvaluationQueryService(session)
        self._policy_query = QualityGatePolicyQueryService(session)
        self._model_query = ModelLifecycleQueryService(session)
        self._dataset_query = DatasetQueryService(session)
        self._plugin_query = PluginRegistryQueryService(session)

    @staticmethod
    def _validated_pair(
        task_row: ReviewTask, decision_row: ReviewDecision | None
    ) -> tuple[ReviewTaskSnapshot, ReviewDecisionSnapshot | None]:
        task_snapshot = to_review_task_snapshot(task_row)
        if decision_row is None:
            if task_snapshot.status is ReviewTaskStatus.COMPLETED:
                raise ValueError("COMPLETED ReviewTask is missing its ReviewDecision")
            return task_snapshot, None
        if task_snapshot.status is ReviewTaskStatus.PENDING:
            raise ValueError("PENDING ReviewTask must not have a ReviewDecision")
        decision_snapshot = to_review_decision_snapshot(decision_row)
        ReviewCompletion(review_task=task_snapshot, review_decision=decision_snapshot)
        return task_snapshot, decision_snapshot

    def get_review_task(self, review_task_id: uuid.UUID) -> ReviewTaskSnapshot | None:
        pair = self._task_repo.get_review_evidence(review_task_id=review_task_id)
        return None if pair is None else self._validated_pair(*pair)[0]

    def require_review_task(self, review_task_id: uuid.UUID) -> ReviewTaskSnapshot:
        snapshot = self.get_review_task(review_task_id)
        if snapshot is None:
            raise ReviewTaskNotFoundError(review_task_id)
        return snapshot

    def find_review_task_by_quality_gate_result(
        self, quality_gate_result_id: uuid.UUID
    ) -> ReviewTaskSnapshot | None:
        pair = self._task_repo.get_review_evidence(quality_gate_result_id=quality_gate_result_id)
        return None if pair is None else self._validated_pair(*pair)[0]

    def list_pending_review_tasks(self, limit: int | None = None) -> tuple[ReviewTaskSnapshot, ...]:
        if limit is not None and (type(limit) is not int or limit < 1):
            raise ValueError("limit must be a positive integer when provided")
        rows = self._task_repo.list_pending(limit=limit)
        snapshots: list[ReviewTaskSnapshot] = []
        for row in rows:
            if self._decision_repo.find_by_task(row.id) is not None:
                raise ValueError("PENDING ReviewTask must not have a ReviewDecision")
            snapshots.append(to_review_task_snapshot(row))
        return tuple(snapshots)

    def get_review_decision(self, review_decision_id: uuid.UUID) -> ReviewDecisionSnapshot | None:
        pair = self._task_repo.get_review_evidence(review_decision_id=review_decision_id)
        return None if pair is None else self._validated_pair(*pair)[1]

    def require_review_decision(self, review_decision_id: uuid.UUID) -> ReviewDecisionSnapshot:
        snapshot = self.get_review_decision(review_decision_id)
        if snapshot is None:
            raise ReviewDecisionNotFoundError(review_decision_id)
        return snapshot

    def find_review_decision_by_task(
        self, review_task_id: uuid.UUID
    ) -> ReviewDecisionSnapshot | None:
        pair = self._task_repo.get_review_evidence(review_task_id=review_task_id)
        return None if pair is None else self._validated_pair(*pair)[1]

    def get_review_task_detail(self, review_task_id: uuid.UUID) -> ReviewTaskEvidenceView:
        pair = self._task_repo.get_review_evidence(review_task_id=review_task_id)
        if pair is None:
            raise ReviewTaskNotFoundError(review_task_id)
        review_task, review_decision = self._validated_pair(*pair)

        quality_gate_result = self._eval_query.require_quality_gate_result(
            review_task.quality_gate_result_id
        )
        quality_gate_policy = self._policy_query.require_policy(
            quality_gate_result.quality_gate_policy_id
        )
        evaluation_result = self._eval_query.require_evaluation_result(
            quality_gate_result.evaluation_result_id
        )
        evaluation_run = self._eval_query.require_evaluation_run(
            evaluation_result.evaluation_run_id
        )
        model_version = self._model_query.require_model_version(evaluation_run.model_version_id)
        training_run = self._model_query.require_training_run(model_version.training_run_id)
        source_dataset_version = self._dataset_query.require_dataset_version(
            training_run.source_dataset_version_id
        )
        evaluation_dataset_version = self._dataset_query.require_dataset_version(
            evaluation_run.evaluation_dataset_version_id
        )
        plugin_registration = self._plugin_query.require_registration(
            evaluation_run.plugin_registration_id
        )

        return ReviewTaskEvidenceView(
            review_task=review_task,
            review_decision=review_decision,
            workflow_id=evaluation_run.workflow_id,
            quality_gate_result=quality_gate_result,
            quality_gate_policy=quality_gate_policy,
            evaluation_result=evaluation_result,
            evaluation_run=evaluation_run,
            model_version=model_version,
            training_run=training_run,
            source_dataset_version=source_dataset_version,
            evaluation_dataset_version=evaluation_dataset_version,
            plugin_registration=plugin_registration,
        )
