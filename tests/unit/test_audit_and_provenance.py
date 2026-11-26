"""Unit tests for Phase X Audit & Provenance module.

Verifies:
1. AuditEvent ORM schema metadata, columns, and indexes.
2. AuditEventType taxonomy and command/snapshot immutability.
3. AuditCommandService and AuditQueryService persistence and query behaviors.
4. Provenance views (WorkflowProvenanceView, ModelProvenanceView, ReviewDecisionProvenanceView)
   with DAG consistency validation.
5. ProvenanceQueryService DAG reconstruction across terminal and non-terminal states:
   - APPROVED (full 13-node DAG with human approval)
   - REJECTED (full 13-node DAG with human rejection)
   - WAITING_FOR_REVIEW (pending review task, no decision)
   - GATE_FAILED (quality gate FAIL, zero review task)
   - TRAINING failure (training run FAILED, zero model version)
   - VALIDATION_FAILED (validation result valid=False, zero downstream runs)
   - With and without PreprocessingOperation / PreparedDataArtifact
6. Target not found (ProvenanceTargetNotFoundError) and broken upstream link
   (ProvenanceIntegrityError) error handling.
"""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, cast

import pytest
from pydantic import ValidationError
from sqlalchemy import Table
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance import (
    AuditCommandService,
    AuditEventNotFoundError,
    AuditEventSnapshot,
    AuditEventType,
    AuditQueryService,
    ModelProvenanceView,
    ProvenanceIntegrityError,
    ProvenanceQueryService,
    ProvenanceTargetNotFoundError,
    RecordAuditEventCommand,
    ReviewDecisionProvenanceView,
    WorkflowProvenanceView,
)
from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.dataset.preprocessing_contracts import (
    PreparedDataArtifactSnapshot,
    PreprocessingCompletionEnvelope,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
)
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    CombinationRule,
    ComparisonOperator,
    PluginCapability,
    QualityGateCondition,
)
from ai_lifecycle.evaluation import QualityGatePolicyStatus
from ai_lifecycle.evaluation.contracts import (
    EvaluatedCondition,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    QualityGateDecision,
    QualityGateResultSnapshot,
)
from ai_lifecycle.evaluation.schemas import QualityGatePolicySnapshot
from ai_lifecycle.human_review.contracts import (
    ReviewDecisionType,
    ReviewTaskStatus,
)
from ai_lifecycle.human_review.schemas import (
    ReviewDecisionSnapshot,
    ReviewTaskSnapshot,
)
from ai_lifecycle.model_lifecycle.contracts import (
    ProducedModelArtifactEvidence,
    TrainingCompletionEnvelope,
    TrainingErrorInfo,
    TrainingFailureCode,
    TrainingRunStatus,
)
from ai_lifecycle.model_lifecycle.snapshots import (
    ModelVersionSnapshot,
    TrainingRunSnapshot,
)
from ai_lifecycle.plugin_management.models import (
    PluginStatus,
    PluginValidationStatus,
)
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot
from ai_lifecycle.workflow.schemas import (
    ValidationResultSnapshot,
    WorkflowSnapshot,
)
from ai_lifecycle.workflow.state import WorkflowState

_HASH_A = "sha256:" + "a" * 64
_HASH_B = "sha256:" + "b" * 64
_HASH_C = "sha256:" + "c" * 64


# ==============================================================================
# 1. ORM Schema and Metadata Tests
# ==============================================================================


def test_audit_event_orm_table_metadata() -> None:
    table = cast(Table, AuditEvent.__table__)
    assert table.name == "audit_events"
    column_names = set(table.columns.keys())
    expected_columns = {
        "id",
        "event_type",
        "actor_id",
        "occurred_at",
        "target_type",
        "target_id",
        "details",
        "metadata",
    }
    assert column_names == expected_columns

    index_names = {idx.name for idx in table.indexes}
    assert "ix_audit_events_target_type_target_id" in index_names
    assert "ix_audit_events_occurred_at" in index_names


# ==============================================================================
# 2. AuditEventType and DTO Immutability Tests
# ==============================================================================


def test_audit_event_types_defined() -> None:
    expected_events = {
        "DATASET_REGISTERED",
        "DATASET_VERSION_CREATED",
        "PLUGIN_REGISTERED",
        "PLUGIN_ENABLED",
        "PLUGIN_DISABLED",
        "QUALITY_GATE_POLICY_REGISTERED",
        "QUALITY_GATE_POLICY_DISABLED",
        "WORKFLOW_CREATED",
        "WORKFLOW_STARTED",
        "WORKFLOW_START_FAILED",
        "DOMAIN_VALIDATION_COMPLETED",
        "DOMAIN_VALIDATION_REJECTED",
        "DOMAIN_VALIDATION_EXECUTION_FAILED",
        "PREPROCESSING_COMPLETED",
        "PREPROCESSING_FAILED",
        "TRAINING_STARTED",
        "TRAINING_COMPLETED",
        "TRAINING_FAILED",
        "MODEL_VERSION_REGISTERED",
        "MODEL_REGISTRATION_FAILED",
        "EVALUATION_STARTED",
        "EVALUATION_COMPLETED",
        "EVALUATION_FAILED",
        "QUALITY_GATE_EVALUATED",
        "QUALITY_GATE_EXECUTION_FAILED",
        "REVIEW_TASK_CREATED",
        "REVIEW_TASK_CREATION_FAILED",
        "REVIEW_DECISION_RECORDED",
    }
    actual_events = {event.value for event in AuditEventType}
    assert actual_events == expected_events


def test_record_audit_event_command_validation() -> None:
    target_id = uuid.uuid4()
    cmd = RecordAuditEventCommand(
        event_type=AuditEventType.WORKFLOW_STARTED,
        actor_id=uuid.uuid4(),
        target_type="Workflow",
        target_id=target_id,
        details={"stage": "PRE_EXECUTION"},
        metadata={"source": "api"},
    )
    assert cmd.target_type == "Workflow"
    assert cmd.target_id == target_id
    assert cmd.details["stage"] == "PRE_EXECUTION"

    # Blank target_type rejected
    with pytest.raises(ValidationError):
        RecordAuditEventCommand(
            event_type=AuditEventType.WORKFLOW_STARTED,
            target_type="   ",
            target_id=target_id,
        )

    # Immutable DTO rejected on mutation
    with pytest.raises(ValidationError):
        cmd.target_type = "Dataset"


# ==============================================================================
# 3. AuditCommandService & AuditQueryService Unit Tests (with Fake Session)
# ==============================================================================


class FakeAuditSession:
    """In-memory Session mock for audit_events."""

    def __init__(self) -> None:
        self.rows: dict[uuid.UUID, AuditEvent] = {}
        self.flushed = False

    def add(self, obj: Any) -> None:
        if isinstance(obj, AuditEvent):
            self.rows[obj.id] = obj

    def get(self, model: type[AuditEvent], ident: uuid.UUID, **kwargs: Any) -> AuditEvent | None:
        return self.rows.get(ident)

    def flush(self) -> None:
        self.flushed = True

    def scalars(self, statement: Any) -> list[AuditEvent]:
        res = list(self.rows.values())
        for criterion in getattr(statement, "_where_criteria", ()):
            col_name = getattr(criterion.left, "name", None)
            expected_val = getattr(criterion.right, "value", None)
            if col_name and expected_val is not None:
                res = [e for e in res if getattr(e, col_name) == expected_val]
        res = sorted(res, key=lambda e: (e.occurred_at, e.id))
        limit_val = getattr(statement, "_limit", None)
        if limit_val is not None:
            res = res[:limit_val]
        return res


def test_audit_command_and_query_service() -> None:
    fake_session = FakeAuditSession()
    command_service = AuditCommandService(cast(Session, fake_session))
    query_service = AuditQueryService(cast(Session, fake_session))

    actor_id = uuid.uuid4()
    target_id = uuid.uuid4()
    now = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)

    cmd = RecordAuditEventCommand(
        event_type=AuditEventType.WORKFLOW_STARTED,
        actor_id=actor_id,
        target_type="Workflow",
        target_id=target_id,
        occurred_at=now,
        details={"info": "started"},
        metadata={"env": "test"},
    )

    snapshot = command_service.record_event(cmd)
    assert fake_session.flushed is True
    assert snapshot.event_type == AuditEventType.WORKFLOW_STARTED
    assert snapshot.actor_id == actor_id
    assert snapshot.target_id == target_id
    assert snapshot.target_type == "Workflow"
    assert snapshot.occurred_at == now
    assert snapshot.details == {"info": "started"}
    assert isinstance(snapshot, AuditEventSnapshot)

    # Query by ID
    found = query_service.get_event(snapshot.id)
    assert found is not None
    assert found.id == snapshot.id
    assert found.event_type == snapshot.event_type

    required = query_service.require_event(snapshot.id)
    assert required.id == snapshot.id

    # Not found
    non_existent = uuid.uuid4()
    assert query_service.get_event(non_existent) is None
    with pytest.raises(AuditEventNotFoundError) as exc_info:
        query_service.require_event(non_existent)
    assert exc_info.value.event_id == non_existent

    # List by target
    events_for_target = query_service.list_events_by_target("Workflow", target_id)
    assert len(events_for_target) == 1
    assert events_for_target[0].id == snapshot.id

    events_empty = query_service.list_events_by_target("Workflow", uuid.uuid4())
    assert len(events_empty) == 0

    # List events with filters
    all_events = query_service.list_events()
    assert len(all_events) == 1

    by_type = query_service.list_events(event_type=AuditEventType.WORKFLOW_STARTED)
    assert len(by_type) == 1

    by_actor = query_service.list_events(actor_id=actor_id)
    assert len(by_actor) == 1

    by_other_actor = query_service.list_events(actor_id=uuid.uuid4())
    assert len(by_other_actor) == 0


# ==============================================================================
# 4. Provenance DAG Fixtures Setup
# ==============================================================================


def _make_full_lifecycle_dag() -> dict[str, Any]:
    now = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)
    workflow_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    dataset_id = uuid.uuid4()
    source_dv_id = uuid.uuid4()
    eval_dv_id = uuid.uuid4()
    plugin_reg_id = uuid.uuid4()
    policy_id = uuid.uuid4()
    val_res_id = uuid.uuid4()
    prep_op_id = uuid.uuid4()
    prep_art_id = uuid.uuid4()
    tr_id = uuid.uuid4()
    mv_id = uuid.uuid4()
    eval_run_id = uuid.uuid4()
    eval_res_id = uuid.uuid4()
    gate_res_id = uuid.uuid4()
    rt_id = uuid.uuid4()
    rd_id = uuid.uuid4()

    source_dv = DatasetVersionSnapshot(
        id=source_dv_id,
        dataset_id=dataset_id,
        version=1,
        manifest_ref="local://datasets/train/v1/manifest.json",
        content_identity=_HASH_A,
        created_at=now,
        created_by=actor_id,
        metadata={},
    )
    eval_dv = DatasetVersionSnapshot(
        id=eval_dv_id,
        dataset_id=dataset_id,
        version=2,
        manifest_ref="local://datasets/eval/v2/manifest.json",
        content_identity=_HASH_B,
        created_at=now,
        created_by=actor_id,
        metadata={},
    )
    plugin_reg = PluginRegistrationSnapshot(
        id=plugin_reg_id,
        plugin_id="medical-xray",
        version="1.0.0",
        name="Medical XRay",
        domain_type="medical_imaging",
        capabilities=frozenset(
            {
                PluginCapability.VALIDATION,
                PluginCapability.PREPROCESSING,
                PluginCapability.TRAINING,
                PluginCapability.EVALUATION,
            }
        ),
        artifact_ref="ai_lifecycle_plugins.primary_cv:plugin",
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
    workflow = WorkflowSnapshot(
        id=workflow_id,
        source_dataset_version_id=source_dv_id,
        evaluation_dataset_version_id=eval_dv_id,
        plugin_registration_id=plugin_reg_id,
        quality_gate_policy_id=policy_id,
        lifecycle_config={"validation_config": {}, "training_config": {}, "evaluation_config": {}},
        initiated_by=actor_id,
        state=WorkflowState.APPROVED,
        created_at=now,
        started_at=now + timedelta(seconds=1),
        completed_at=now + timedelta(seconds=60),
        failure_reason=None,
        metadata={},
    )
    val_res = ValidationResultSnapshot(
        id=val_res_id,
        workflow_id=workflow_id,
        valid=True,
        violations=(),
        warnings=(),
        summary="Validation passed",
        created_at=now + timedelta(seconds=2),
        metadata={},
    )
    prep_completion = PreprocessingCompletionEnvelope(
        schema_version=1,
        preprocessing_summary="Preprocessed 100 images",
        applied_config={"resize": [224, 224]},
        output_metadata={},
    )
    prep_op = PreprocessingOperationSnapshot(
        id=prep_op_id,
        workflow_id=workflow_id,
        source_dataset_version_id=source_dv_id,
        plugin_registration_id=plugin_reg_id,
        preprocessing_config={"resize": [224, 224]},
        status=PreprocessingStatus.SUCCEEDED,
        started_at=now + timedelta(seconds=3),
        completed_at=now + timedelta(seconds=8),
        error_info=None,
        metadata={"completion": prep_completion.model_dump(mode="json")},
        preprocessing_summary="Preprocessed 100 images",
        applied_config={"resize": [224, 224]},
        output_metadata={},
    )
    prep_art = PreparedDataArtifactSnapshot(
        id=prep_art_id,
        preprocessing_operation_id=prep_op_id,
        artifact_ref=f"local://prepared/{workflow_id}/{prep_op_id}/{prep_art_id}/artifact.bin",
        artifact_hash=_HASH_C,
        created_at=now + timedelta(seconds=8),
        metadata={},
    )
    model_ref = f"local://models/{workflow_id}/{tr_id}/{uuid.uuid4()}/model.bin"
    produced_art = ProducedModelArtifactEvidence(
        artifact_ref=model_ref,
        artifact_hash=_HASH_A,
        metadata={},
    )
    tr_completion = TrainingCompletionEnvelope(
        schema_version=1,
        produced_model_artifact=produced_art,
        training_summary="Training succeeded",
        training_metrics={"loss": 0.05},
        output_metadata={},
    )
    training_run = TrainingRunSnapshot(
        id=tr_id,
        workflow_id=workflow_id,
        source_dataset_version_id=source_dv_id,
        prepared_data_artifact_id=prep_art_id,
        plugin_registration_id=plugin_reg_id,
        training_config={"epochs": 10},
        status=TrainingRunStatus.SUCCEEDED,
        started_at=now + timedelta(seconds=9),
        completed_at=now + timedelta(seconds=25),
        error_info=None,
        metadata={"completion": tr_completion.model_dump(mode="json")},
        training_summary="Training succeeded",
        training_metrics={"loss": 0.05},
        output_metadata={},
        produced_model_artifact=produced_art,
    )
    model_version = ModelVersionSnapshot(
        id=mv_id,
        training_run_id=tr_id,
        model_artifact_ref=model_ref,
        model_artifact_hash=_HASH_A,
        created_at=now + timedelta(seconds=26),
        metadata={},
    )
    eval_run = EvaluationRunSnapshot(
        id=eval_run_id,
        workflow_id=workflow_id,
        model_version_id=mv_id,
        evaluation_dataset_version_id=eval_dv_id,
        prepared_data_artifact_id=None,
        plugin_registration_id=plugin_reg_id,
        evaluation_config={"batch_size": 16},
        status=EvaluationRunStatus.SUCCEEDED,
        started_at=now + timedelta(seconds=27),
        completed_at=now + timedelta(seconds=35),
        error_info=None,
        metadata={},
    )
    eval_res = EvaluationResultSnapshot(
        id=eval_res_id,
        evaluation_run_id=eval_run_id,
        metrics={"sensitivity": 0.94, "specificity": 0.91},
        summary="Evaluation passed",
        artifact_refs=(
            ArtifactDescriptor(
                artifact_ref=f"local://evaluations/{workflow_id}/{eval_run_id}/report.json",
                artifact_hash=_HASH_B,
                metadata={},
            ),
        ),
        created_at=now + timedelta(seconds=35),
        metadata={},
    )
    gate_res = QualityGateResultSnapshot(
        id=gate_res_id,
        evaluation_result_id=eval_res_id,
        quality_gate_policy_id=policy_id,
        decision=QualityGateDecision.PASS,
        evaluated_conditions=(
            EvaluatedCondition(
                metric="sensitivity",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.85,
                observed_value=0.94,
                passed=True,
            ),
        ),
        created_at=now + timedelta(seconds=36),
        metadata={},
    )
    review_task = ReviewTaskSnapshot(
        id=rt_id,
        quality_gate_result_id=gate_res_id,
        status=ReviewTaskStatus.COMPLETED,
        created_at=now + timedelta(seconds=37),
        completed_at=now + timedelta(seconds=45),
        metadata={},
    )
    review_decision = ReviewDecisionSnapshot(
        id=rd_id,
        review_task_id=rt_id,
        decision=ReviewDecisionType.APPROVE,
        reviewer_id=actor_id,
        decided_at=now + timedelta(seconds=45),
        comment="Model approved for clinical trial",
        metadata={},
    )

    return {
        "workflow": workflow,
        "source_dataset_version": source_dv,
        "evaluation_dataset_version": eval_dv,
        "plugin_registration": plugin_reg,
        "quality_gate_policy": policy,
        "validation_result": val_res,
        "preprocessing_operation": prep_op,
        "prepared_data_artifact": prep_art,
        "training_run": training_run,
        "model_version": model_version,
        "evaluation_run": eval_run,
        "evaluation_result": eval_res,
        "quality_gate_result": gate_res,
        "review_task": review_task,
        "review_decision": review_decision,
    }


class StubQueryServices:
    """Configurable in-memory stub for all 7 Core *QueryService classes."""

    def __init__(self, entities: dict[str, Any]) -> None:
        self.entities = entities

    # WorkflowQueryService methods
    def get_workflow(self, wid: uuid.UUID) -> WorkflowSnapshot | None:
        wf: WorkflowSnapshot | None = self.entities.get("workflow")
        return wf if wf is not None and wf.id == wid else None

    def find_validation_result_by_workflow(self, wid: uuid.UUID) -> ValidationResultSnapshot | None:
        vr: ValidationResultSnapshot | None = self.entities.get("validation_result")
        return vr if vr is not None and vr.workflow_id == wid else None

    # DatasetQueryService methods
    def get_dataset_version(self, dvid: uuid.UUID) -> DatasetVersionSnapshot | None:
        for key in ("source_dataset_version", "evaluation_dataset_version"):
            dv: DatasetVersionSnapshot | None = self.entities.get(key)
            if dv is not None and dv.id == dvid:
                return dv
        return None

    def get_preprocessing_operation(
        self, op_id: uuid.UUID
    ) -> PreprocessingOperationSnapshot | None:
        op: PreprocessingOperationSnapshot | None = self.entities.get("preprocessing_operation")
        return op if op is not None and op.id == op_id else None

    def find_preprocessing_operation_by_workflow(
        self, wid: uuid.UUID
    ) -> PreprocessingOperationSnapshot | None:
        op: PreprocessingOperationSnapshot | None = self.entities.get("preprocessing_operation")
        return op if op is not None and op.workflow_id == wid else None

    def find_prepared_data_artifact_by_operation(
        self, op_id: uuid.UUID
    ) -> PreparedDataArtifactSnapshot | None:
        art: PreparedDataArtifactSnapshot | None = self.entities.get("prepared_data_artifact")
        return art if art is not None and art.preprocessing_operation_id == op_id else None

    def get_prepared_data_artifact(self, art_id: uuid.UUID) -> PreparedDataArtifactSnapshot | None:
        art: PreparedDataArtifactSnapshot | None = self.entities.get("prepared_data_artifact")
        return art if art is not None and art.id == art_id else None

    # PluginRegistryQueryService methods
    def get_registration(self, prid: uuid.UUID) -> PluginRegistrationSnapshot | None:
        pr: PluginRegistrationSnapshot | None = self.entities.get("plugin_registration")
        return pr if pr is not None and pr.id == prid else None

    # QualityGatePolicyQueryService methods
    def get_policy(self, pid: uuid.UUID) -> QualityGatePolicySnapshot | None:
        pol: QualityGatePolicySnapshot | None = self.entities.get("quality_gate_policy")
        return pol if pol is not None and pol.id == pid else None

    # ModelLifecycleQueryService methods
    def get_training_run(self, tr_id: uuid.UUID) -> TrainingRunSnapshot | None:
        tr: TrainingRunSnapshot | None = self.entities.get("training_run")
        return tr if tr is not None and tr.id == tr_id else None

    def find_training_run_by_workflow(self, wid: uuid.UUID) -> TrainingRunSnapshot | None:
        tr: TrainingRunSnapshot | None = self.entities.get("training_run")
        return tr if tr is not None and tr.workflow_id == wid else None

    def get_model_version(self, mv_id: uuid.UUID) -> ModelVersionSnapshot | None:
        mv: ModelVersionSnapshot | None = self.entities.get("model_version")
        return mv if mv is not None and mv.id == mv_id else None

    def find_model_version_by_training_run(self, tr_id: uuid.UUID) -> ModelVersionSnapshot | None:
        mv: ModelVersionSnapshot | None = self.entities.get("model_version")
        return mv if mv is not None and mv.training_run_id == tr_id else None

    # EvaluationQueryService methods
    def get_evaluation_run(self, er_id: uuid.UUID) -> EvaluationRunSnapshot | None:
        er: EvaluationRunSnapshot | None = self.entities.get("evaluation_run")
        return er if er is not None and er.id == er_id else None

    def find_evaluation_run_by_workflow(self, wid: uuid.UUID) -> EvaluationRunSnapshot | None:
        er: EvaluationRunSnapshot | None = self.entities.get("evaluation_run")
        return er if er is not None and er.workflow_id == wid else None

    def get_evaluation_result(self, res_id: uuid.UUID) -> EvaluationResultSnapshot | None:
        res: EvaluationResultSnapshot | None = self.entities.get("evaluation_result")
        return res if res is not None and res.id == res_id else None

    def find_evaluation_result_by_run(self, er_id: uuid.UUID) -> EvaluationResultSnapshot | None:
        res: EvaluationResultSnapshot | None = self.entities.get("evaluation_result")
        return res if res is not None and res.evaluation_run_id == er_id else None

    def get_quality_gate_result(self, qr_id: uuid.UUID) -> QualityGateResultSnapshot | None:
        qr: QualityGateResultSnapshot | None = self.entities.get("quality_gate_result")
        return qr if qr is not None and qr.id == qr_id else None

    def find_quality_gate_result_by_evaluation_result(
        self, res_id: uuid.UUID
    ) -> QualityGateResultSnapshot | None:
        qr: QualityGateResultSnapshot | None = self.entities.get("quality_gate_result")
        return qr if qr is not None and qr.evaluation_result_id == res_id else None

    # HumanReviewQueryService methods
    def get_review_task(self, rt_id: uuid.UUID) -> ReviewTaskSnapshot | None:
        rt: ReviewTaskSnapshot | None = self.entities.get("review_task")
        return rt if rt is not None and rt.id == rt_id else None

    def find_review_task_by_quality_gate_result(
        self, qr_id: uuid.UUID
    ) -> ReviewTaskSnapshot | None:
        rt: ReviewTaskSnapshot | None = self.entities.get("review_task")
        return rt if rt is not None and rt.quality_gate_result_id == qr_id else None

    def get_review_decision(self, rd_id: uuid.UUID) -> ReviewDecisionSnapshot | None:
        rd: ReviewDecisionSnapshot | None = self.entities.get("review_decision")
        return rd if rd is not None and rd.id == rd_id else None

    def find_review_decision_by_task(self, rt_id: uuid.UUID) -> ReviewDecisionSnapshot | None:
        rd: ReviewDecisionSnapshot | None = self.entities.get("review_decision")
        return rd if rd is not None and rd.review_task_id == rt_id else None


def _make_provenance_service(entities: dict[str, Any]) -> ProvenanceQueryService:
    stub = StubQueryServices(entities)
    return ProvenanceQueryService(
        session=cast(Session, FakeAuditSession()),
        workflow_query=cast(Any, stub),
        dataset_query=cast(Any, stub),
        plugin_query=cast(Any, stub),
        policy_query=cast(Any, stub),
        model_query=cast(Any, stub),
        eval_query=cast(Any, stub),
        hr_query=cast(Any, stub),
    )


# ==============================================================================
# 5. Provenance Views & ProvenanceQueryService Tests
# ==============================================================================


def test_full_dag_reconstruction_approved() -> None:
    entities = _make_full_lifecycle_dag()
    service = _make_provenance_service(entities)

    # 1. WorkflowProvenanceView
    wf_view = service.get_workflow_provenance(entities["workflow"].id)
    assert wf_view.workflow.id == entities["workflow"].id
    assert wf_view.source_dataset_version.id == entities["source_dataset_version"].id
    assert wf_view.evaluation_dataset_version.id == entities["evaluation_dataset_version"].id
    assert wf_view.plugin_registration.id == entities["plugin_registration"].id
    assert wf_view.quality_gate_policy.id == entities["quality_gate_policy"].id
    assert wf_view.validation_result is not None
    assert wf_view.preprocessing_operation is not None
    assert wf_view.prepared_data_artifact is not None
    assert wf_view.training_run is not None
    assert wf_view.model_version is not None
    assert wf_view.evaluation_run is not None
    assert wf_view.evaluation_result is not None
    assert wf_view.quality_gate_result is not None
    assert wf_view.review_task is not None
    assert wf_view.review_decision is not None
    assert wf_view.review_decision.decision == ReviewDecisionType.APPROVE

    # 2. ModelProvenanceView
    model_view = service.get_model_provenance(entities["model_version"].id)
    assert model_view.model_version.id == entities["model_version"].id
    assert model_view.training_run.id == entities["training_run"].id
    assert model_view.workflow.id == entities["workflow"].id
    assert model_view.review_decision is not None
    assert model_view.review_decision.decision == ReviewDecisionType.APPROVE

    # 3. ReviewDecisionProvenanceView
    decision_view = service.get_review_decision_provenance(entities["review_decision"].id)
    assert decision_view.review_decision.id == entities["review_decision"].id
    assert decision_view.review_task.id == entities["review_task"].id
    assert decision_view.quality_gate_result.id == entities["quality_gate_result"].id
    assert decision_view.model_version.id == entities["model_version"].id
    assert decision_view.training_run.id == entities["training_run"].id
    assert decision_view.workflow.id == entities["workflow"].id
    assert isinstance(decision_view, ReviewDecisionProvenanceView)


def test_full_dag_reconstruction_rejected() -> None:
    entities = _make_full_lifecycle_dag()
    entities["workflow"] = entities["workflow"].model_copy(update={"state": WorkflowState.REJECTED})
    entities["review_decision"] = entities["review_decision"].model_copy(
        update={
            "decision": ReviewDecisionType.REJECT,
            "comment": "Model rejected due to bias in subgroup",
        }
    )
    service = _make_provenance_service(entities)

    wf_view = service.get_workflow_provenance(entities["workflow"].id)
    assert wf_view.workflow.state == WorkflowState.REJECTED
    assert wf_view.review_decision is not None
    assert wf_view.review_decision.decision == ReviewDecisionType.REJECT

    decision_view = service.get_review_decision_provenance(entities["review_decision"].id)
    assert decision_view.review_decision.decision == ReviewDecisionType.REJECT


def test_provenance_waiting_for_review_unreached_decision() -> None:
    entities = _make_full_lifecycle_dag()
    entities["workflow"] = entities["workflow"].model_copy(
        update={"state": WorkflowState.WAITING_FOR_REVIEW, "completed_at": None}
    )
    entities["review_task"] = entities["review_task"].model_copy(
        update={"status": ReviewTaskStatus.PENDING, "completed_at": None}
    )
    entities["review_decision"] = None
    service = _make_provenance_service(entities)

    wf_view = service.get_workflow_provenance(entities["workflow"].id)
    assert wf_view.workflow.state == WorkflowState.WAITING_FOR_REVIEW
    assert wf_view.review_task is not None
    assert wf_view.review_task.status == ReviewTaskStatus.PENDING
    assert wf_view.review_decision is None  # Unreached downstream entity is None, NEVER fabricated!

    model_view = service.get_model_provenance(entities["model_version"].id)
    assert model_view.review_task is not None
    assert model_view.review_decision is None


def test_provenance_gate_failed_unreached_review() -> None:
    entities = _make_full_lifecycle_dag()
    now = entities["workflow"].created_at
    entities["workflow"] = entities["workflow"].model_copy(
        update={"state": WorkflowState.GATE_FAILED}
    )
    entities["quality_gate_result"] = QualityGateResultSnapshot(
        id=uuid.uuid4(),
        evaluation_result_id=entities["evaluation_result"].id,
        quality_gate_policy_id=entities["quality_gate_policy"].id,
        decision=QualityGateDecision.FAIL,
        evaluated_conditions=(
            EvaluatedCondition(
                metric="sensitivity",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.85,
                observed_value=0.72,
                passed=False,
            ),
        ),
        created_at=now + timedelta(seconds=36),
        metadata={},
    )
    entities["review_task"] = None
    entities["review_decision"] = None
    service = _make_provenance_service(entities)

    wf_view = service.get_workflow_provenance(entities["workflow"].id)
    assert wf_view.workflow.state == WorkflowState.GATE_FAILED
    assert wf_view.quality_gate_result is not None
    assert wf_view.quality_gate_result.decision == QualityGateDecision.FAIL
    assert wf_view.review_task is None  # Never fabricated!
    assert wf_view.review_decision is None

    model_view = service.get_model_provenance(entities["model_version"].id)
    assert model_view.quality_gate_result is not None
    assert model_view.review_task is None


def test_provenance_training_failed_unreached_model_and_eval() -> None:
    entities = _make_full_lifecycle_dag()
    now = entities["workflow"].created_at
    entities["workflow"] = entities["workflow"].model_copy(update={"state": WorkflowState.FAILED})
    entities["training_run"] = entities["training_run"].model_copy(
        update={
            "status": TrainingRunStatus.FAILED,
            "completed_at": now + timedelta(seconds=15),
            "error_info": TrainingErrorInfo.for_code(TrainingFailureCode.EXECUTION_FAILED),
            "metadata": {},
            "training_summary": None,
            "training_metrics": None,
            "output_metadata": None,
            "produced_model_artifact": None,
        }
    )
    entities["model_version"] = None
    entities["evaluation_run"] = None
    entities["evaluation_result"] = None
    entities["quality_gate_result"] = None
    entities["review_task"] = None
    entities["review_decision"] = None
    service = _make_provenance_service(entities)

    wf_view = service.get_workflow_provenance(entities["workflow"].id)
    assert wf_view.workflow.state == WorkflowState.FAILED
    assert wf_view.training_run is not None
    assert wf_view.training_run.status == TrainingRunStatus.FAILED
    assert wf_view.model_version is None
    assert wf_view.evaluation_run is None
    assert wf_view.evaluation_result is None
    assert wf_view.quality_gate_result is None
    assert wf_view.review_task is None
    assert wf_view.review_decision is None


def test_provenance_validation_failed_unreached_training() -> None:
    entities = _make_full_lifecycle_dag()
    entities["workflow"] = entities["workflow"].model_copy(
        update={"state": WorkflowState.VALIDATION_FAILED}
    )
    entities["validation_result"] = entities["validation_result"].model_copy(
        update={"valid": False, "violations": ("Sample 12 corrupt",), "summary": "Rejected"}
    )
    entities["preprocessing_operation"] = None
    entities["prepared_data_artifact"] = None
    entities["training_run"] = None
    entities["model_version"] = None
    entities["evaluation_run"] = None
    entities["evaluation_result"] = None
    entities["quality_gate_result"] = None
    entities["review_task"] = None
    entities["review_decision"] = None
    service = _make_provenance_service(entities)

    wf_view = service.get_workflow_provenance(entities["workflow"].id)
    assert wf_view.workflow.state == WorkflowState.VALIDATION_FAILED
    assert wf_view.validation_result is not None
    assert wf_view.validation_result.valid is False
    assert wf_view.preprocessing_operation is None
    assert wf_view.prepared_data_artifact is None
    assert wf_view.training_run is None
    assert wf_view.model_version is None
    assert wf_view.evaluation_run is None


def test_provenance_without_preprocessing() -> None:
    entities = _make_full_lifecycle_dag()
    entities["preprocessing_operation"] = None
    entities["prepared_data_artifact"] = None
    entities["training_run"] = entities["training_run"].model_copy(
        update={"prepared_data_artifact_id": None}
    )
    service = _make_provenance_service(entities)

    wf_view = service.get_workflow_provenance(entities["workflow"].id)
    assert wf_view.preprocessing_operation is None
    assert wf_view.prepared_data_artifact is None
    assert wf_view.training_run is not None
    assert wf_view.model_version is not None

    model_view = service.get_model_provenance(entities["model_version"].id)
    assert model_view.preprocessing_operation is None
    assert model_view.prepared_data_artifact is None

    decision_view = service.get_review_decision_provenance(entities["review_decision"].id)
    assert decision_view.preprocessing_operation is None
    assert decision_view.prepared_data_artifact is None


# ==============================================================================
# 6. Target Not Found & Integrity Error Handling Tests
# ==============================================================================


def test_target_not_found_errors() -> None:
    entities = _make_full_lifecycle_dag()
    service = _make_provenance_service(entities)
    missing_id = uuid.uuid4()

    # Workflow not found
    with pytest.raises(ProvenanceTargetNotFoundError) as exc_wf:
        service.get_workflow_provenance(missing_id)
    assert exc_wf.value.target_type == "Workflow"
    assert exc_wf.value.target_id == missing_id

    # ModelVersion not found
    with pytest.raises(ProvenanceTargetNotFoundError) as exc_mv:
        service.get_model_provenance(missing_id)
    assert exc_mv.value.target_type == "ModelVersion"
    assert exc_mv.value.target_id == missing_id

    # ReviewDecision not found
    with pytest.raises(ProvenanceTargetNotFoundError) as exc_rd:
        service.get_review_decision_provenance(missing_id)
    assert exc_rd.value.target_type == "ReviewDecision"
    assert exc_rd.value.target_id == missing_id


def test_workflow_provenance_integrity_error_on_broken_upstream() -> None:
    entities = _make_full_lifecycle_dag()
    entities["source_dataset_version"] = None  # Broken link!
    service = _make_provenance_service(entities)

    with pytest.raises(ProvenanceIntegrityError):
        service.get_workflow_provenance(entities["workflow"].id)


def test_model_provenance_integrity_error_on_missing_training_run() -> None:
    entities = _make_full_lifecycle_dag()
    entities["training_run"] = None  # Missing producing training run!
    service = _make_provenance_service(entities)

    with pytest.raises(ProvenanceIntegrityError):
        service.get_model_provenance(entities["model_version"].id)


def test_review_decision_integrity_error_on_missing_review_task() -> None:
    entities = _make_full_lifecycle_dag()
    entities["review_task"] = None  # Missing review task!
    service = _make_provenance_service(entities)

    with pytest.raises(ProvenanceIntegrityError):
        service.get_review_decision_provenance(entities["review_decision"].id)


def test_review_decision_integrity_error_on_workflow_mismatch() -> None:
    entities = _make_full_lifecycle_dag()
    # TrainingRun and EvaluationRun belong to different workflows
    entities["training_run"] = entities["training_run"].model_copy(
        update={"workflow_id": uuid.uuid4()}
    )
    service = _make_provenance_service(entities)

    with pytest.raises(ProvenanceIntegrityError):
        service.get_review_decision_provenance(entities["review_decision"].id)


def test_provenance_view_direct_dag_consistency_rejection() -> None:
    entities = _make_full_lifecycle_dag()

    # Mismatched source dataset in WorkflowProvenanceView
    mismatched_dv = entities["source_dataset_version"].model_copy(update={"id": uuid.uuid4()})
    with pytest.raises(ValidationError):
        WorkflowProvenanceView(
            workflow=entities["workflow"],
            source_dataset_version=mismatched_dv,
            evaluation_dataset_version=entities["evaluation_dataset_version"],
            plugin_registration=entities["plugin_registration"],
            quality_gate_policy=entities["quality_gate_policy"],
        )

    # Mismatched model_version producing training run in ModelProvenanceView
    mismatched_mv = entities["model_version"].model_copy(update={"training_run_id": uuid.uuid4()})
    with pytest.raises(ValidationError):
        ModelProvenanceView(
            model_version=mismatched_mv,
            training_run=entities["training_run"],
            workflow=entities["workflow"],
            source_dataset_version=entities["source_dataset_version"],
            evaluation_dataset_version=entities["evaluation_dataset_version"],
            plugin_registration=entities["plugin_registration"],
            quality_gate_policy=entities["quality_gate_policy"],
        )


@pytest.mark.parametrize(
    ("entity_key", "updates"),
    [
        ("preprocessing_operation", {"source_dataset_version_id": uuid.uuid4()}),
        ("preprocessing_operation", {"plugin_registration_id": uuid.uuid4()}),
        ("training_run", {"source_dataset_version_id": uuid.uuid4()}),
        ("training_run", {"plugin_registration_id": uuid.uuid4()}),
        ("training_run", {"prepared_data_artifact_id": uuid.uuid4()}),
        ("evaluation_run", {"model_version_id": uuid.uuid4()}),
        ("evaluation_run", {"evaluation_dataset_version_id": uuid.uuid4()}),
        ("evaluation_run", {"plugin_registration_id": uuid.uuid4()}),
        ("evaluation_run", {"prepared_data_artifact_id": uuid.uuid4()}),
        ("quality_gate_result", {"quality_gate_policy_id": uuid.uuid4()}),
    ],
)
def test_core08_provenance_views_reject_every_cross_edge_mismatch(
    entity_key: str, updates: dict[str, Any]
) -> None:
    entities = _make_full_lifecycle_dag()
    mutated = dict(entities)
    mutated[entity_key] = entities[entity_key].model_copy(update=updates)

    with pytest.raises(ValidationError):
        WorkflowProvenanceView(**mutated)
    with pytest.raises(ValidationError):
        ModelProvenanceView(**mutated)
    with pytest.raises(ValidationError):
        ReviewDecisionProvenanceView(**mutated)


def test_core08_orphan_prepared_artifact_and_dangling_prepared_ref_fail_closed() -> None:
    entities = _make_full_lifecycle_dag()

    # Orphan prepared_data_artifact without preprocessing_operation rejected in all 3 views.
    orphan = dict(entities)
    orphan["preprocessing_operation"] = None
    with pytest.raises(ValidationError, match="preprocessing_operation"):
        WorkflowProvenanceView(**orphan)
    with pytest.raises(ValidationError, match="preprocessing_operation"):
        ModelProvenanceView(**orphan)
    with pytest.raises(ValidationError, match="preprocessing_operation"):
        ReviewDecisionProvenanceView(**orphan)

    # Dangling training_run.prepared_data_artifact_id fails closed in get_workflow_provenance.
    dangling_train = _make_full_lifecycle_dag()
    dangling_train["preprocessing_operation"] = None
    dangling_train["prepared_data_artifact"] = None
    dangling_train["training_run"] = dangling_train["training_run"].model_copy(
        update={"prepared_data_artifact_id": uuid.uuid4()}
    )
    svc_train = _make_provenance_service(dangling_train)
    with pytest.raises(ProvenanceIntegrityError, match="prepared_data_artifact"):
        svc_train.get_workflow_provenance(dangling_train["workflow"].id)
    with pytest.raises(ProvenanceIntegrityError, match="prepared_data_artifact"):
        svc_train.get_model_provenance(dangling_train["model_version"].id)
    with pytest.raises(ProvenanceIntegrityError, match="prepared_data_artifact"):
        svc_train.get_review_decision_provenance(dangling_train["review_decision"].id)

    # Dangling evaluation_run.prepared_data_artifact_id fails closed in all 3 views.
    dangling_eval = _make_full_lifecycle_dag()
    dangling_eval["evaluation_run"] = dangling_eval["evaluation_run"].model_copy(
        update={"prepared_data_artifact_id": uuid.uuid4()}
    )
    svc_eval = _make_provenance_service(dangling_eval)
    with pytest.raises(ProvenanceIntegrityError, match="prepared_data_artifact"):
        svc_eval.get_workflow_provenance(dangling_eval["workflow"].id)
    with pytest.raises(ProvenanceIntegrityError, match="prepared_data_artifact"):
        svc_eval.get_model_provenance(dangling_eval["model_version"].id)
    with pytest.raises(ProvenanceIntegrityError, match="prepared_data_artifact"):
        svc_eval.get_review_decision_provenance(dangling_eval["review_decision"].id)

    # Resolved prepared_data_artifact whose producing operation is missing fails closed.
    missing_op = _make_full_lifecycle_dag()
    missing_op["preprocessing_operation"] = None
    svc_missing_op = _make_provenance_service(missing_op)
    with pytest.raises(ProvenanceIntegrityError, match="(?i)preprocessing_operation|Preprocessing"):
        svc_missing_op.get_workflow_provenance(missing_op["workflow"].id)
    with pytest.raises(ProvenanceIntegrityError, match="(?i)preprocessing_operation|Preprocessing"):
        svc_missing_op.get_model_provenance(missing_op["model_version"].id)
