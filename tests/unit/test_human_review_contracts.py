"""Unit tests for Phase IX Human Review contracts, ORM schema metadata, and services."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, cast

import pytest
from pydantic import ValidationError
from sqlalchemy import Table
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, AuthorizationError, Role
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    CombinationRule,
    ComparisonOperator,
    PluginCapability,
    QualityGateCondition,
)
from ai_lifecycle.evaluation import (
    EvaluatedCondition,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    QualityGateDecision,
    QualityGatePolicySnapshot,
    QualityGatePolicyStatus,
    QualityGateResultNotFoundError,
    QualityGateResultSnapshot,
)
from ai_lifecycle.human_review import (
    CreateReviewTaskCommand,
    DuplicateReviewDecisionError,
    DuplicateReviewTaskError,
    HumanReviewCommandService,
    HumanReviewQueryService,
    RecordReviewDecisionCommand,
    ReviewCompletion,
    ReviewDecisionNotFoundError,
    ReviewDecisionSnapshot,
    ReviewDecisionType,
    ReviewerMismatchError,
    ReviewTaskAlreadyCompletedError,
    ReviewTaskErrorInfo,
    ReviewTaskEvidenceView,
    ReviewTaskFailureCode,
    ReviewTaskNotEligibleError,
    ReviewTaskNotFoundError,
    ReviewTaskSnapshot,
    ReviewTaskStatus,
)
from ai_lifecycle.human_review import service as hr_service_module
from ai_lifecycle.human_review.models import ReviewDecision, ReviewTask
from ai_lifecycle.model_lifecycle import (
    ModelVersionSnapshot,
    ProducedModelArtifactEvidence,
    TrainingCompletionEnvelope,
    TrainingRunSnapshot,
    TrainingRunStatus,
)
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot

_HASH_A = "sha256:" + "a" * 64
_HASH_B = "sha256:" + "b" * 64


def _make_upstream_fixtures() -> dict[str, Any]:
    now = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)
    workflow_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    dataset_id = uuid.uuid4()
    source_dv_id = uuid.uuid4()
    eval_dv_id = uuid.uuid4()
    plugin_reg_id = uuid.uuid4()
    policy_id = uuid.uuid4()
    training_run_id = uuid.uuid4()
    model_version_id = uuid.uuid4()
    eval_run_id = uuid.uuid4()
    eval_result_id = uuid.uuid4()
    gate_result_id = uuid.uuid4()

    source_dv = DatasetVersionSnapshot(
        id=source_dv_id,
        dataset_id=dataset_id,
        version=1,
        manifest_ref="local://datasets/train/v1/manifest.json",
        content_identity=_HASH_A,
        created_at=now,
        created_by=actor_id,
        metadata={"split": "train"},
    )
    eval_dv = DatasetVersionSnapshot(
        id=eval_dv_id,
        dataset_id=dataset_id,
        version=2,
        manifest_ref="local://datasets/eval/v2/manifest.json",
        content_identity=_HASH_B,
        created_at=now,
        created_by=actor_id,
        metadata={"split": "eval"},
    )
    plugin_reg = PluginRegistrationSnapshot(
        id=plugin_reg_id,
        plugin_id="medical-xray",
        version="1.0.0",
        name="Medical XRay Plugin",
        domain_type="medical_imaging",
        capabilities=frozenset(
            {
                PluginCapability.VALIDATION,
                PluginCapability.TRAINING,
                PluginCapability.EVALUATION,
            }
        ),
        artifact_ref="ai_lifecycle_plugins.preprocessing_demo:LocalPreprocessingDemoPlugin",
        artifact_hash=_HASH_A,
        registration_metadata={},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=now,
        registered_by=actor_id,
    )
    policy = QualityGatePolicySnapshot(
        id=policy_id,
        policy_key="medical-default",
        version="1.0.0",
        source_plugin_registration_id=plugin_reg_id,
        conditions=(
            QualityGateCondition(
                metric="sensitivity",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.85,
            ),
        ),
        combination_rule=CombinationRule.ALL,
        status=QualityGatePolicyStatus.ACTIVE,
        created_at=now,
        created_by=actor_id,
        metadata={},
    )
    model_ref = f"local://models/{workflow_id}/{training_run_id}/{uuid.uuid4()}/model.bin"
    produced_artifact = ProducedModelArtifactEvidence(
        artifact_ref=model_ref,
        artifact_hash=_HASH_A,
        metadata={},
    )
    completion_envelope = TrainingCompletionEnvelope(
        produced_model_artifact=produced_artifact,
        training_summary="Training completed",
        training_metrics={"loss": 0.12},
        output_metadata={},
    )
    training_run = TrainingRunSnapshot(
        id=training_run_id,
        workflow_id=workflow_id,
        source_dataset_version_id=source_dv_id,
        prepared_data_artifact_id=None,
        plugin_registration_id=plugin_reg_id,
        training_config={"epochs": 5},
        status=TrainingRunStatus.SUCCEEDED,
        started_at=now,
        completed_at=now + timedelta(seconds=10),
        error_info=None,
        metadata={"completion": completion_envelope.model_dump(mode="json")},
        training_summary="Training completed",
        training_metrics={"loss": 0.12},
        output_metadata={},
        produced_model_artifact=produced_artifact,
    )
    model_version = ModelVersionSnapshot(
        id=model_version_id,
        training_run_id=training_run_id,
        model_artifact_ref=model_ref,
        model_artifact_hash=_HASH_A,
        created_at=now + timedelta(seconds=12),
        metadata={},
    )
    eval_run = EvaluationRunSnapshot(
        id=eval_run_id,
        workflow_id=workflow_id,
        model_version_id=model_version_id,
        evaluation_dataset_version_id=eval_dv_id,
        prepared_data_artifact_id=None,
        plugin_registration_id=plugin_reg_id,
        evaluation_config={"batch_size": 8},
        status=EvaluationRunStatus.SUCCEEDED,
        started_at=now + timedelta(seconds=15),
        completed_at=now + timedelta(seconds=20),
        error_info=None,
        metadata={},
    )
    eval_result = EvaluationResultSnapshot(
        id=eval_result_id,
        evaluation_run_id=eval_run_id,
        metrics={"sensitivity": 0.92},
        summary="Evaluation succeeded",
        artifact_refs=(
            ArtifactDescriptor(
                artifact_ref=f"local://evaluations/{workflow_id}/{eval_run_id}/report.json",
                artifact_hash=_HASH_B,
                metadata={},
            ),
        ),
        created_at=now + timedelta(seconds=20),
        metadata={},
    )
    gate_pass = QualityGateResultSnapshot(
        id=gate_result_id,
        evaluation_result_id=eval_result_id,
        quality_gate_policy_id=policy_id,
        decision=QualityGateDecision.PASS,
        evaluated_conditions=(
            EvaluatedCondition(
                metric="sensitivity",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.85,
                observed_value=0.92,
                passed=True,
            ),
        ),
        created_at=now + timedelta(seconds=22),
        metadata={},
    )
    gate_fail = QualityGateResultSnapshot(
        id=uuid.uuid4(),
        evaluation_result_id=eval_result_id,
        quality_gate_policy_id=policy_id,
        decision=QualityGateDecision.FAIL,
        evaluated_conditions=(
            EvaluatedCondition(
                metric="sensitivity",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.95,
                observed_value=0.92,
                passed=False,
            ),
        ),
        created_at=now + timedelta(seconds=22),
        metadata={},
    )
    return {
        "now": now,
        "workflow_id": workflow_id,
        "source_dv": source_dv,
        "eval_dv": eval_dv,
        "plugin_reg": plugin_reg,
        "policy": policy,
        "training_run": training_run,
        "model_version": model_version,
        "eval_run": eval_run,
        "eval_result": eval_result,
        "gate_pass": gate_pass,
        "gate_fail": gate_fail,
    }


def test_review_task_error_info_enforces_fixed_safe_messages() -> None:
    for code in ReviewTaskFailureCode:
        info = ReviewTaskErrorInfo.for_code(code)
        assert info.code is code
        assert info.message

    with pytest.raises(ValidationError):
        ReviewTaskErrorInfo(
            code=ReviewTaskFailureCode.CREATION_FAILED,
            message="unsanitized database exception detail",
        )


def test_human_review_orm_tables_enforce_schema_and_non_duplication() -> None:
    task_table = cast(Table, ReviewTask.__table__)
    assert task_table.name == "review_tasks"
    assert set(task_table.columns.keys()) == {
        "id",
        "quality_gate_result_id",
        "status",
        "created_at",
        "completed_at",
        "metadata",
    }
    assert "workflow_id" not in task_table.columns
    assert "model_version_id" not in task_table.columns

    task_fks = list(task_table.foreign_keys)
    assert len(task_fks) == 1
    assert task_fks[0].target_fullname == "quality_gate_results.id"
    assert task_fks[0].ondelete == "RESTRICT"
    task_uqs = {c.name for c in task_table.constraints if c.name}
    assert "uq_review_tasks_quality_gate_result_id" in task_uqs

    decision_table = cast(Table, ReviewDecision.__table__)
    assert decision_table.name == "review_decisions"
    assert set(decision_table.columns.keys()) == {
        "id",
        "review_task_id",
        "decision",
        "reviewer_id",
        "decided_at",
        "comment",
        "metadata",
    }
    assert "workflow_id" not in decision_table.columns
    assert "model_version_id" not in decision_table.columns
    assert "quality_gate_result_id" not in decision_table.columns

    decision_fks = list(decision_table.foreign_keys)
    assert len(decision_fks) == 1
    assert decision_fks[0].target_fullname == "review_tasks.id"
    assert decision_fks[0].ondelete == "RESTRICT"
    decision_uqs = {c.name for c in decision_table.constraints if c.name}
    assert "uq_review_decisions_review_task_id" in decision_uqs


def test_review_task_snapshot_and_completion_invariants() -> None:
    now = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)
    task_id = uuid.uuid4()
    gate_id = uuid.uuid4()

    pending = ReviewTaskSnapshot(
        id=task_id,
        quality_gate_result_id=gate_id,
        status=ReviewTaskStatus.PENDING,
        created_at=now,
        completed_at=None,
        metadata={"priority": "high"},
    )
    assert pending.status is ReviewTaskStatus.PENDING
    with pytest.raises(TypeError):
        pending.metadata["priority"] = "mutated"  # type: ignore[index]

    with pytest.raises(ValidationError):
        ReviewTaskSnapshot(
            id=task_id,
            quality_gate_result_id=gate_id,
            status=ReviewTaskStatus.PENDING,
            created_at=now,
            completed_at=now,
        )

    with pytest.raises(ValidationError):
        ReviewTaskSnapshot(
            id=task_id,
            quality_gate_result_id=gate_id,
            status=ReviewTaskStatus.COMPLETED,
            created_at=now,
            completed_at=None,
        )

    with pytest.raises(ValidationError):
        ReviewTaskSnapshot(
            id=task_id,
            quality_gate_result_id=gate_id,
            status=ReviewTaskStatus.COMPLETED,
            created_at=now,
            completed_at=now - timedelta(seconds=1),
        )

    completed = ReviewTaskSnapshot(
        id=task_id,
        quality_gate_result_id=gate_id,
        status=ReviewTaskStatus.COMPLETED,
        created_at=now,
        completed_at=now + timedelta(seconds=5),
    )
    decision = ReviewDecisionSnapshot(
        id=uuid.uuid4(),
        review_task_id=task_id,
        decision=ReviewDecisionType.APPROVE,
        reviewer_id=uuid.uuid4(),
        decided_at=now + timedelta(seconds=5),
        comment="Clinically acceptable sensitivity",
    )
    completion = ReviewCompletion(review_task=completed, review_decision=decision)
    assert completion.review_decision.decision is ReviewDecisionType.APPROVE

    with pytest.raises(ValidationError):
        ReviewCompletion(review_task=pending, review_decision=decision)

    mismatched_decision = decision.model_copy(update={"review_task_id": uuid.uuid4()})
    with pytest.raises(ValidationError):
        ReviewCompletion(review_task=completed, review_decision=mismatched_decision)


def test_review_task_evidence_view_validates_full_provenance_chain() -> None:
    fx = _make_upstream_fixtures()
    now = fx["now"]
    task = ReviewTaskSnapshot(
        id=uuid.uuid4(),
        quality_gate_result_id=fx["gate_pass"].id,
        status=ReviewTaskStatus.PENDING,
        created_at=now + timedelta(seconds=25),
        completed_at=None,
    )

    view = ReviewTaskEvidenceView(
        review_task=task,
        review_decision=None,
        workflow_id=fx["workflow_id"],
        quality_gate_result=fx["gate_pass"],
        quality_gate_policy=fx["policy"],
        evaluation_result=fx["eval_result"],
        evaluation_run=fx["eval_run"],
        model_version=fx["model_version"],
        training_run=fx["training_run"],
        source_dataset_version=fx["source_dv"],
        evaluation_dataset_version=fx["eval_dv"],
        plugin_registration=fx["plugin_reg"],
    )
    assert view.workflow_id == fx["workflow_id"]
    assert view.review_decision is None

    # PENDING task cannot carry a ReviewDecision
    spurious_decision = ReviewDecisionSnapshot(
        id=uuid.uuid4(),
        review_task_id=task.id,
        decision=ReviewDecisionType.REJECT,
        reviewer_id=uuid.uuid4(),
        decided_at=now + timedelta(seconds=30),
    )
    with pytest.raises(ValidationError):
        ReviewTaskEvidenceView(
            review_task=task,
            review_decision=spurious_decision,
            workflow_id=fx["workflow_id"],
            quality_gate_result=fx["gate_pass"],
            quality_gate_policy=fx["policy"],
            evaluation_result=fx["eval_result"],
            evaluation_run=fx["eval_run"],
            model_version=fx["model_version"],
            training_run=fx["training_run"],
            source_dataset_version=fx["source_dv"],
            evaluation_dataset_version=fx["eval_dv"],
            plugin_registration=fx["plugin_reg"],
        )

    # Mismatched workflow_id is rejected
    with pytest.raises(ValidationError):
        ReviewTaskEvidenceView(
            review_task=task,
            review_decision=None,
            workflow_id=uuid.uuid4(),
            quality_gate_result=fx["gate_pass"],
            quality_gate_policy=fx["policy"],
            evaluation_result=fx["eval_result"],
            evaluation_run=fx["eval_run"],
            model_version=fx["model_version"],
            training_run=fx["training_run"],
            source_dataset_version=fx["source_dv"],
            evaluation_dataset_version=fx["eval_dv"],
            plugin_registration=fx["plugin_reg"],
        )


class _InMemoryHumanReviewStore:
    def __init__(self, fixtures: dict[str, Any]) -> None:
        self.fx = fixtures
        self.tasks: dict[uuid.UUID, ReviewTask] = {}
        self.decisions: dict[uuid.UUID, ReviewDecision] = {}
        self.flushes = 0
        self.list_pending_evidence_calls = 0
        self.find_by_task_calls = 0


class _FakeSession:
    def __init__(self, store: _InMemoryHumanReviewStore) -> None:
        self.store = store

    def flush(self) -> None:
        self.store.flushes += 1


class _FakeTaskRepo:
    def __init__(self, session: _FakeSession) -> None:
        self._store = session.store

    def add(self, review_task: ReviewTask) -> None:
        self._store.tasks[review_task.id] = review_task

    def get_for_update(self, review_task_id: uuid.UUID) -> ReviewTask | None:
        return self._store.tasks.get(review_task_id)

    def find_by_quality_gate_result(self, quality_gate_result_id: uuid.UUID) -> ReviewTask | None:
        for row in self._store.tasks.values():
            if row.quality_gate_result_id == quality_gate_result_id:
                return row
        return None

    def list_pending(self, *, limit: int | None = None) -> list[ReviewTask]:
        pending = sorted(
            (r for r in self._store.tasks.values() if r.status is ReviewTaskStatus.PENDING),
            key=lambda item: (item.created_at, item.id),
        )
        return pending[:limit] if limit is not None else pending

    def list_pending_evidence(
        self, *, limit: int | None = None
    ) -> list[tuple[ReviewTask, ReviewDecision | None]]:
        self._store.list_pending_evidence_calls = (
            getattr(self._store, "list_pending_evidence_calls", 0) + 1
        )
        pending = self.list_pending(limit=limit)
        return [
            (
                task,
                next(
                    (d for d in self._store.decisions.values() if d.review_task_id == task.id),
                    None,
                ),
            )
            for task in pending
        ]

    def get_review_evidence(
        self,
        *,
        review_task_id: uuid.UUID | None = None,
        quality_gate_result_id: uuid.UUID | None = None,
        review_decision_id: uuid.UUID | None = None,
    ) -> tuple[ReviewTask, ReviewDecision | None] | None:
        if review_task_id is not None:
            task = self._store.tasks.get(review_task_id)
            if task is None:
                return None
            dec = next(
                (d for d in self._store.decisions.values() if d.review_task_id == task.id),
                None,
            )
            return task, dec
        if quality_gate_result_id is not None:
            task = self.find_by_quality_gate_result(quality_gate_result_id)
            if task is None:
                return None
            dec = next(
                (d for d in self._store.decisions.values() if d.review_task_id == task.id),
                None,
            )
            return task, dec
        assert review_decision_id is not None
        dec = self._store.decisions.get(review_decision_id)
        if dec is None:
            return None
        task = self._store.tasks.get(dec.review_task_id)
        return None if task is None else (task, dec)


class _FakeDecisionRepo:
    def __init__(self, session: _FakeSession) -> None:
        self._store = session.store

    def add(self, review_decision: ReviewDecision) -> None:
        self._store.decisions[review_decision.id] = review_decision

    def get(self, review_decision_id: uuid.UUID) -> ReviewDecision | None:
        return self._store.decisions.get(review_decision_id)

    def find_by_task(self, review_task_id: uuid.UUID) -> ReviewDecision | None:
        self._store.find_by_task_calls = getattr(self._store, "find_by_task_calls", 0) + 1
        return next(
            (d for d in self._store.decisions.values() if d.review_task_id == review_task_id),
            None,
        )


class _FakeEvalQuery:
    def __init__(self, session: _FakeSession) -> None:
        self._fx = session.store.fx

    def require_quality_gate_result(self, gate_id: uuid.UUID) -> QualityGateResultSnapshot:
        if gate_id == self._fx["gate_pass"].id:
            return cast(QualityGateResultSnapshot, self._fx["gate_pass"])
        if gate_id == self._fx["gate_fail"].id:
            return cast(QualityGateResultSnapshot, self._fx["gate_fail"])
        raise QualityGateResultNotFoundError(gate_id)

    def require_evaluation_result(self, result_id: uuid.UUID) -> EvaluationResultSnapshot:
        assert result_id == self._fx["eval_result"].id
        return cast(EvaluationResultSnapshot, self._fx["eval_result"])

    def require_evaluation_run(self, run_id: uuid.UUID) -> EvaluationRunSnapshot:
        assert run_id == self._fx["eval_run"].id
        return cast(EvaluationRunSnapshot, self._fx["eval_run"])


class _FakePolicyQuery:
    def __init__(self, session: _FakeSession) -> None:
        self._fx = session.store.fx

    def require_policy(self, policy_id: uuid.UUID) -> QualityGatePolicySnapshot:
        assert policy_id == self._fx["policy"].id
        return cast(QualityGatePolicySnapshot, self._fx["policy"])


class _FakeModelQuery:
    def __init__(self, session: _FakeSession) -> None:
        self._fx = session.store.fx

    def require_model_version(self, mv_id: uuid.UUID) -> ModelVersionSnapshot:
        assert mv_id == self._fx["model_version"].id
        return cast(ModelVersionSnapshot, self._fx["model_version"])

    def require_training_run(self, tr_id: uuid.UUID) -> TrainingRunSnapshot:
        assert tr_id == self._fx["training_run"].id
        return cast(TrainingRunSnapshot, self._fx["training_run"])


class _FakeDatasetQuery:
    def __init__(self, session: _FakeSession) -> None:
        self._fx = session.store.fx

    def require_dataset_version(self, dv_id: uuid.UUID) -> DatasetVersionSnapshot:
        if dv_id == self._fx["source_dv"].id:
            return cast(DatasetVersionSnapshot, self._fx["source_dv"])
        assert dv_id == self._fx["eval_dv"].id
        return cast(DatasetVersionSnapshot, self._fx["eval_dv"])


class _FakePluginQuery:
    def __init__(self, session: _FakeSession) -> None:
        self._fx = session.store.fx

    def require_registration(self, reg_id: uuid.UUID) -> PluginRegistrationSnapshot:
        assert reg_id == self._fx["plugin_reg"].id
        return cast(PluginRegistrationSnapshot, self._fx["plugin_reg"])


def _patch_hr_services(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(hr_service_module, "ReviewTaskRepository", _FakeTaskRepo)
    monkeypatch.setattr(hr_service_module, "ReviewDecisionRepository", _FakeDecisionRepo)
    monkeypatch.setattr(hr_service_module, "EvaluationQueryService", _FakeEvalQuery)
    monkeypatch.setattr(hr_service_module, "QualityGatePolicyQueryService", _FakePolicyQuery)
    monkeypatch.setattr(hr_service_module, "ModelLifecycleQueryService", _FakeModelQuery)
    monkeypatch.setattr(hr_service_module, "DatasetQueryService", _FakeDatasetQuery)
    monkeypatch.setattr(hr_service_module, "PluginRegistryQueryService", _FakePluginQuery)


def test_human_review_command_and_query_services_enforce_invariants(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_hr_services(monkeypatch)
    fx = _make_upstream_fixtures()
    store = _InMemoryHumanReviewStore(fx)
    session = cast(Session, _FakeSession(store))

    commands = HumanReviewCommandService(session)
    queries = HumanReviewQueryService(session)

    # Missing QualityGateResult rejected
    with pytest.raises(QualityGateResultNotFoundError):
        commands.create_review_task(CreateReviewTaskCommand(quality_gate_result_id=uuid.uuid4()))

    # FAIL QualityGateResult rejected (LDM-29 / LDM-30)
    with pytest.raises(ReviewTaskNotEligibleError):
        commands.create_review_task(
            CreateReviewTaskCommand(quality_gate_result_id=fx["gate_fail"].id)
        )
    assert store.tasks == {}

    # PASS QualityGateResult creates PENDING ReviewTask
    created = commands.create_review_task(
        CreateReviewTaskCommand(
            quality_gate_result_id=fx["gate_pass"].id,
            metadata={"queue": "radiology"},
        )
    )
    assert created.status is ReviewTaskStatus.PENDING
    assert created.completed_at is None
    assert created.metadata["queue"] == "radiology"

    # Duplicate ReviewTask rejected (LDM-31)
    with pytest.raises(DuplicateReviewTaskError):
        commands.create_review_task(
            CreateReviewTaskCommand(quality_gate_result_id=fx["gate_pass"].id)
        )

    assert queries.require_review_task(created.id) == created
    assert queries.find_review_task_by_quality_gate_result(fx["gate_pass"].id) == created
    assert queries.list_pending_review_tasks() == (created,)
    assert queries.find_review_decision_by_task(created.id) is None

    pending_detail = queries.get_review_task_detail(created.id)
    assert pending_detail.review_task == created
    assert pending_detail.review_decision is None
    assert pending_detail.workflow_id == fx["workflow_id"]
    assert pending_detail.model_version.id == fx["model_version"].id

    # Role.ML_ENGINEER and Role.ADMIN cannot record a review decision
    reviewer_id = uuid.uuid4()
    for unauthorized_role in (Role.ML_ENGINEER, Role.ADMIN):
        with pytest.raises(AuthorizationError):
            commands.record_decision(
                RecordReviewDecisionCommand(
                    review_task_id=created.id,
                    decision=ReviewDecisionType.APPROVE,
                    reviewer_id=reviewer_id,
                ),
                ActorContext(actor_id=reviewer_id, roles=frozenset({unauthorized_role})),
            )

    # Reviewer identity mismatch rejected
    reviewer_actor = ActorContext(actor_id=reviewer_id, roles=frozenset({Role.REVIEWER}))
    with pytest.raises(ReviewerMismatchError):
        commands.record_decision(
            RecordReviewDecisionCommand(
                review_task_id=created.id,
                decision=ReviewDecisionType.APPROVE,
                reviewer_id=uuid.uuid4(),
            ),
            reviewer_actor,
        )

    # Unknown ReviewTask rejected
    with pytest.raises(ReviewTaskNotFoundError):
        commands.record_decision(
            RecordReviewDecisionCommand(
                review_task_id=uuid.uuid4(),
                decision=ReviewDecisionType.APPROVE,
                reviewer_id=reviewer_id,
            ),
            reviewer_actor,
        )

    # Valid APPROVE decision marks ReviewTask COMPLETED atomically
    completion = commands.record_decision(
        RecordReviewDecisionCommand(
            review_task_id=created.id,
            decision=ReviewDecisionType.APPROVE,
            reviewer_id=reviewer_id,
            comment="Approved after slice review",
            metadata={"confidence": "high"},
        ),
        reviewer_actor,
    )
    assert completion.review_task.status is ReviewTaskStatus.COMPLETED
    assert completion.review_task.completed_at == completion.review_decision.decided_at
    assert completion.review_decision.decision is ReviewDecisionType.APPROVE
    assert queries.list_pending_review_tasks() == ()
    assert queries.require_review_decision(completion.review_decision.id) == (
        completion.review_decision
    )

    completed_detail = queries.get_review_task_detail(created.id)
    assert completed_detail.review_decision == completion.review_decision

    # Conflicting / duplicate submission rejected (never overwrites first decision)
    with pytest.raises((DuplicateReviewDecisionError, ReviewTaskAlreadyCompletedError)):
        commands.record_decision(
            RecordReviewDecisionCommand(
                review_task_id=created.id,
                decision=ReviewDecisionType.REJECT,
                reviewer_id=reviewer_id,
            ),
            reviewer_actor,
        )
    assert queries.find_review_decision_by_task(created.id) == completion.review_decision

    with pytest.raises(ReviewDecisionNotFoundError):
        queries.require_review_decision(uuid.uuid4())


def test_list_pending_review_tasks_uses_single_query_and_rejects_corrupt_decision_pair(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_hr_services(monkeypatch)
    fx = _make_upstream_fixtures()
    store = _InMemoryHumanReviewStore(fx)
    session = cast(Session, _FakeSession(store))
    commands = HumanReviewCommandService(session)
    queries = HumanReviewQueryService(session)

    created = commands.create_review_task(
        CreateReviewTaskCommand(quality_gate_result_id=fx["gate_pass"].id)
    )
    assert store.find_by_task_calls == 0
    assert queries.list_pending_review_tasks() == (created,)
    assert store.list_pending_evidence_calls == 1
    assert store.find_by_task_calls == 0

    # Corrupt DB state: PENDING task with an attached ReviewDecision fails closed.
    bad_decision = ReviewDecision(
        id=uuid.uuid4(),
        review_task_id=created.id,
        decision=ReviewDecisionType.APPROVE,
        reviewer_id=uuid.uuid4(),
        decided_at=fx["now"],
        comment=None,
        metadata_={},
    )
    store.decisions[bad_decision.id] = bad_decision
    with pytest.raises(ValueError, match="PENDING ReviewTask"):
        queries.list_pending_review_tasks()
