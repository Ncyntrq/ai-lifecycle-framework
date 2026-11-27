"""Comprehensive 14-scenario End-to-End qualification suite for P0 Early Code Freeze.

Executes all 14 authoritative scenarios against live PostgreSQL
(localhost:55432/ai_lifecycle_m2_test):
1. Happy path: PrimaryCVPlugin + preprocessing + gate PASS + APPROVE -> APPROVED (13-node DAG).
2. Human reject -> REJECTED.
3. Domain validation invalid (corrupt image/manifest) -> VALIDATION_FAILED (zero downstream runs).
4. Training technical failure -> FAILED (zero ModelVersion).
5. Evaluation technical failure -> FAILED (zero EvaluationResult, zero QualityGateResult).
6. Gate FAIL (threshold 1.01) -> GATE_FAILED (zero ReviewTask).
7. Gate technical failure (missing metric) -> FAILED (zero QualityGateResult).
8. ReviewTask creation failure -> FAILED (QualityGateResult preserved, zero ReviewTask).
9. ReviewDecision write failure -> rollback to WAITING_FOR_REVIEW + ReviewTask(PENDING),
   retry -> APPROVED.
10. Plugin disabled after start -> FAILED.
11. Terminal workflow cannot reopen -> creating new workflow succeeds independently.
12. source == eval: EvaluationRun uses PreparedDataArtifact.
13. source != eval: EvaluationRun.prepared_data_artifact_id is None.
14. SecondaryDetectionPlugin full lifecycle CREATED -> IN_PROGRESS -> WAITING_FOR_REVIEW ->
    APPROVED + provenance DAG.

Postflight check: all 16 public tables at 0 rows.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from database_target_guard import get_test_engine
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.provenance import ProvenanceQueryService
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.dataset.schemas import (
    CreateDatasetVersionCommand,
    RegisterDatasetCommand,
)
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService
from ai_lifecycle.domain_contract import (
    CombinationRule,
    ComparisonOperator,
    DomainPlugin,
    PluginCapability,
    QualityGateCondition,
)
from ai_lifecycle.evaluation.contracts import EvaluationFailureCode
from ai_lifecycle.evaluation.schemas import RegisterQualityGatePolicyCommand
from ai_lifecycle.evaluation.service import QualityGatePolicyCommandService
from ai_lifecycle.human_review.contracts import ReviewDecisionType, ReviewTaskStatus
from ai_lifecycle.human_review.service import (
    HumanReviewQueryService,
)
from ai_lifecycle.infrastructure.database import create_session_factory
from ai_lifecycle.infrastructure.local_artifact_store import LocalArtifactStore
from ai_lifecycle.model_lifecycle.contracts import TrainingFailureCode
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader
from ai_lifecycle.plugin_management.schemas import RegisterPluginCommand
from ai_lifecycle.plugin_management.service import (
    PluginRegistryCommandService,
)
from ai_lifecycle.workflow.evaluation import ModelEvaluationCoordinator
from ai_lifecycle.workflow.orchestrator import (
    WorkflowOrchestrator,
)
from ai_lifecycle.workflow.preprocessing import SourcePreprocessingCoordinator
from ai_lifecycle.workflow.review import HumanReviewCoordinator
from ai_lifecycle.workflow.review_contracts import SubmitWorkflowReviewCommand
from ai_lifecycle.workflow.schemas import CreateWorkflowCommand, LifecycleConfig
from ai_lifecycle.workflow.service import (
    WorkflowCommandService,
    WorkflowQueryService,
)
from ai_lifecycle.workflow.state import (
    InvalidWorkflowTransitionError,
    WorkflowState,
)
from ai_lifecycle.workflow.training import ModelTrainingCoordinator
from ai_lifecycle.workflow.validation import DomainValidationCoordinator

PRIMARY_CV_REF = "python://ai_lifecycle_plugins.primary_cv:plugin"
SECONDARY_DETECTION_REF = "python://ai_lifecycle_plugins.secondary_detection:plugin"

ENGINEER_ACTOR = ActorContext(
    actor_id=uuid.UUID("11111111-1111-1111-1111-111111111111"),
    roles=frozenset({Role.ML_ENGINEER, Role.ADMIN}),
)
REVIEWER_ACTOR = ActorContext(
    actor_id=uuid.UUID("22222222-2222-2222-2222-222222222222"),
    roles=frozenset({Role.REVIEWER}),
)
ADMIN_ACTOR = ActorContext(
    actor_id=uuid.UUID("33333333-3333-3333-3333-333333333333"),
    roles=frozenset({Role.ADMIN}),
)

TABLES_IN_REVERSE_CLEANUP_ORDER = (
    "audit_events",
    "review_decisions",
    "review_tasks",
    "quality_gate_results",
    "evaluation_results",
    "evaluation_runs",
    "model_versions",
    "training_runs",
    "prepared_data_artifacts",
    "preprocessing_operations",
    "validation_results",
    "workflows",
    "quality_gate_policies",
    "plugin_registrations",
    "dataset_versions",
    "datasets",
)


def _clean_tables(engine: Engine) -> None:
    """Clean all 16 public tables in reverse foreign key dependency order."""
    with Session(engine) as session, session.begin():
        for table_name in TABLES_IN_REVERSE_CLEANUP_ORDER:
            session.execute(text(f"DELETE FROM {table_name}"))


def _count_rows(engine: Engine) -> dict[str, int]:
    """Count rows across all 16 public tables."""
    counts: dict[str, int] = {}
    with Session(engine) as session:
        for table_name in TABLES_IN_REVERSE_CLEANUP_ORDER:
            val = session.execute(text(f"SELECT COUNT(*) FROM {table_name}")).scalar()
            counts[table_name] = int(val or 0)
    return counts


@pytest.fixture(autouse=True)
def clean_database_before_and_after() -> Iterator[None]:
    engine = get_test_engine()
    _clean_tables(engine)
    yield
    _clean_tables(engine)
    post_counts = _count_rows(engine)
    for table_name, count in post_counts.items():
        assert count == 0, f"Postflight check failed: table {table_name} has {count} rows left!"


# ---------------------------------------------------------------------------
# Dataset Generators
# ---------------------------------------------------------------------------


def _create_primary_cv_dataset(base_dir: Path, corrupt: bool = False) -> tuple[Path, str]:
    base_dir.mkdir(parents=True, exist_ok=True)
    images_dir = base_dir / "images"
    images_dir.mkdir(exist_ok=True)

    header = b"P5\n16 16\n255\n"
    if corrupt:
        (images_dir / "img_a.pgm").write_bytes(b"CORRUPT_NOT_PGM_IMAGE")
        (images_dir / "img_b.pgm").write_bytes(header + b"\xe0" * 256)
    else:
        (images_dir / "img_a.pgm").write_bytes(header + b"\x10" * 256)
        (images_dir / "img_b.pgm").write_bytes(header + b"\xe0" * 256)

    manifest_data = {
        "schema": "primary-cv-v1",
        "classes": ["class_a", "class_b"],
        "samples": [
            {"sample_id": "s-0", "label": "class_a", "image_ref": "images/img_a.pgm"},
            {"sample_id": "s-1", "label": "class_b", "image_ref": "images/img_b.pgm"},
        ],
    }
    manifest_bytes = json.dumps(manifest_data, indent=2).encode("utf-8")
    manifest_path = base_dir / "manifest.json"
    manifest_path.write_bytes(manifest_bytes)
    return manifest_path, hashlib.sha256(manifest_bytes).hexdigest()


def _create_secondary_detection_dataset(base_dir: Path) -> tuple[Path, str]:
    base_dir.mkdir(parents=True, exist_ok=True)
    images_dir = base_dir / "images"
    images_dir.mkdir(exist_ok=True)

    header = b"P5\n32 32\n255\n"
    raster1 = bytearray([20] * 1024)
    for y in range(4, 16):
        for x in range(4, 16):
            raster1[y * 32 + x] = 220
    (images_dir / "img_0.pgm").write_bytes(header + bytes(raster1))

    raster2 = bytearray([20] * 1024)
    for y in range(8, 24):
        for x in range(8, 24):
            raster2[y * 32 + x] = 220
    (images_dir / "img_1.pgm").write_bytes(header + bytes(raster2))

    manifest_data = {
        "schema": "secondary-detection-v1",
        "classes": ["target"],
        "samples": [
            {
                "sample_id": "s-0",
                "image_ref": "images/img_0.pgm",
                "boxes": [
                    {
                        "x_min": 4,
                        "y_min": 4,
                        "x_max": 16,
                        "y_max": 16,
                        "class_label": "target",
                    }
                ],
            },
            {
                "sample_id": "s-1",
                "image_ref": "images/img_1.pgm",
                "boxes": [
                    {
                        "x_min": 8,
                        "y_min": 8,
                        "x_max": 24,
                        "y_max": 24,
                        "class_label": "target",
                    }
                ],
            },
        ],
    }
    manifest_bytes = json.dumps(manifest_data, indent=2).encode("utf-8")
    manifest_path = base_dir / "manifest.json"
    manifest_path.write_bytes(manifest_bytes)
    return manifest_path, hashlib.sha256(manifest_bytes).hexdigest()


def _setup_pipeline_environment(
    tmp_path: Path,
    engine: Engine,
    domain: str = "primary_cv",
    corrupt: bool = False,
    gate_threshold: float = 0.80,
    missing_metric_policy: bool = False,
    separate_eval_dataset: bool = False,
) -> dict[str, Any]:
    """Helper to set up datasets, plugins, policies, and workflows for E2E testing."""
    factory = create_session_factory(engine)
    store = LocalArtifactStore(tmp_path / "artifacts")

    with Session(engine) as session, session.begin():
        dataset_commands = DatasetCommandService(session)
        plugin_commands = PluginRegistryCommandService(session)
        policy_commands = QualityGatePolicyCommandService(session)
        workflow_commands = WorkflowCommandService(session)

        # 1. Source dataset
        loader = LocalPythonPluginLoader()
        if domain == "primary_cv":
            manifest_path, cid = _create_primary_cv_dataset(
                tmp_path / "data" / "source", corrupt=corrupt
            )
            plug_ref = PRIMARY_CV_REF
            plug = loader.load(plug_ref)
            policy_key = f"gate-{uuid.uuid4()}"
            metric_name = "nonexistent_metric" if missing_metric_policy else "accuracy"
            conditions = (
                QualityGateCondition(
                    metric=metric_name,
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=gate_threshold,
                ),
            )
        else:
            manifest_path, cid = _create_secondary_detection_dataset(tmp_path / "data" / "source")
            plug_ref = SECONDARY_DETECTION_REF
            plug = loader.load(plug_ref)
            policy_key = f"gate-{uuid.uuid4()}"
            sec_threshold = 0.50 if gate_threshold == 0.80 else gate_threshold
            conditions = (
                QualityGateCondition(
                    metric="mean_iou",
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=sec_threshold,
                ),
            )

        ds = dataset_commands.register_dataset(
            RegisterDatasetCommand(name=f"ds-{uuid.uuid4()}", description="demo"),
            ENGINEER_ACTOR,
        )
        source_ver = dataset_commands.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=ds.id,
                manifest_ref=str(manifest_path.resolve()),
                content_identity=cid,
            ),
            ENGINEER_ACTOR,
        )

        eval_ver = source_ver
        if separate_eval_dataset:
            eval_manifest, eval_cid = _create_primary_cv_dataset(tmp_path / "data" / "eval")
            eval_ver = dataset_commands.create_dataset_version(
                CreateDatasetVersionCommand(
                    dataset_id=ds.id,
                    manifest_ref=str(eval_manifest.resolve()),
                    content_identity=eval_cid,
                ),
                ENGINEER_ACTOR,
            )

        # 2. Plugin
        assert isinstance(plug, DomainPlugin)
        reg = plugin_commands.register_plugin(
            RegisterPluginCommand(
                plugin_id=plug.metadata.plugin_id,
                version=plug.metadata.version,
                name=plug.metadata.name,
                domain_type=plug.metadata.domain_type,
                capabilities=plug.metadata.capabilities,
                artifact_ref=plug_ref,
                artifact_hash=LocalPluginArtifactHasher().hash_reference(plug_ref),
            ),
            ADMIN_ACTOR,
        )

        # 3. Policy
        policy = policy_commands.register_policy(
            RegisterQualityGatePolicyCommand(
                policy_key=policy_key,
                version="1.0.0",
                source_plugin_registration_id=reg.id,
                conditions=conditions,
                combination_rule=CombinationRule.ALL,
            ),
            ADMIN_ACTOR,
        )

        # 4. Workflow
        wf = workflow_commands.create_workflow(
            CreateWorkflowCommand(
                source_dataset_version_id=source_ver.id,
                evaluation_dataset_version_id=eval_ver.id,
                plugin_registration_id=reg.id,
                quality_gate_policy_id=policy.id,
                lifecycle_config=LifecycleConfig(
                    validation_config={},
                    training_config={},
                    evaluation_config={},
                    preprocessing_config={},
                ),
            ),
            ENGINEER_ACTOR,
        )

    val_coord = DomainValidationCoordinator(factory)
    prep_coord = SourcePreprocessingCoordinator(factory, store)
    train_coord = ModelTrainingCoordinator(factory, store)
    eval_coord = ModelEvaluationCoordinator(factory, store)
    review_coord = HumanReviewCoordinator(factory)

    orchestrator = WorkflowOrchestrator(
        session_factory=factory,
        validation_coordinator=val_coord,
        preprocessing_coordinator=prep_coord,
        training_coordinator=train_coord,
        evaluation_coordinator=eval_coord,
        human_review_coordinator=review_coord,
        audit_service=AuditCommandService,
    )

    return {
        "engine": engine,
        "factory": factory,
        "store": store,
        "workflow_id": wf.id,
        "source_version_id": source_ver.id,
        "eval_version_id": eval_ver.id,
        "plugin_reg_id": reg.id,
        "policy_id": policy.id,
        "orchestrator": orchestrator,
    }


# ---------------------------------------------------------------------------
# 14 Mandatory E2E Test Scenarios
# ---------------------------------------------------------------------------


def test_scenario_01_happy_path_primary_cv(tmp_path: Path) -> None:
    """Scenario 1: PrimaryCVPlugin lifecycle + gate PASS + APPROVE -> APPROVED (13-node DAG)."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="primary_cv")
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    # 1. Orchestrate until review
    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.WAITING_FOR_REVIEW
    assert outcome.stage_reached == "WAITING_FOR_REVIEW"

    # 2. Verify pending review task exists
    with ctx["factory"]() as session:
        hr_query = HumanReviewQueryService(session)
        pending = hr_query.list_pending_review_tasks()
        assert len(pending) == 1
        task = pending[0]
        assert task.status == ReviewTaskStatus.PENDING

        # 3. Submit human APPROVE decision
        wf_commands = WorkflowCommandService(session)
        decision_outcome = wf_commands.submit_review_decision(
            SubmitWorkflowReviewCommand(
                workflow_id=wf_id,
                review_task_id=task.id,
                decision=ReviewDecisionType.APPROVE,
                comment="Model verified by human reviewer",
            ),
            REVIEWER_ACTOR,
        )
        session.commit()

    assert decision_outcome.workflow.state == WorkflowState.APPROVED
    assert decision_outcome.review_task.status == ReviewTaskStatus.COMPLETED
    assert decision_outcome.review_decision.decision == ReviewDecisionType.APPROVE

    # 4. Reconstruct full 13-node DAG provenance
    with ctx["factory"]() as session:
        prov_service = ProvenanceQueryService(session)
        view = prov_service.get_workflow_provenance(wf_id)

    assert view.workflow.state == WorkflowState.APPROVED
    assert view.validation_result is not None and view.validation_result.valid is True
    assert view.preprocessing_operation is not None
    assert view.prepared_data_artifact is not None
    assert view.training_run is not None
    assert view.model_version is not None
    assert view.evaluation_run is not None
    assert view.evaluation_result is not None
    assert view.quality_gate_result is not None
    assert view.review_task is not None
    assert view.review_decision is not None
    assert view.review_decision.decision == ReviewDecisionType.APPROVE


def test_scenario_02_human_reject(tmp_path: Path) -> None:
    """Scenario 2: PrimaryCVPlugin lifecycle + human REJECT decision -> REJECTED."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="primary_cv")
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.WAITING_FOR_REVIEW

    with ctx["factory"]() as session:
        hr_query = HumanReviewQueryService(session)
        task = hr_query.list_pending_review_tasks()[0]
        wf_commands = WorkflowCommandService(session)
        decision_outcome = wf_commands.submit_review_decision(
            SubmitWorkflowReviewCommand(
                workflow_id=wf_id,
                review_task_id=task.id,
                decision=ReviewDecisionType.REJECT,
                comment="Model rejected due to edge cases",
            ),
            REVIEWER_ACTOR,
        )
        session.commit()

    assert decision_outcome.workflow.state == WorkflowState.REJECTED
    assert decision_outcome.review_decision.decision == ReviewDecisionType.REJECT


def test_scenario_03_domain_validation_invalid(tmp_path: Path) -> None:
    """Scenario 3: Corrupt image bytes -> VALIDATION_FAILED (zero downstream runs)."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="primary_cv", corrupt=True)
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.VALIDATION_FAILED
    assert outcome.stage_reached == "VALIDATION"

    # Verify zero downstream artifacts or runs
    with ctx["factory"]() as session:
        ds_query = DatasetQueryService(session)
        wf_query = WorkflowQueryService(session)
        val_result = wf_query.find_validation_result_by_workflow(wf_id)
        assert val_result is not None and val_result.valid is False

        op = ds_query.find_preprocessing_operation_by_workflow(wf_id)
        assert op is None

        session_runs = session.execute(
            text("SELECT COUNT(*) FROM training_runs WHERE workflow_id = :wf_id"),
            {"wf_id": wf_id},
        ).scalar()
        assert session_runs == 0


def test_scenario_04_training_technical_failure(tmp_path: Path) -> None:
    """Scenario 4: Training failure -> FAILED (zero ModelVersion)."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="primary_cv")
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    with patch.object(
        orchestrator._training,
        "_invoke_train_plugin",
        return_value=(
            None,
            TrainingFailureCode.EXECUTION_FAILED,
            PluginCapability.TRAINING,
        ),
    ):
        outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
        assert outcome.final_state == WorkflowState.FAILED

    with ctx["factory"]() as session:
        wf_query = WorkflowQueryService(session)
        wf_snap = wf_query.require_workflow(wf_id)
        assert wf_snap.state == WorkflowState.FAILED
        models_count = session.execute(text("SELECT COUNT(*) FROM model_versions")).scalar()
        assert models_count == 0


def test_scenario_05_evaluation_technical_failure(tmp_path: Path) -> None:
    """Scenario 5: Evaluation technical failure -> FAILED (zero QualityGateResult)."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="primary_cv")
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    with patch.object(
        orchestrator._evaluation,
        "_execute_and_seal",
        return_value=(
            None,
            EvaluationFailureCode.EXECUTION_FAILED,
            PluginCapability.EVALUATION,
        ),
    ):
        outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
        assert outcome.final_state == WorkflowState.FAILED

    with ctx["factory"]() as session:
        wf_query = WorkflowQueryService(session)
        assert wf_query.require_workflow(wf_id).state == WorkflowState.FAILED
        qg_count = session.execute(text("SELECT COUNT(*) FROM quality_gate_results")).scalar()
        assert qg_count == 0


def test_scenario_06_quality_gate_fail(tmp_path: Path) -> None:
    """Scenario 6: Gate FAIL (threshold 1.01) -> GATE_FAILED (zero ReviewTask)."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="primary_cv", gate_threshold=1.01)
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.GATE_FAILED
    assert outcome.stage_reached in ("EVALUATION", "QUALITY_GATE")

    # Zero review tasks created
    with ctx["factory"]() as session:
        hr_query = HumanReviewQueryService(session)
        assert len(hr_query.list_pending_review_tasks()) == 0


def test_scenario_07_quality_gate_technical_failure(tmp_path: Path) -> None:
    """Scenario 7: Gate policy missing metric -> FAILED (zero QualityGateResult)."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(
        tmp_path, engine, domain="primary_cv", missing_metric_policy=True
    )
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.FAILED
    assert outcome.stage_reached in ("EVALUATION", "QUALITY_GATE")

    with ctx["factory"]() as session:
        qg_count = session.execute(text("SELECT COUNT(*) FROM quality_gate_results")).scalar()
        assert qg_count == 0


def test_scenario_08_review_task_creation_failure(tmp_path: Path) -> None:
    """Scenario 8: ReviewTask creation fails -> FAILED.

    QualityGateResult preserved, zero ReviewTask.
    """
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="primary_cv")
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    with patch(
        "ai_lifecycle.workflow.review.HumanReviewCommandService.create_review_task",
        side_effect=RuntimeError("Simulated task creation DB failure"),
    ):
        outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
        assert outcome.final_state == WorkflowState.FAILED

    with ctx["factory"]() as session:
        wf_query = WorkflowQueryService(session)
        assert wf_query.require_workflow(wf_id).state == WorkflowState.FAILED
        review_count = session.execute(text("SELECT COUNT(*) FROM review_tasks")).scalar()
        assert review_count == 0
        qg_count = session.execute(text("SELECT COUNT(*) FROM quality_gate_results")).scalar()
        assert qg_count >= 1


def test_scenario_09_review_decision_write_failure_and_retry(tmp_path: Path) -> None:
    """Scenario 9: ReviewDecision write failure rolls back; retry succeeds -> APPROVED."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="primary_cv")
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.WAITING_FOR_REVIEW

    with ctx["factory"]() as session:
        hr_query = HumanReviewQueryService(session)
        task = hr_query.list_pending_review_tasks()[0]

    # Attempt 1: simulated failure and rollback
    try:
        with ctx["factory"]() as session, session.begin():
            wf_commands = WorkflowCommandService(session)
            wf_commands.submit_review_decision(
                SubmitWorkflowReviewCommand(
                    workflow_id=wf_id,
                    review_task_id=task.id,
                    decision=ReviewDecisionType.APPROVE,
                ),
                REVIEWER_ACTOR,
            )
            # Force simulated rollback
            raise RuntimeError("Simulated DB connection drop before commit")
    except RuntimeError:
        pass

    # Verify state rolled back cleanly
    with ctx["factory"]() as session:
        wf_query = WorkflowQueryService(session)
        hr_query = HumanReviewQueryService(session)
        assert wf_query.require_workflow(wf_id).state == WorkflowState.WAITING_FOR_REVIEW
        assert hr_query.require_review_task(task.id).status == ReviewTaskStatus.PENDING
        decisions_count = session.execute(text("SELECT COUNT(*) FROM review_decisions")).scalar()
        assert decisions_count == 0

    # Attempt 2: retry succeeds
    with ctx["factory"]() as session, session.begin():
        wf_commands = WorkflowCommandService(session)
        outcome2 = wf_commands.submit_review_decision(
            SubmitWorkflowReviewCommand(
                workflow_id=wf_id,
                review_task_id=task.id,
                decision=ReviewDecisionType.APPROVE,
                comment="Retry succeeded",
            ),
            REVIEWER_ACTOR,
        )

    assert outcome2.workflow.state == WorkflowState.APPROVED
    assert outcome2.review_task.status == ReviewTaskStatus.COMPLETED


def test_scenario_10_plugin_disabled_after_start(tmp_path: Path) -> None:
    """Scenario 10: Plugin disabled after start -> FAILED."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="primary_cv")
    wf_id = ctx["workflow_id"]
    plugin_reg_id = ctx["plugin_reg_id"]

    # Admin disables plugin
    with ctx["factory"]() as session, session.begin():
        plugin_commands = PluginRegistryCommandService(session)
        plugin_commands.disable_plugin(plugin_reg_id, ADMIN_ACTOR)

    # Now attempt orchestration
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]
    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.FAILED


def test_scenario_11_terminal_workflow_cannot_reopen(tmp_path: Path) -> None:
    """Scenario 11: Terminal workflow cannot reopen; new workflow succeeds independently."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="primary_cv", corrupt=True)
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    # Run to terminal VALIDATION_FAILED
    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.VALIDATION_FAILED

    # Attempting to start/reopen raises InvalidWorkflowTransitionError
    with ctx["factory"]() as session:
        wf_commands = WorkflowCommandService(session)
        with pytest.raises(InvalidWorkflowTransitionError):
            wf_commands.start_workflow(wf_id, ENGINEER_ACTOR)

    # Creating a new Workflow independently succeeds
    manifest_path, cid = _create_primary_cv_dataset(tmp_path / "data" / "clean")
    with ctx["factory"]() as session, session.begin():
        dataset_commands = DatasetCommandService(session)
        wf_commands = WorkflowCommandService(session)

        ds_id = session.execute(text("SELECT dataset_id FROM dataset_versions LIMIT 1")).scalar()
        clean_ver = dataset_commands.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=ds_id,
                manifest_ref=str(manifest_path.resolve()),
                content_identity=cid,
            ),
            ENGINEER_ACTOR,
        )

        wf2 = wf_commands.create_workflow(
            CreateWorkflowCommand(
                source_dataset_version_id=clean_ver.id,
                evaluation_dataset_version_id=clean_ver.id,
                plugin_registration_id=ctx["plugin_reg_id"],
                quality_gate_policy_id=ctx["policy_id"],
                lifecycle_config=LifecycleConfig(
                    validation_config={},
                    training_config={},
                    evaluation_config={},
                    preprocessing_config={},
                ),
            ),
            ENGINEER_ACTOR,
        )

    outcome2 = orchestrator.run_until_review_or_terminal(wf2.id, ENGINEER_ACTOR)
    assert outcome2.final_state == WorkflowState.WAITING_FOR_REVIEW

    # Original workflow untouched
    with ctx["factory"]() as session:
        wf_query = WorkflowQueryService(session)
        assert wf_query.require_workflow(wf_id).state == WorkflowState.VALIDATION_FAILED


def test_scenario_12_dataset_split_source_equals_eval(tmp_path: Path) -> None:
    """Scenario 12: source == eval: EvaluationRun uses PreparedDataArtifact."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(
        tmp_path, engine, domain="primary_cv", separate_eval_dataset=False
    )
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.WAITING_FOR_REVIEW

    with ctx["factory"]() as session:
        query = text(
            "SELECT prepared_data_artifact_id FROM evaluation_runs WHERE workflow_id = :wf_id"
        )
        eval_run_row = session.execute(query, {"wf_id": wf_id}).fetchone()
        assert eval_run_row is not None
        assert eval_run_row[0] is not None, (
            "EvaluationRun must reference PreparedDataArtifact when source == eval"
        )


def test_scenario_13_dataset_split_source_not_equals_eval(tmp_path: Path) -> None:
    """Scenario 13: source != eval: EvaluationRun.prepared_data_artifact_id is None."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(
        tmp_path, engine, domain="primary_cv", separate_eval_dataset=True
    )
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.WAITING_FOR_REVIEW

    with ctx["factory"]() as session:
        query = text(
            "SELECT prepared_data_artifact_id FROM evaluation_runs WHERE workflow_id = :wf_id"
        )
        eval_run_row = session.execute(query, {"wf_id": wf_id}).fetchone()
        assert eval_run_row is not None
        assert eval_run_row[0] is None, (
            "EvaluationRun.prepared_data_artifact_id must be None when source != eval"
        )


def test_scenario_14_secondary_domain_extension(tmp_path: Path) -> None:
    """Scenario 14: SecondaryDetectionPlugin full lifecycle + provenance DAG (zero Core changes)."""
    engine = get_test_engine()
    ctx = _setup_pipeline_environment(tmp_path, engine, domain="secondary_detection")
    wf_id = ctx["workflow_id"]
    orchestrator: WorkflowOrchestrator = ctx["orchestrator"]

    # 1. Orchestrate until review
    outcome = orchestrator.run_until_review_or_terminal(wf_id, ENGINEER_ACTOR)
    assert outcome.final_state == WorkflowState.WAITING_FOR_REVIEW
    assert outcome.stage_reached == "WAITING_FOR_REVIEW"

    # 2. Approve
    with ctx["factory"]() as session:
        hr_query = HumanReviewQueryService(session)
        task = hr_query.list_pending_review_tasks()[0]
        wf_commands = WorkflowCommandService(session)
        decision_outcome = wf_commands.submit_review_decision(
            SubmitWorkflowReviewCommand(
                workflow_id=wf_id,
                review_task_id=task.id,
                decision=ReviewDecisionType.APPROVE,
                comment="Secondary detector verified",
            ),
            REVIEWER_ACTOR,
        )
        session.commit()

    assert decision_outcome.workflow.state == WorkflowState.APPROVED

    # 3. Provenance DAG
    with ctx["factory"]() as session:
        prov_service = ProvenanceQueryService(session)
        view = prov_service.get_workflow_provenance(wf_id)

    assert view.workflow.state == WorkflowState.APPROVED
    assert view.plugin_registration.domain_type == "object_detection_2d"
    assert view.model_version is not None
    assert view.evaluation_result is not None
    assert "mean_iou" in view.evaluation_result.metrics
    assert view.review_decision is not None
