"""Unit tests for Phase IX HumanReviewCoordinator and review workflow coordination."""

from __future__ import annotations

import copy
import uuid
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from typing import Any, cast

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.audit_provenance.schemas import AuditEventType
from ai_lifecycle.common.authorization import ActorContext, AuthorizationError, Role
from ai_lifecycle.domain_contract import ComparisonOperator
from ai_lifecycle.evaluation import (
    EvaluatedCondition,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    QualityGateDecision,
    QualityGateResultSnapshot,
)
from ai_lifecycle.human_review import (
    HumanReviewError,
    ReviewDecisionType,
    ReviewTaskFailureCode,
    ReviewTaskStatus,
)
from ai_lifecycle.human_review.models import ReviewDecision, ReviewTask
from ai_lifecycle.workflow.errors import (
    ReviewTaskAlreadyCreatedError,
    ReviewTaskCreationNotAllowedError,
    ReviewTaskWorkflowMismatchError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.models import Workflow
from ai_lifecycle.workflow.review import (
    HumanReviewCoordinator,
)
from ai_lifecycle.workflow.review_contracts import (
    SubmitWorkflowReviewCommand,
)
from ai_lifecycle.workflow.state import WorkflowState


def _clone_workflow(row: Workflow) -> Workflow:
    return Workflow(
        id=row.id,
        source_dataset_version_id=row.source_dataset_version_id,
        evaluation_dataset_version_id=row.evaluation_dataset_version_id,
        plugin_registration_id=row.plugin_registration_id,
        quality_gate_policy_id=row.quality_gate_policy_id,
        lifecycle_config=copy.deepcopy(row.lifecycle_config),
        initiated_by=row.initiated_by,
        state=row.state,
        created_at=row.created_at,
        started_at=row.started_at,
        completed_at=row.completed_at,
        failure_reason=copy.deepcopy(row.failure_reason),
        metadata_=copy.deepcopy(row.metadata_),
    )


def _clone_task(row: ReviewTask) -> ReviewTask:
    return ReviewTask(
        id=row.id,
        quality_gate_result_id=row.quality_gate_result_id,
        status=row.status,
        created_at=row.created_at,
        completed_at=row.completed_at,
        metadata_=copy.deepcopy(row.metadata_),
    )


def _clone_decision(row: ReviewDecision) -> ReviewDecision:
    return ReviewDecision(
        id=row.id,
        review_task_id=row.review_task_id,
        decision=row.decision,
        reviewer_id=row.reviewer_id,
        decided_at=row.decided_at,
        comment=row.comment,
        metadata_=copy.deepcopy(row.metadata_),
    )


def _clone_audit(row: AuditEvent) -> AuditEvent:
    return AuditEvent(
        id=row.id,
        event_type=row.event_type,
        actor_id=row.actor_id,
        occurred_at=row.occurred_at,
        target_type=row.target_type,
        target_id=row.target_id,
        details=copy.deepcopy(row.details),
        metadata_=copy.deepcopy(row.metadata_),
    )


class InMemoryReviewState:
    def __init__(self) -> None:
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.eval_runs: dict[uuid.UUID, EvaluationRunSnapshot] = {}
        self.eval_results: dict[uuid.UUID, EvaluationResultSnapshot] = {}
        self.gate_results: dict[uuid.UUID, QualityGateResultSnapshot] = {}
        self.tasks: dict[uuid.UUID, ReviewTask] = {}
        self.decisions: dict[uuid.UUID, ReviewDecision] = {}
        self.audit_events: list[AuditEvent] = []
        self.tx_count = 0
        self.lock_order: list[str] = []
        self.fail_get_for_update_once = False
        self.fail_prereq_query_once = False
        self.fail_task_creation = False
        self.fail_decision_submission = False


class FakeReviewSession:
    def __init__(self, state: InMemoryReviewState) -> None:
        self.state = state
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.tasks: dict[uuid.UUID, ReviewTask] = {}
        self.decisions: dict[uuid.UUID, ReviewDecision] = {}
        self.audit_events: list[AuditEvent] = []

    def __enter__(self) -> FakeReviewSession:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        return None

    @contextmanager
    def begin(self) -> Any:
        self.state.tx_count += 1
        self.workflows = {k: _clone_workflow(v) for k, v in self.state.workflows.items()}
        self.tasks = {k: _clone_task(v) for k, v in self.state.tasks.items()}
        self.decisions = {k: _clone_decision(v) for k, v in self.state.decisions.items()}
        self.audit_events = [_clone_audit(e) for e in self.state.audit_events]
        try:
            yield self
        except BaseException:
            # Rollback: state remains unchanged
            raise
        self.state.workflows = self.workflows
        self.state.tasks = self.tasks
        self.state.decisions = self.decisions
        self.state.audit_events = self.audit_events

    def flush(self) -> None:
        return None


class FakeWorkflowRepo:
    def __init__(self, session: FakeReviewSession) -> None:
        self._session = session

    def get_for_update(self, workflow_id: uuid.UUID) -> Workflow | None:
        self._session.state.lock_order.append(f"Workflow:{workflow_id}")
        if self._session.state.fail_get_for_update_once:
            self._session.state.fail_get_for_update_once = False
            raise SQLAlchemyError("Simulated transient lock error on get_for_update")
        return self._session.workflows.get(workflow_id)


class FakeEvalQuery:
    def __init__(self, session: FakeReviewSession) -> None:
        self._state = session.state

    def find_evaluation_run_by_workflow(
        self, workflow_id: uuid.UUID
    ) -> EvaluationRunSnapshot | None:
        if self._state.fail_prereq_query_once:
            self._state.fail_prereq_query_once = False
            raise SQLAlchemyError("Simulated transient DB error during prerequisite query")
        for run in self._state.eval_runs.values():
            if run.workflow_id == workflow_id:
                return run
        return None

    def find_evaluation_result_by_run(
        self, evaluation_run_id: uuid.UUID
    ) -> EvaluationResultSnapshot | None:
        for res in self._state.eval_results.values():
            if res.evaluation_run_id == evaluation_run_id:
                return res
        return None

    def find_quality_gate_result_by_evaluation_result(
        self, evaluation_result_id: uuid.UUID
    ) -> QualityGateResultSnapshot | None:
        for gate in self._state.gate_results.values():
            if gate.evaluation_result_id == evaluation_result_id:
                return gate
        return None

    def require_quality_gate_result(self, gate_id: uuid.UUID) -> QualityGateResultSnapshot:
        gate = self._state.gate_results.get(gate_id)
        assert gate is not None
        return gate


class FakeHRQuery:
    def __init__(self, session: FakeReviewSession) -> None:
        self._session = session

    def find_review_task_by_quality_gate_result(
        self, quality_gate_result_id: uuid.UUID
    ) -> ReviewTask | None:
        for task in self._session.tasks.values():
            if task.quality_gate_result_id == quality_gate_result_id:
                return task
        return None

    def get_review_task(self, review_task_id: uuid.UUID) -> ReviewTask | None:
        return self._session.tasks.get(review_task_id)


class FakeHRCommands:
    def __init__(self, session: FakeReviewSession) -> None:
        self._session = session

    def create_review_task(self, command: Any) -> Any:
        if self._session.state.fail_task_creation:
            raise HumanReviewError("Simulated task creation infrastructure failure")
        task = ReviewTask(
            id=uuid.uuid4(),
            quality_gate_result_id=command.quality_gate_result_id,
            status=ReviewTaskStatus.PENDING,
            created_at=datetime.now(UTC),
            completed_at=None,
            metadata_=dict(command.metadata),
        )
        self._session.tasks[task.id] = task
        from ai_lifecycle.human_review.service import to_review_task_snapshot

        return to_review_task_snapshot(task)

    def record_decision(self, command: Any, actor: ActorContext) -> Any:
        self._session.state.lock_order.append(f"ReviewTask:{command.review_task_id}")
        if self._session.state.fail_decision_submission:
            raise HumanReviewError("Simulated review decision persistence failure")
        task = self._session.tasks.get(command.review_task_id)
        assert task is not None
        now = datetime.now(UTC)
        task.status = ReviewTaskStatus.COMPLETED
        task.completed_at = now
        decision = ReviewDecision(
            id=uuid.uuid4(),
            review_task_id=task.id,
            decision=command.decision,
            reviewer_id=actor.actor_id,
            decided_at=now,
            comment=command.comment,
            metadata_=dict(command.metadata),
        )
        self._session.decisions[decision.id] = decision
        from ai_lifecycle.human_review.schemas import ReviewCompletion
        from ai_lifecycle.human_review.service import (
            to_review_decision_snapshot,
            to_review_task_snapshot,
        )

        return ReviewCompletion(
            review_task=to_review_task_snapshot(task),
            review_decision=to_review_decision_snapshot(decision),
        )


class FakeAuditCommands:
    def __init__(self, session: FakeReviewSession) -> None:
        self._session = session

    def record_event(self, command: Any) -> Any:
        event = AuditEvent(
            id=uuid.uuid4(),
            event_type=(
                command.event_type.value
                if hasattr(command.event_type, "value")
                else command.event_type
            ),
            actor_id=command.actor_id,
            occurred_at=datetime.now(UTC),
            target_type=command.target_type,
            target_id=command.target_id,
            details=dict(command.details),
            metadata_=dict(command.metadata),
        )
        self._session.audit_events.append(event)
        from ai_lifecycle.audit_provenance.service import _to_audit_event_snapshot

        return _to_audit_event_snapshot(event)


def _setup_test_state() -> tuple[InMemoryReviewState, dict[str, Any]]:
    state = InMemoryReviewState()
    now = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)
    workflow_id = uuid.uuid4()
    ml_engineer_id = uuid.uuid4()
    reviewer_id = uuid.uuid4()
    source_dv_id = uuid.uuid4()
    eval_dv_id = uuid.uuid4()
    plugin_reg_id = uuid.uuid4()
    policy_id = uuid.uuid4()
    eval_run_id = uuid.uuid4()
    eval_result_id = uuid.uuid4()
    gate_pass_id = uuid.uuid4()

    workflow = Workflow(
        id=workflow_id,
        source_dataset_version_id=source_dv_id,
        evaluation_dataset_version_id=eval_dv_id,
        plugin_registration_id=plugin_reg_id,
        quality_gate_policy_id=policy_id,
        lifecycle_config={
            "validation_config": {},
            "training_config": {},
            "evaluation_config": {},
        },
        initiated_by=ml_engineer_id,
        state=WorkflowState.IN_PROGRESS,
        created_at=now,
        started_at=now + timedelta(seconds=1),
        completed_at=None,
        failure_reason=None,
        metadata_={},
    )
    eval_run = EvaluationRunSnapshot(
        id=eval_run_id,
        workflow_id=workflow_id,
        model_version_id=uuid.uuid4(),
        evaluation_dataset_version_id=eval_dv_id,
        prepared_data_artifact_id=None,
        plugin_registration_id=plugin_reg_id,
        evaluation_config={},
        status=EvaluationRunStatus.SUCCEEDED,
        started_at=now + timedelta(seconds=10),
        completed_at=now + timedelta(seconds=20),
        error_info=None,
        metadata={},
    )
    eval_result = EvaluationResultSnapshot(
        id=eval_result_id,
        evaluation_run_id=eval_run_id,
        metrics={"sensitivity": 0.95},
        summary="Evaluation passed",
        artifact_refs=(),
        created_at=now + timedelta(seconds=20),
        metadata={},
    )
    gate_pass = QualityGateResultSnapshot(
        id=gate_pass_id,
        evaluation_result_id=eval_result_id,
        quality_gate_policy_id=policy_id,
        decision=QualityGateDecision.PASS,
        evaluated_conditions=(
            EvaluatedCondition(
                metric="sensitivity",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.90,
                observed_value=0.95,
                passed=True,
            ),
        ),
        created_at=now + timedelta(seconds=22),
        metadata={},
    )

    state.workflows[workflow_id] = workflow
    state.eval_runs[eval_run_id] = eval_run
    state.eval_results[eval_result_id] = eval_result
    state.gate_results[gate_pass_id] = gate_pass

    context = {
        "workflow_id": workflow_id,
        "ml_engineer_id": ml_engineer_id,
        "reviewer_id": reviewer_id,
        "eval_run_id": eval_run_id,
        "eval_result_id": eval_result_id,
        "gate_pass_id": gate_pass_id,
    }
    return state, context


@pytest.fixture
def review_setup(
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]]:
    from ai_lifecycle.workflow import review as review_module

    monkeypatch.setattr(review_module, "WorkflowRepository", FakeWorkflowRepo)
    monkeypatch.setattr(review_module, "EvaluationQueryService", FakeEvalQuery)
    monkeypatch.setattr(review_module, "HumanReviewQueryService", FakeHRQuery)
    monkeypatch.setattr(review_module, "HumanReviewCommandService", FakeHRCommands)
    monkeypatch.setattr(review_module, "AuditCommandService", FakeAuditCommands)

    state, context = _setup_test_state()

    def session_factory() -> Session:
        return cast(Session, FakeReviewSession(state))

    coordinator = HumanReviewCoordinator(session_factory)
    return coordinator, state, context


def test_create_review_task_requires_ml_engineer_role(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    for role in (Role.REVIEWER, Role.ADMIN):
        actor = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({role}))
        with pytest.raises(AuthorizationError):
            coordinator.create_review_task_after_pass(ctx["workflow_id"], actor)
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.IN_PROGRESS


def test_create_review_task_requires_initiating_owner_without_failing_workflow(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    other_ml_engineer = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    with pytest.raises(WorkflowOwnershipError):
        coordinator.create_review_task_after_pass(ctx["workflow_id"], other_ml_engineer)
    # Workflow remains untouched in IN_PROGRESS, NOT failed
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.IN_PROGRESS
    assert state.tasks == {}


def test_create_review_task_requires_in_progress_state(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    state.workflows[ctx["workflow_id"]].state = WorkflowState.CREATED
    actor = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))
    with pytest.raises(ReviewTaskCreationNotAllowedError):
        coordinator.create_review_task_after_pass(ctx["workflow_id"], actor)


def test_create_review_task_requires_pass_quality_gate(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    now = datetime.now(UTC)
    state.gate_results[ctx["gate_pass_id"]] = QualityGateResultSnapshot(
        id=ctx["gate_pass_id"],
        evaluation_result_id=ctx["eval_result_id"],
        quality_gate_policy_id=uuid.uuid4(),
        decision=QualityGateDecision.FAIL,
        evaluated_conditions=(
            EvaluatedCondition(
                metric="sensitivity",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.90,
                observed_value=0.85,
                passed=False,
            ),
        ),
        created_at=now,
        metadata={},
    )
    actor = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))
    with pytest.raises(ReviewTaskCreationNotAllowedError):
        coordinator.create_review_task_after_pass(ctx["workflow_id"], actor)
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.IN_PROGRESS


def test_create_review_task_happy_path_transitions_to_waiting_for_review(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    actor = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))

    outcome = coordinator.create_review_task_after_pass(ctx["workflow_id"], actor)

    assert outcome.workflow.state is WorkflowState.WAITING_FOR_REVIEW
    assert outcome.review_task is not None
    assert outcome.review_task.status is ReviewTaskStatus.PENDING
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.WAITING_FOR_REVIEW

    # Audit event verified
    assert len(state.audit_events) == 1
    audit = state.audit_events[0]
    assert audit.event_type == AuditEventType.REVIEW_TASK_CREATED.value
    assert audit.target_type == "review_task"
    assert audit.target_id == outcome.review_task.id

    # Repeated creation attempt on WAITING_FOR_REVIEW workflow rejected
    with pytest.raises(ReviewTaskCreationNotAllowedError):
        coordinator.create_review_task_after_pass(ctx["workflow_id"], actor)

    # In-progress workflow with existing review task rejects with ReviewTaskAlreadyCreatedError
    state.workflows[ctx["workflow_id"]].state = WorkflowState.IN_PROGRESS
    with pytest.raises(ReviewTaskAlreadyCreatedError):
        coordinator.create_review_task_after_pass(ctx["workflow_id"], actor)


def test_create_review_task_failure_recovery_commits_failed(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    state.fail_task_creation = True
    actor = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))

    outcome = coordinator.create_review_task_after_pass(ctx["workflow_id"], actor)

    # Tx1 rolled back (WAITING_FOR_REVIEW was never committed)
    # Recovery Tx2 committed Workflow -> FAILED
    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.review_task is None
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.stage == "REVIEW_TASK_CREATION"
    assert outcome.workflow.failure_reason.code == ReviewTaskFailureCode.CREATION_FAILED

    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.FAILED
    assert state.tasks == {}

    # Audit event verified
    assert len(state.audit_events) == 1
    audit = state.audit_events[0]
    assert audit.event_type == AuditEventType.REVIEW_TASK_CREATION_FAILED.value
    assert audit.target_type == "workflow"
    assert audit.target_id == ctx["workflow_id"]


def test_create_review_task_transient_lock_error_by_non_owner_does_not_fail_workflow(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    state.fail_get_for_update_once = True
    non_owner = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))

    with pytest.raises(SQLAlchemyError, match="Simulated transient lock error"):
        coordinator.create_review_task_after_pass(ctx["workflow_id"], non_owner)

    # Tx2 recovery was never entered; workflow stays IN_PROGRESS with zero audit events
    assert state.tx_count == 1
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.IN_PROGRESS
    assert state.workflows[ctx["workflow_id"]].failure_reason is None
    assert state.tasks == {}
    assert state.audit_events == []


def test_create_review_task_prereq_db_error_without_pass_gate_does_not_fail_workflow(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    state.gate_results.clear()
    state.fail_prereq_query_once = True
    owner = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))

    with pytest.raises(SQLAlchemyError, match="Simulated transient DB error"):
        coordinator.create_review_task_after_pass(ctx["workflow_id"], owner)

    # Tx2 recovery was never entered; workflow stays IN_PROGRESS with zero audit events
    assert state.tx_count == 1
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.IN_PROGRESS
    assert state.workflows[ctx["workflow_id"]].failure_reason is None
    assert state.tasks == {}
    assert state.audit_events == []

    # Subsequent call without transient DB error rejects missing PASS gate without failing workflow
    with pytest.raises(ReviewTaskCreationNotAllowedError):
        coordinator.create_review_task_after_pass(ctx["workflow_id"], owner)
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.IN_PROGRESS
    assert state.audit_events == []


def test_record_task_creation_failure_enforces_ownership_and_pass_gate_in_tx2(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    owner = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))
    non_owner = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))

    # 1. Non-owner rejected with WorkflowOwnershipError in Tx2
    with pytest.raises(WorkflowOwnershipError):
        coordinator._record_task_creation_failure(ctx["workflow_id"], non_owner)
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.IN_PROGRESS
    assert state.audit_events == []

    # 2. Workflow with existing ReviewTask rejected with ReviewTaskAlreadyCreatedError in Tx2
    existing_task = ReviewTask(
        id=uuid.uuid4(),
        quality_gate_result_id=ctx["gate_pass_id"],
        status=ReviewTaskStatus.PENDING,
        created_at=datetime.now(UTC),
        completed_at=None,
        metadata_={},
    )
    state.tasks[existing_task.id] = existing_task
    with pytest.raises(ReviewTaskAlreadyCreatedError):
        coordinator._record_task_creation_failure(ctx["workflow_id"], owner)
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.IN_PROGRESS
    assert state.audit_events == []
    state.tasks.clear()

    # 3. Workflow without PASS QualityGateResult rejected with ReviewTaskCreationNotAllowedError
    state.gate_results.clear()
    with pytest.raises(ReviewTaskCreationNotAllowedError):
        coordinator._record_task_creation_failure(ctx["workflow_id"], owner)
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.IN_PROGRESS
    assert state.audit_events == []


def test_submit_review_decision_requires_reviewer_role(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    actor_ml = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))
    coordinator.create_review_task_after_pass(ctx["workflow_id"], actor_ml)
    task_id = list(state.tasks.keys())[0]

    for unauthorized_role in (Role.ML_ENGINEER, Role.ADMIN):
        actor_bad = ActorContext(actor_id=ctx["reviewer_id"], roles=frozenset({unauthorized_role}))
        cmd = SubmitWorkflowReviewCommand(
            workflow_id=ctx["workflow_id"],
            review_task_id=task_id,
            decision=ReviewDecisionType.APPROVE,
        )
        with pytest.raises(AuthorizationError):
            coordinator.submit_review_decision(cmd, actor_bad)


def test_submit_review_decision_happy_path_approve(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    actor_ml = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))
    coordinator.create_review_task_after_pass(ctx["workflow_id"], actor_ml)
    task_id = list(state.tasks.keys())[0]

    state.lock_order.clear()
    actor_rev = ActorContext(actor_id=ctx["reviewer_id"], roles=frozenset({Role.REVIEWER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=ctx["workflow_id"],
        review_task_id=task_id,
        decision=ReviewDecisionType.APPROVE,
        comment="Approved by specialist",
        metadata={"study_id": "CT-101"},
    )
    outcome = coordinator.submit_review_decision(cmd, actor_rev)

    # Invariants
    assert outcome.workflow.state is WorkflowState.APPROVED
    assert outcome.review_task.status is ReviewTaskStatus.COMPLETED
    assert outcome.review_decision.decision is ReviewDecisionType.APPROVE
    assert outcome.workflow.completed_at == outcome.review_decision.decided_at

    # Lock order: Workflow FOR UPDATE before ReviewTask FOR UPDATE
    assert state.lock_order == [f"Workflow:{ctx['workflow_id']}", f"ReviewTask:{task_id}"]

    # Audit event recorded
    assert state.audit_events[-1].event_type == AuditEventType.REVIEW_DECISION_RECORDED.value
    assert state.audit_events[-1].target_type == "review_decision"
    assert state.audit_events[-1].target_id == outcome.review_decision.id


def test_submit_review_decision_happy_path_reject(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    actor_ml = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))
    coordinator.create_review_task_after_pass(ctx["workflow_id"], actor_ml)
    task_id = list(state.tasks.keys())[0]

    actor_rev = ActorContext(actor_id=ctx["reviewer_id"], roles=frozenset({Role.REVIEWER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=ctx["workflow_id"],
        review_task_id=task_id,
        decision=ReviewDecisionType.REJECT,
        comment="Insufficient specificity in edge cases",
    )
    outcome = coordinator.submit_review_decision(cmd, actor_rev)

    assert outcome.workflow.state is WorkflowState.REJECTED
    assert outcome.review_task.status is ReviewTaskStatus.COMPLETED
    assert outcome.review_decision.decision is ReviewDecisionType.REJECT
    assert outcome.workflow.completed_at == outcome.review_decision.decided_at


def test_submit_review_decision_mismatch_task_rejected(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    actor_ml = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))
    coordinator.create_review_task_after_pass(ctx["workflow_id"], actor_ml)

    # Foreign task created for different gate result
    foreign_task = ReviewTask(
        id=uuid.uuid4(),
        quality_gate_result_id=uuid.uuid4(),
        status=ReviewTaskStatus.PENDING,
        created_at=datetime.now(UTC),
        completed_at=None,
        metadata_={},
    )
    state.tasks[foreign_task.id] = foreign_task

    actor_rev = ActorContext(actor_id=ctx["reviewer_id"], roles=frozenset({Role.REVIEWER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=ctx["workflow_id"],
        review_task_id=foreign_task.id,
        decision=ReviewDecisionType.APPROVE,
    )
    with pytest.raises(ReviewTaskWorkflowMismatchError):
        coordinator.submit_review_decision(cmd, actor_rev)


def test_submit_review_decision_write_failure_preserves_waiting_and_pending_for_retry(
    review_setup: tuple[HumanReviewCoordinator, InMemoryReviewState, dict[str, Any]],
) -> None:
    coordinator, state, ctx = review_setup
    actor_ml = ActorContext(actor_id=ctx["ml_engineer_id"], roles=frozenset({Role.ML_ENGINEER}))
    coordinator.create_review_task_after_pass(ctx["workflow_id"], actor_ml)
    task_id = list(state.tasks.keys())[0]

    # Simulate write failure in Tx
    state.fail_decision_submission = True
    actor_rev = ActorContext(actor_id=ctx["reviewer_id"], roles=frozenset({Role.REVIEWER}))
    cmd = SubmitWorkflowReviewCommand(
        workflow_id=ctx["workflow_id"],
        review_task_id=task_id,
        decision=ReviewDecisionType.APPROVE,
    )

    with pytest.raises(HumanReviewError):
        coordinator.submit_review_decision(cmd, actor_rev)

    # CRITICAL INVARIANT: Entire transaction rolled back!
    # Zero ReviewDecision persisted
    assert state.decisions == {}
    # ReviewTask remains PENDING
    assert state.tasks[task_id].status is ReviewTaskStatus.PENDING
    assert state.tasks[task_id].completed_at is None
    # Workflow remains WAITING_FOR_REVIEW (NEVER FAILED)
    assert state.workflows[ctx["workflow_id"]].state is WorkflowState.WAITING_FOR_REVIEW

    # Reviewer retries after transient error cleared
    state.fail_decision_submission = False
    retry_outcome = coordinator.submit_review_decision(cmd, actor_rev)

    # Retry succeeds cleanly!
    assert retry_outcome.workflow.state is WorkflowState.APPROVED
    assert retry_outcome.review_task.status is ReviewTaskStatus.COMPLETED
    assert len(state.decisions) == 1
