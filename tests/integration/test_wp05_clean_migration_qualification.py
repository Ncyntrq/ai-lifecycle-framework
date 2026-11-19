"""WP-05 Clean Migration Qualification & Multi-Stage Historical Preservation.

Phase A: Empty disposable database upgrades base -> d83e5a17c402 cleanly with
compare_metadata == [], alembic check PASS, and all 16 tables reflected.

Phase B: Multi-stage historical preservation across the entire Alembic chain:
- Downgrades d83e5a17c402 -> b62f4e9a730c (Checkpoint 4.2B / M2 baseline).
- Seeds predecessor rows in all 8 baseline tables; verifies snapshot & counts.
- Upgrades b62f4e9a730c -> c41d8f20a91b (WP-02); verifies 100% preservation of
  8 baseline tables, seeds WP-02 rows in 5 new tables, verifies snapshot of 13 tables.
- Upgrades c41d8f20a91b -> d83e5a17c402 (WP-03); verifies 100% preservation of
  all 13 prior tables, seeds WP-03 rows in 3 new tables.
- Reconstructs full 13-node lifecycle provenance DAG via public ProvenanceQueryService.

Target: localhost:55432/ai_lifecycle_m2_migration_test (strictly isolated).
"""

import hashlib
import ipaddress
import json
import os
import subprocess
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from database_target_guard import (
    configured_test_target,
    create_test_engine,
    validate_test_target,
)
from sqlalchemy import Engine, inspect, select, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.audit_provenance.provenance import ProvenanceQueryService
from ai_lifecycle.audit_provenance.schemas import AuditEventType
from ai_lifecycle.audit_provenance.service import AuditQueryService
from ai_lifecycle.dataset.models import Dataset, DatasetVersion
from ai_lifecycle.dataset.preprocessing_contracts import (
    CompletePreprocessingCommand,
    CreatePreprocessingOperationCommand,
    MarkPreprocessingRunningCommand,
    PreprocessingCompletionEnvelope,
    PublishedPreparedDataDescriptor,
)
from ai_lifecycle.dataset.service import DatasetCommandService
from ai_lifecycle.domain_contract import CombinationRule, ComparisonOperator, QualityGateCondition
from ai_lifecycle.evaluation.contracts import EvaluationRunStatus, QualityGateDecision
from ai_lifecycle.evaluation.models import (
    EvaluationResult,
    EvaluationRun,
    QualityGatePolicy,
    QualityGatePolicyStatus,
    QualityGateResult,
)
from ai_lifecycle.human_review.contracts import ReviewDecisionType, ReviewTaskStatus
from ai_lifecycle.human_review.models import ReviewDecision, ReviewTask
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.infrastructure.database import Base
from ai_lifecycle.model_lifecycle.contracts import (
    ProducedModelArtifactEvidence,
    TrainingCompletionEnvelope,
    TrainingRunStatus,
)
from ai_lifecycle.model_lifecycle.models import ModelVersion, TrainingRun
from ai_lifecycle.plugin_management.models import (
    PluginRegistration,
    PluginStatus,
    PluginValidationStatus,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.schemas import LifecycleConfig, ValidationResultSnapshot
from ai_lifecycle.workflow.state import WorkflowState

TARGET = "ai_lifecycle_m2_migration_test"
HEAD = "d83e5a17c402"
WP02_REVISION = "c41d8f20a91b"
M2_BASELINE_REVISION = "b62f4e9a730c"

M2_TABLES: set[str] = {
    "datasets",
    "dataset_versions",
    "plugin_registrations",
    "quality_gate_policies",
    "workflows",
    "validation_results",
    "preprocessing_operations",
    "prepared_data_artifacts",
}

WP02_TABLES: set[str] = {
    "training_runs",
    "model_versions",
    "evaluation_runs",
    "evaluation_results",
    "quality_gate_results",
}

WP03_TABLES: set[str] = {
    "review_tasks",
    "review_decisions",
    "audit_events",
}

ALL_16_TABLES: set[str] = M2_TABLES | WP02_TABLES | WP03_TABLES

pytestmark = pytest.mark.skipif(
    os.environ.get("AI_LIFECYCLE_WP05_MIGRATION_OPT_IN") != TARGET,
    reason="WP-05 clean migration qualification requires AI_LIFECYCLE_WP05_MIGRATION_OPT_IN",
)


@dataclass(frozen=True)
class DisposableProof:
    engine: Engine
    oid: int
    owner: int
    container: str
    address: str
    revision_hashes: dict[str, str]

    def check(self, expected_revision: str | None) -> None:
        """Verify identity, docker container, chain and revision before every step."""
        configured_test_target(migration=True)
        raw = json.loads(
            subprocess.check_output(
                ["docker", "inspect", "ai-lifecycle-framework-db-1"], stderr=subprocess.DEVNULL
            )
        )[0]
        assert raw["Id"] == self.container
        assert raw["Config"]["Image"] == "postgres:17-alpine"
        assert raw["Config"]["Labels"]["com.docker.compose.project"] == "ai-lifecycle-framework"
        assert raw["Config"]["Labels"]["com.docker.compose.service"] == "db"
        assert raw["State"]["Running"] and raw["State"]["Health"]["Status"] == "healthy"
        ports = raw["NetworkSettings"]["Ports"]
        assert set(ports) == {"5432/tcp"}
        assert ports["5432/tcp"]
        assert all(p["HostPort"] == "55432" for p in ports["5432/tcp"])
        networks = raw["NetworkSettings"]["Networks"]
        assert set(networks) == {"ai-lifecycle-framework_default"}
        assert ipaddress.ip_address(
            networks["ai-lifecycle-framework_default"]["IPAddress"]
        ) == ipaddress.ip_address(self.address)

        script = ScriptDirectory.from_config(Config("alembic.ini"))
        assert script.get_heads() == [HEAD]
        assert len(list(script.walk_revisions())) == 9
        assert self.revision_hashes == {
            str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in Path("migrations/versions").glob("*.py")
        }

        with self.engine.connect() as c, c.begin():
            c.exec_driver_sql("SET TRANSACTION READ ONLY")
            identity = c.execute(
                text(
                    "SELECT current_database(), host(inet_server_addr()), inet_server_port(),"
                    "d.oid, d.datdba, r.oid, current_setting('server_version_num')::int "
                    "FROM pg_database d, pg_roles r WHERE d.datname=current_database() "
                    "AND r.rolname=current_user"
                )
            ).one()
            assert identity[0] == TARGET
            assert ipaddress.ip_address(identity[1]) == ipaddress.ip_address(self.address)
            assert identity[2] == 5432
            if self.oid != 0:
                assert identity[3] == self.oid
            if self.owner != 0:
                assert identity[4] == identity[5] == self.owner
            assert identity[6] // 10000 == 17

            tables = set(inspect(c).get_table_names())
            if expected_revision is None:
                assert not tables
            elif expected_revision == M2_BASELINE_REVISION:
                assert c.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalars().all() == [M2_BASELINE_REVISION]
                assert tables == M2_TABLES | {"alembic_version"}
            elif expected_revision == WP02_REVISION:
                assert c.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalars().all() == [WP02_REVISION]
                assert tables == M2_TABLES | WP02_TABLES | {"alembic_version"}
            elif expected_revision == HEAD:
                assert c.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalars().all() == [HEAD]
                assert tables == ALL_16_TABLES | {"alembic_version"}

    def migrate(self, current: str | None, destination: str) -> None:
        self.check(current)
        config = Config("alembic.ini")
        if destination == M2_BASELINE_REVISION:
            command.downgrade(config, M2_BASELINE_REVISION)
        elif destination == WP02_REVISION:
            command.upgrade(config, WP02_REVISION)
        elif destination == HEAD:
            command.upgrade(config, HEAD)
        else:
            raise ValueError(f"Unsupported destination: {destination}")
        self.check(destination)
        command.current(config)


def snapshot(engine: Engine, tables: set[str]) -> dict[str, Any]:
    """Fresh read-only Session; extracts all persisted rows/columns."""
    with Session(engine) as session, session.begin():
        session.execute(text("SET TRANSACTION READ ONLY"))
        rows = {
            name: [
                dict(row)
                for row in session.execute(
                    select(Base.metadata.tables[name]).order_by(Base.metadata.tables[name].c.id)
                ).mappings()
            ]
            for name in sorted(tables)
        }
    return cast(
        dict[str, Any],
        json.loads(
            json.dumps(
                rows,
                default=lambda value: (
                    value.isoformat() if isinstance(value, datetime) else str(value)
                ),
                sort_keys=True,
            )
        ),
    )


def schema(engine: Engine, tables: set[str]) -> dict[str, Any]:
    with engine.connect() as c, c.begin():
        c.exec_driver_sql("SET TRANSACTION READ ONLY")
        inspector = inspect(c)
        return {
            name: {
                "columns": [
                    {**col, "type": str(col["type"])} for col in inspector.get_columns(name)
                ],
                "pk": inspector.get_pk_constraint(name),
                "fk": inspector.get_foreign_keys(name),
                "unique": inspector.get_unique_constraints(name),
                "checks": inspector.get_check_constraints(name),
                "indexes": inspector.get_indexes(name),
            }
            for name in sorted(tables)
        }


def verify_16_tables_reflection(engine: Engine) -> None:
    """Verify all 16 tables match SQLAlchemy Base.metadata reflection."""
    reflected = schema(engine, ALL_16_TABLES)
    for name, details in reflected.items():
        model = Base.metadata.tables[name]
        assert details["pk"]["constrained_columns"] == ["id"]
        assert {c["name"]: c["nullable"] for c in details["columns"]} == {
            c.name: c.nullable for c in model.columns
        }
        assert {c["name"] for c in details["columns"] if c["type"] == "JSONB"} == {
            c.name for c in model.columns if str(c.type) == "JSONB"
        }
        assert {
            (
                tuple(f["constrained_columns"]),
                f["referred_table"],
                tuple(f["referred_columns"]),
                f["options"].get("ondelete"),
            )
            for f in details["fk"]
        } == {
            ((f.parent.name,), f.column.table.name, (f.column.name,), "RESTRICT")
            for f in model.foreign_keys
        }


def seed_m2_baseline(engine: Engine) -> dict[str, uuid.UUID]:
    ids = {
        key: uuid.uuid4()
        for key in (
            "dataset",
            "source",
            "evaluation",
            "plugin",
            "policy",
            "valid_workflow",
            "invalid_workflow",
            "valid_result",
            "invalid_result",
            "actor",
        )
    }
    now = datetime.now(UTC)
    metadata = {"wp_05": str(ids["dataset"]), "qualification": True}
    config = LifecycleConfig(
        validation_config={"strict": True},
        training_config={"epochs": 5},
        evaluation_config={"split": "holdout"},
        preprocessing_config={"normalize": True},
    ).model_dump(mode="json")
    condition = QualityGateCondition(
        metric="accuracy", operator=ComparisonOperator.GREATER_THAN_OR_EQUAL, threshold=0.9
    )

    with Session(engine) as session, session.begin():
        session.add(
            Dataset(
                id=ids["dataset"],
                name=f"wp05-qual-{ids['dataset']}",
                description="Clean migration qualification dataset sentinel",
                created_by=ids["actor"],
                metadata_=metadata,
            )
        )
        session.flush()

        for version, key in enumerate(("source", "evaluation"), 1):
            session.add(
                DatasetVersion(
                    id=ids[key],
                    dataset_id=ids["dataset"],
                    version=version,
                    manifest_ref=f"synthetic://wp05/{key}",
                    content_identity="sha256:" + str(version) * 64,
                    created_by=ids["actor"],
                    metadata_=metadata,
                )
            )

        session.add(
            PluginRegistration(
                id=ids["plugin"],
                plugin_id=f"wp05-plugin-{ids['plugin']}",
                version="1.0.0",
                name="Qualification Plugin Sentinel",
                domain_type="qualification-fixture",
                capabilities=["VALIDATION", "PREPROCESSING", "TRAINING", "EVALUATION"],
                artifact_ref="synthetic://wp05/plugin",
                artifact_hash="sha256:" + "a" * 64,
                registration_metadata=metadata,
                validation_status=PluginValidationStatus.VALID,
                status=PluginStatus.ACTIVE,
                registered_by=ids["actor"],
            )
        )
        session.flush()

        session.add(
            QualityGatePolicy(
                id=ids["policy"],
                policy_key=f"wp05-policy-{ids['policy']}",
                version="1.0.0",
                source_plugin_registration_id=ids["plugin"],
                conditions=[condition.model_dump(mode="json")],
                combination_rule=CombinationRule.ALL,
                status=QualityGatePolicyStatus.ACTIVE,
                created_by=ids["actor"],
                metadata_=metadata,
            )
        )
        session.flush()

        for label, valid in (("valid", True), ("invalid", False)):
            session.add(
                Workflow(
                    id=ids[f"{label}_workflow"],
                    source_dataset_version_id=ids["source"],
                    evaluation_dataset_version_id=ids["evaluation"],
                    plugin_registration_id=ids["plugin"],
                    quality_gate_policy_id=ids["policy"],
                    lifecycle_config=config,
                    initiated_by=ids["actor"],
                    state=WorkflowState.IN_PROGRESS if valid else WorkflowState.VALIDATION_FAILED,
                    started_at=now,
                    completed_at=None if valid else now,
                    failure_reason=None,
                    metadata_=metadata,
                )
            )
            session.flush()

            evidence = ValidationResultSnapshot(
                id=ids[f"{label}_result"],
                workflow_id=ids[f"{label}_workflow"],
                valid=valid,
                violations=() if valid else ("synthetic qualification violation",),
                warnings=(),
                summary=f"{label} qualification evidence",
                created_at=now,
                metadata=metadata,
            )
            session.add(
                ValidationResult(
                    id=evidence.id,
                    workflow_id=evidence.workflow_id,
                    valid=evidence.valid,
                    violations=list(evidence.violations),
                    warnings=list(evidence.warnings),
                    summary=evidence.summary,
                    created_at=evidence.created_at,
                    metadata_=metadata,
                )
            )
        session.flush()

        prep_service = DatasetCommandService(session)
        operation = prep_service.create_preprocessing_operation(
            CreatePreprocessingOperationCommand(
                workflow_id=ids["valid_workflow"],
                source_dataset_version_id=ids["source"],
                plugin_registration_id=ids["plugin"],
                preprocessing_config={"normalize": True},
                metadata={"purpose": "WP-05 qualification sentinel"},
            )
        )
        prep_service.mark_preprocessing_running(
            MarkPreprocessingRunningCommand(preprocessing_operation_id=operation.id)
        )
        prep_publication_id = uuid.uuid4()
        completion = prep_service.complete_preprocessing(
            CompletePreprocessingCommand(
                preprocessing_operation_id=operation.id,
                prepared_data_ref=PublishedPreparedDataDescriptor(
                    artifact_ref=(
                        f"local://prepared/{ids['valid_workflow']}/"
                        f"{operation.id}/{prep_publication_id}/artifact.bin"
                    ),
                    artifact_hash="sha256:" + "b" * 64,
                    metadata={"sentinel": True},
                ),
                completion=PreprocessingCompletionEnvelope(
                    schema_version=1,
                    preprocessing_summary="qualification prepared sentinel",
                    applied_config={"normalize": True},
                    output_metadata={"sentinel": True},
                ),
            )
        )
        ids["preprocessing_operation"] = operation.id
        ids["prepared_data_artifact"] = completion.prepared_data_artifact.id

    return ids


def seed_wp02_entities(engine: Engine, ids: dict[str, uuid.UUID]) -> None:
    now = datetime.now(UTC)
    ids["training_run"] = uuid.uuid4()
    ids["model_version"] = uuid.uuid4()
    ids["evaluation_run"] = uuid.uuid4()
    ids["evaluation_result"] = uuid.uuid4()
    ids["quality_gate_result"] = uuid.uuid4()

    model_artifact_id = uuid.uuid4()
    model_artifact_ref = (
        f"local://models/{ids['valid_workflow']}/"
        f"{ids['training_run']}/{model_artifact_id}/model.bin"
    )
    model_artifact_hash = "sha256:" + "c" * 64

    completion = TrainingCompletionEnvelope(
        schema_version=1,
        training_summary="qualification training succeeded",
        training_metrics={"accuracy": 0.96},
        output_metadata={"epochs": 5},
        produced_model_artifact=ProducedModelArtifactEvidence(
            artifact_ref=model_artifact_ref,
            artifact_hash=model_artifact_hash,
            metadata={"qualification": True},
        ),
    )

    with Session(engine) as session, session.begin():
        session.add(
            TrainingRun(
                id=ids["training_run"],
                workflow_id=ids["valid_workflow"],
                source_dataset_version_id=ids["source"],
                prepared_data_artifact_id=ids["prepared_data_artifact"],
                plugin_registration_id=ids["plugin"],
                training_config={"epochs": 5},
                status=TrainingRunStatus.SUCCEEDED,
                started_at=now,
                completed_at=now,
                error_info=None,
                metadata_={
                    "qualification": True,
                    "completion": completion.model_dump(mode="json"),
                },
            )
        )
        session.flush()

        session.add(
            ModelVersion(
                id=ids["model_version"],
                training_run_id=ids["training_run"],
                model_artifact_ref=model_artifact_ref,
                model_artifact_hash=model_artifact_hash,
                metadata_={"qualification": True},
            )
        )
        session.flush()

        session.add(
            EvaluationRun(
                id=ids["evaluation_run"],
                workflow_id=ids["valid_workflow"],
                model_version_id=ids["model_version"],
                evaluation_dataset_version_id=ids["evaluation"],
                prepared_data_artifact_id=None,
                plugin_registration_id=ids["plugin"],
                evaluation_config={"split": "holdout"},
                status=EvaluationRunStatus.SUCCEEDED,
                started_at=now,
                completed_at=now,
                error_info=None,
                metadata_={"qualification": True},
            )
        )
        session.flush()

        session.add(
            EvaluationResult(
                id=ids["evaluation_result"],
                evaluation_run_id=ids["evaluation_run"],
                metrics={"accuracy": 0.96},
                summary="qualification evaluation result",
                artifact_refs=[],
                metadata_={"qualification": True},
            )
        )
        session.flush()

        session.add(
            QualityGateResult(
                id=ids["quality_gate_result"],
                evaluation_result_id=ids["evaluation_result"],
                quality_gate_policy_id=ids["policy"],
                decision=QualityGateDecision.PASS,
                evaluated_conditions=[
                    {
                        "metric": "accuracy",
                        "operator": "GREATER_THAN_OR_EQUAL",
                        "threshold": 0.9,
                        "observed_value": 0.96,
                        "passed": True,
                    }
                ],
                metadata_={"qualification": True},
            )
        )


def seed_wp03_entities(engine: Engine, ids: dict[str, uuid.UUID]) -> None:
    now = datetime.now(UTC)
    ids["review_task"] = uuid.uuid4()
    ids["review_decision"] = uuid.uuid4()
    ids["audit_event"] = uuid.uuid4()

    with Session(engine) as session, session.begin():
        session.add(
            ReviewTask(
                id=ids["review_task"],
                quality_gate_result_id=ids["quality_gate_result"],
                status=ReviewTaskStatus.COMPLETED,
                created_at=now,
                completed_at=now,
                metadata_={"qualification": True},
            )
        )
        session.flush()

        session.add(
            ReviewDecision(
                id=ids["review_decision"],
                review_task_id=ids["review_task"],
                decision=ReviewDecisionType.APPROVE,
                reviewer_id=ids["actor"],
                decided_at=now,
                comment="WP-05 qualification review approval.",
                metadata_={"qualification": True},
            )
        )
        session.flush()

        session.add(
            AuditEvent(
                id=ids["audit_event"],
                event_type=AuditEventType.REVIEW_DECISION_RECORDED.value,
                actor_id=ids["actor"],
                occurred_at=now,
                target_type="review_decision",
                target_id=ids["review_decision"],
                details={"decision": "APPROVE"},
                metadata_={"qualification": True},
            )
        )


def test_wp05_clean_migration_and_historical_preservation_qualification() -> None:
    validate_test_target(migration=True)
    get_settings.cache_clear()
    engine = create_test_engine(migration=True, poolclass=NullPool, connect_args={"timeout": 15})

    raw_inspect = json.loads(
        subprocess.check_output(
            ["docker", "inspect", "ai-lifecycle-framework-db-1"], stderr=subprocess.DEVNULL
        )
    )[0]
    container_id = raw_inspect["Id"]
    server_addr = raw_inspect["NetworkSettings"]["Networks"]["ai-lifecycle-framework_default"][
        "IPAddress"
    ]

    with engine.connect() as c, c.begin():
        db_oid, owner_oid = c.execute(
            text("SELECT d.oid, d.datdba FROM pg_database d WHERE d.datname = current_database()")
        ).one()

    proof = DisposableProof(
        engine=engine,
        oid=db_oid,
        owner=owner_oid,
        container=container_id,
        address=server_addr,
        revision_hashes={
            str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in Path("migrations/versions").glob("*.py")
        },
    )

    try:
        # =========================================================================
        # Phase A: Empty DB base -> head (d83e5a17c402) clean qualification
        # =========================================================================
        proof.migrate(None, HEAD)

        with engine.connect() as c, c.begin():
            c.exec_driver_sql("SET TRANSACTION READ ONLY")
            assert (
                compare_metadata(
                    MigrationContext.configure(c, opts={"compare_type": True}),
                    Base.metadata,
                )
                == []
            )

        verify_16_tables_reflection(engine)
        command.check(Config("alembic.ini"))

        empty_counts = {name: len(rows) for name, rows in snapshot(engine, ALL_16_TABLES).items()}
        assert all(count == 0 for count in empty_counts.values())
        print("WP05_MIGRATION_PHASE_A_PASS", flush=True)

        # =========================================================================
        # Phase B: Multi-Stage Historical Preservation
        # =========================================================================
        # Step 1: Downgrade to b62f4e9a730c (Checkpoint 4.2B / M2 baseline)
        proof.migrate(HEAD, M2_BASELINE_REVISION)
        schema_m2 = schema(engine, M2_TABLES)
        ids = seed_m2_baseline(engine)
        baseline_m2 = snapshot(engine, M2_TABLES)
        counts_m2 = {name: len(rows) for name, rows in baseline_m2.items()}
        assert counts_m2 == {
            "datasets": 1,
            "dataset_versions": 2,
            "plugin_registrations": 1,
            "quality_gate_policies": 1,
            "workflows": 2,
            "validation_results": 2,
            "preprocessing_operations": 1,
            "prepared_data_artifacts": 1,
        }
        print("WP05_MIGRATION_PHASE_B_STEP1_DOWNGRADE_SEED_M2_PASS", flush=True)

        # Step 2: Upgrade to c41d8f20a91b (WP-02: +5 tables) & verify preservation
        proof.migrate(M2_BASELINE_REVISION, WP02_REVISION)
        assert schema(engine, M2_TABLES) == schema_m2
        assert snapshot(engine, M2_TABLES) == baseline_m2
        assert all(not rows for rows in snapshot(engine, WP02_TABLES).values())

        seed_wp02_entities(engine, ids)
        baseline_wp02 = snapshot(engine, M2_TABLES | WP02_TABLES)
        counts_wp02 = {name: len(rows) for name, rows in baseline_wp02.items()}
        assert counts_wp02["training_runs"] == 1
        assert counts_wp02["model_versions"] == 1
        assert counts_wp02["evaluation_runs"] == 1
        assert counts_wp02["evaluation_results"] == 1
        assert counts_wp02["quality_gate_results"] == 1
        print("WP05_MIGRATION_PHASE_B_STEP2_UPGRADE_SEED_WP02_PASS", flush=True)

        # Step 3: Upgrade to d83e5a17c402 (WP-03 / Head: +3 tables) & verify preservation
        proof.migrate(WP02_REVISION, HEAD)
        with engine.connect() as c, c.begin():
            c.exec_driver_sql("SET TRANSACTION READ ONLY")
            assert (
                compare_metadata(
                    MigrationContext.configure(c, opts={"compare_type": True}),
                    Base.metadata,
                )
                == []
            )
        command.check(Config("alembic.ini"))

        assert schema(engine, M2_TABLES) == schema_m2
        assert snapshot(engine, M2_TABLES | WP02_TABLES) == baseline_wp02
        assert all(not rows for rows in snapshot(engine, WP03_TABLES).values())

        seed_wp03_entities(engine, ids)
        counts_wp03 = {name: len(rows) for name, rows in snapshot(engine, WP03_TABLES).items()}
        assert counts_wp03 == {
            "review_tasks": 1,
            "review_decisions": 1,
            "audit_events": 1,
        }
        print("WP05_MIGRATION_PHASE_B_STEP3_UPGRADE_SEED_WP03_PASS", flush=True)

        # Step 4: Full 13-Node Lifecycle Provenance DAG Reconstruction
        with Session(engine) as session, session.begin():
            session.execute(text("SET TRANSACTION READ ONLY"))
            provenance_service = ProvenanceQueryService(session)

            wf_dag = provenance_service.get_workflow_provenance(ids["valid_workflow"])
            assert wf_dag.workflow.id == ids["valid_workflow"]
            assert wf_dag.source_dataset_version.id == ids["source"]
            assert wf_dag.evaluation_dataset_version.id == ids["evaluation"]
            assert wf_dag.plugin_registration.id == ids["plugin"]
            assert wf_dag.quality_gate_policy.id == ids["policy"]
            assert (
                wf_dag.validation_result is not None
                and wf_dag.validation_result.id == ids["valid_result"]
            )
            assert (
                wf_dag.preprocessing_operation is not None
                and wf_dag.preprocessing_operation.id == ids["preprocessing_operation"]
            )
            assert (
                wf_dag.prepared_data_artifact is not None
                and wf_dag.prepared_data_artifact.id == ids["prepared_data_artifact"]
            )
            assert wf_dag.training_run is not None and wf_dag.training_run.id == ids["training_run"]
            assert (
                wf_dag.model_version is not None and wf_dag.model_version.id == ids["model_version"]
            )
            assert (
                wf_dag.evaluation_run is not None
                and wf_dag.evaluation_run.id == ids["evaluation_run"]
            )
            assert (
                wf_dag.evaluation_result is not None
                and wf_dag.evaluation_result.id == ids["evaluation_result"]
            )
            assert (
                wf_dag.quality_gate_result is not None
                and wf_dag.quality_gate_result.id == ids["quality_gate_result"]
            )
            assert wf_dag.review_task is not None and wf_dag.review_task.id == ids["review_task"]
            assert (
                wf_dag.review_decision is not None
                and wf_dag.review_decision.id == ids["review_decision"]
            )

            mv_dag = provenance_service.get_model_provenance(ids["model_version"])
            assert mv_dag.model_version.id == ids["model_version"]
            assert mv_dag.training_run.id == ids["training_run"]
            assert mv_dag.workflow.id == ids["valid_workflow"]
            assert mv_dag.quality_gate_result is not None
            assert mv_dag.review_decision is not None

            rd_dag = provenance_service.get_review_decision_provenance(ids["review_decision"])
            assert rd_dag.review_decision.id == ids["review_decision"]
            assert rd_dag.review_task.id == ids["review_task"]
            assert rd_dag.workflow.id == ids["valid_workflow"]

            audit_service = AuditQueryService(session)
            events = audit_service.list_events_by_target("review_decision", ids["review_decision"])
            assert len(events) == 1
            assert events[0].id == ids["audit_event"]

        print("WP05_MIGRATION_PHASE_B_STEP4_DAG_RECONSTRUCTION_PASS", flush=True)

        # Output final evidence payload
        evidence_payload = {
            "phases": {
                "Phase_A_empty_db_parity": "PASS",
                "Phase_B_step1_m2_baseline": "PASS",
                "Phase_B_step2_wp02_preservation": "PASS",
                "Phase_B_step3_wp03_preservation": "PASS",
                "Phase_B_step4_dag_reconstruction": "PASS",
            },
            "target": TARGET,
            "head_revision": HEAD,
            "total_tables_qualified": len(ALL_16_TABLES),
            "table_names": sorted(ALL_16_TABLES),
            "final_counts": {
                **counts_wp02,
                **counts_wp03,
            },
            "dag_nodes_verified": 15,
            "baseline_m2_sha256": hashlib.sha256(
                json.dumps(baseline_m2, sort_keys=True).encode()
            ).hexdigest(),
            "baseline_wp02_sha256": hashlib.sha256(
                json.dumps(baseline_wp02, sort_keys=True).encode()
            ).hexdigest(),
        }
        print(
            "WP05_MIGRATION_QUALIFICATION_EVIDENCE " + json.dumps(evidence_payload, sort_keys=True),
            flush=True,
        )
        print("WP05_MIGRATION_QUALIFICATION_PASS", flush=True)

    finally:
        engine.dispose()
