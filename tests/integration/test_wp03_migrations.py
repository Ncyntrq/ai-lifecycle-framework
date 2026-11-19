"""WP-03 disposable migration verification: parity, downgrade, preservation, and roundtrip.

Ordinary pytest skips this destructive scenario before fixtures/connections.
Runs exclusively on newly created disposable localhost:55432/ai_lifecycle_m2_migration_test.
Never connects to ai_lifecycle or ai_lifecycle_m2_test.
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
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.audit_provenance.schemas import AuditEventType
from ai_lifecycle.dataset.models import (
    Dataset,
    DatasetVersion,
)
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
from ai_lifecycle.model_lifecycle.contracts import TrainingRunStatus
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
PREDECESSOR = "c41d8f20a91b"
NEW_TABLES = {
    "review_tasks",
    "review_decisions",
    "audit_events",
}
OLD_TABLES = {
    "datasets",
    "dataset_versions",
    "plugin_registrations",
    "quality_gate_policies",
    "workflows",
    "validation_results",
    "preprocessing_operations",
    "prepared_data_artifacts",
    "training_runs",
    "model_versions",
    "evaluation_runs",
    "evaluation_results",
    "quality_gate_results",
}
EXPECTED_UNIQUE_COLUMNS: dict[str, str | None] = {
    "review_tasks": "quality_gate_result_id",
    "review_decisions": "review_task_id",
    "audit_events": None,
}
EXPECTED_ENUM_CHECKS: dict[str, tuple[str, tuple[str, ...]] | None] = {
    "review_tasks": ("review_task_status", ("PENDING", "COMPLETED")),
    "review_decisions": ("review_decision_type", ("APPROVE", "REJECT")),
    "audit_events": None,
}

pytestmark = pytest.mark.skipif(
    os.environ.get("AI_LIFECYCLE_WP03_MIGRATION_OPT_IN") != TARGET,
    reason="WP-03 disposable migration requires explicit AI_LIFECYCLE_WP03_MIGRATION_OPT_IN",
)


@dataclass(frozen=True)
class DisposableProof:
    engine: Engine
    oid: int
    owner: int
    container: str
    address: str
    revision_hashes: dict[str, str]

    def check(self, revision: str | None) -> None:
        """Fresh identity/config/chain proof before EVERY migration operation."""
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
        head = script.get_revision(HEAD)
        assert head is not None and head.down_revision == PREDECESSOR
        assert len(list(script.walk_revisions())) == 9
        assert self.revision_hashes == {
            str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in Path("migrations/versions").glob("*.py")
        }
        with self.engine.connect() as c, c.begin():
            c.exec_driver_sql("SET TRANSACTION READ ONLY")
            identity = c.execute(
                text(
                    "SELECT current_database(),host(inet_server_addr()),inet_server_port(),"
                    "d.oid,d.datdba,r.oid,current_setting('server_version_num')::int "
                    "FROM pg_database d,pg_roles r WHERE d.datname=current_database() "
                    "AND r.rolname=current_user"
                )
            ).one()
            assert identity[0] == TARGET
            assert ipaddress.ip_address(identity[1]) == ipaddress.ip_address(self.address)
            assert identity[2] == 5432 and identity[3] == self.oid
            assert identity[4] == identity[5] == self.owner and identity[6] // 10000 == 17
            tables = set(inspect(c).get_table_names())
            if revision is None:
                assert not tables
                assert (
                    c.execute(
                        text(
                            "SELECT count(*) FROM pg_class c "
                            "JOIN pg_namespace n ON n.oid=c.relnamespace "
                            "WHERE n.nspname !~ '^pg_' "
                            "AND n.nspname<>'information_schema'"
                        )
                    ).scalar_one()
                    == 0
                )
            else:
                assert c.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalars().all() == [revision]
                assert tables == OLD_TABLES | {"alembic_version"} | (
                    NEW_TABLES if revision == HEAD else set()
                )

    def migrate(self, current: str | None, destination: str) -> None:
        self.check(current)
        config = Config("alembic.ini")
        if destination == PREDECESSOR:
            assert current == HEAD
            command.downgrade(config, PREDECESSOR)
        else:
            assert destination == HEAD and current in (None, PREDECESSOR)
            command.upgrade(config, HEAD)
        self.check(destination)
        command.current(config)


def snapshot(engine: Engine, tables: set[str]) -> dict[str, Any]:
    """Fresh read-only Session; ALL persisted columns/rows, never cached ORM state."""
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


def parity(proof: DisposableProof) -> None:
    proof.check(HEAD)
    with proof.engine.connect() as c, c.begin():
        c.exec_driver_sql("SET TRANSACTION READ ONLY")
        assert (
            compare_metadata(
                MigrationContext.configure(c, opts={"compare_type": True}), Base.metadata
            )
            == []
        )
    reflected = schema(proof.engine, NEW_TABLES)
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
        expected_unique = EXPECTED_UNIQUE_COLUMNS[name]
        if expected_unique is not None:
            assert [u["column_names"] for u in details["unique"]] == [[expected_unique]]
            assert any(
                idx["unique"] is True and idx["column_names"] == [expected_unique]
                for idx in details["indexes"]
            )
        else:
            assert details["unique"] == []

        expected_check = EXPECTED_ENUM_CHECKS[name]
        if expected_check is None:
            assert details["checks"] == []
        else:
            check_name, values = expected_check
            assert len(details["checks"]) == 1 and details["checks"][0]["name"] == check_name
            assert all(f"'{val}'" in details["checks"][0]["sqltext"] for val in values)

    # Verify audit_events indexes explicitly
    audit_indexes = reflected["audit_events"]["indexes"]
    index_names = {idx["name"]: idx for idx in audit_indexes}
    assert "ix_audit_events_target_type_target_id" in index_names
    assert index_names["ix_audit_events_target_type_target_id"]["column_names"] == [
        "target_type",
        "target_id",
    ]
    assert "ix_audit_events_occurred_at" in index_names
    assert index_names["ix_audit_events_occurred_at"]["column_names"] == ["occurred_at"]

    command.check(Config("alembic.ini"))


def seed_history(engine: Engine) -> dict[str, uuid.UUID]:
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
            "training_run",
            "model_version",
            "evaluation_run",
            "evaluation_result",
            "quality_gate_result",
        )
    }
    now = datetime.now(UTC)
    metadata = {"wp_03": str(ids["dataset"]), "nested": [1, {"flag": True, "null": None}]}
    config = LifecycleConfig(
        validation_config={"strict": True},
        training_config={"epochs": 2},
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
                name=f"wp03-mig-{ids['dataset']}",
                description="owned historical sentinel",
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
                    manifest_ref=f"synthetic://wp03/{key}",
                    content_identity="sha256:" + str(version) * 64,
                    created_by=ids["actor"],
                    metadata_=metadata,
                )
            )
        session.add(
            PluginRegistration(
                id=ids["plugin"],
                plugin_id=f"wp03-mig-{ids['plugin']}",
                version="1.0.0",
                name="owned migration sentinel",
                domain_type="migration-fixture",
                capabilities=["VALIDATION", "PREPROCESSING", "TRAINING", "EVALUATION"],
                artifact_ref="synthetic://wp03/plugin",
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
                policy_key=f"wp03-mig-{ids['policy']}",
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
                violations=() if valid else ("synthetic domain-invalid input",),
                warnings=("migration sentinel",),
                summary=f"{label} historical evidence",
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
                metadata={"purpose": "WP-03 predecessor sentinel"},
            )
        )
        prep_service.mark_preprocessing_running(
            MarkPreprocessingRunningCommand(preprocessing_operation_id=operation.id)
        )
        completion = prep_service.complete_preprocessing(
            CompletePreprocessingCommand(
                preprocessing_operation_id=operation.id,
                prepared_data_ref=PublishedPreparedDataDescriptor(
                    artifact_ref=(
                        f"local://prepared/{ids['valid_workflow']}/"
                        f"{operation.id}/{uuid.uuid4()}/artifact.bin"
                    ),
                    artifact_hash="sha256:" + "b" * 64,
                    metadata={"sentinel": True},
                ),
                completion=PreprocessingCompletionEnvelope(
                    schema_version=1,
                    preprocessing_summary="predecessor prepared sentinel",
                    applied_config={"normalize": True},
                    output_metadata={"sentinel": True},
                ),
            )
        )
        ids["preprocessing_operation"] = operation.id
        ids["prepared_data_artifact"] = completion.prepared_data_artifact.id

        session.add(
            TrainingRun(
                id=ids["training_run"],
                workflow_id=ids["valid_workflow"],
                source_dataset_version_id=ids["source"],
                prepared_data_artifact_id=ids["prepared_data_artifact"],
                plugin_registration_id=ids["plugin"],
                training_config={"epochs": 2},
                status=TrainingRunStatus.SUCCEEDED,
                started_at=now,
                completed_at=now,
                error_info=None,
                metadata_={"sentinel": True},
            )
        )
        session.flush()
        session.add(
            ModelVersion(
                id=ids["model_version"],
                training_run_id=ids["training_run"],
                model_artifact_ref=(
                    f"local://models/{ids['valid_workflow']}/"
                    f"{ids['training_run']}/{uuid.uuid4()}/model.bin"
                ),
                model_artifact_hash="sha256:" + "c" * 64,
                metadata_={"sentinel": True},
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
                metadata_={"sentinel": True},
            )
        )
        session.flush()
        session.add(
            EvaluationResult(
                id=ids["evaluation_result"],
                evaluation_run_id=ids["evaluation_run"],
                metrics={"accuracy": 0.95},
                summary="synthetic evaluation result",
                artifact_refs=[],
                metadata_={"sentinel": True},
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
                        "observed_value": 0.95,
                        "passed": True,
                    }
                ],
                metadata_={"sentinel": True},
            )
        )
    return ids


def test_wp03_disposable_migration_parity_preservation_roundtrip() -> None:
    validate_test_target(migration=True)
    get_settings.cache_clear()
    engine = create_test_engine(migration=True, poolclass=NullPool, connect_args={"timeout": 15})
    proof = DisposableProof(
        engine,
        int(os.environ["AI_LIFECYCLE_M2_DATABASE_OID"]),
        int(os.environ["AI_LIFECYCLE_M2_OWNER_OID"]),
        os.environ["AI_LIFECYCLE_M2_CONTAINER_ID"],
        os.environ["AI_LIFECYCLE_M2_SERVER_ADDRESS"],
        {
            str(p): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in Path("migrations/versions").glob("*.py")
        },
    )
    try:
        # Phase A: genuinely empty base -> d83e5a17c402 parity.
        proof.migrate(None, HEAD)
        parity(proof)
        assert all(not rows for rows in snapshot(engine, OLD_TABLES | NEW_TABLES).values())
        print("WP03_MIGRATION_PHASE_A_PASS", flush=True)

        # Phase B: downgrade d83e5a17c402 -> c41d8f20a91b and seed all 13 predecessor tables.
        proof.migrate(HEAD, PREDECESSOR)
        old_schema = schema(engine, OLD_TABLES)
        ids = seed_history(engine)
        baseline = snapshot(engine, OLD_TABLES)
        counts = {name: len(rows) for name, rows in baseline.items()}
        assert counts == {
            "datasets": 1,
            "dataset_versions": 2,
            "plugin_registrations": 1,
            "quality_gate_policies": 1,
            "workflows": 2,
            "validation_results": 2,
            "preprocessing_operations": 1,
            "prepared_data_artifacts": 1,
            "training_runs": 1,
            "model_versions": 1,
            "evaluation_runs": 1,
            "evaluation_results": 1,
            "quality_gate_results": 1,
        }
        assert {row["valid"] for row in baseline["validation_results"]} == {True, False}
        print("WP03_MIGRATION_PHASE_B_PASS", flush=True)

        # Phase C: upgrade c41d8f20a91b -> d83e5a17c402 and verify 100% historical preservation.
        proof.migrate(PREDECESSOR, HEAD)
        parity(proof)
        assert schema(engine, OLD_TABLES) == old_schema
        assert snapshot(engine, OLD_TABLES) == baseline
        assert all(not rows for rows in snapshot(engine, NEW_TABLES).values())
        print("WP03_MIGRATION_PHASE_C_PASS", flush=True)

        # Phase D: synthetic 3-table roundtrip + uniqueness/FK check + rollback preservation.
        now = datetime.now(UTC)
        review_task_id = uuid.uuid4()
        review_decision_id = uuid.uuid4()
        audit_event_id = uuid.uuid4()

        with Session(engine) as session, session.begin():
            session.add(
                ReviewTask(
                    id=review_task_id,
                    quality_gate_result_id=ids["quality_gate_result"],
                    status=ReviewTaskStatus.COMPLETED,
                    created_at=now,
                    completed_at=now,
                    metadata_={"synthetic": True},
                )
            )
            session.flush()
            session.add(
                ReviewDecision(
                    id=review_decision_id,
                    review_task_id=review_task_id,
                    decision=ReviewDecisionType.APPROVE,
                    reviewer_id=ids["actor"],
                    decided_at=now,
                    comment="Synthetic review approval for migration verification.",
                    metadata_={"synthetic": True},
                )
            )
            session.flush()
            session.add(
                AuditEvent(
                    id=audit_event_id,
                    event_type=AuditEventType.REVIEW_DECISION_RECORDED.value,
                    actor_id=ids["actor"],
                    occurred_at=now,
                    target_type="review_decision",
                    target_id=review_decision_id,
                    details={"decision": "APPROVE"},
                    metadata_={"synthetic": True},
                )
            )

        # Verify RESTRICT FK prevents deleting referenced QualityGateResult while ReviewTask exists.
        with pytest.raises((IntegrityError, ProgrammingError)) as fk_exc1:
            with Session(engine) as bad_session, bad_session.begin():
                bad_session.execute(
                    text("DELETE FROM quality_gate_results WHERE id = :id"),
                    {"id": ids["quality_gate_result"]},
                )
        assert "23503" in str(fk_exc1.value)

        # Verify RESTRICT FK prevents deleting referenced ReviewTask while ReviewDecision exists.
        with pytest.raises((IntegrityError, ProgrammingError)) as fk_exc2:
            with Session(engine) as bad_session, bad_session.begin():
                bad_session.execute(
                    text("DELETE FROM review_tasks WHERE id = :id"),
                    {"id": review_task_id},
                )
        assert "23503" in str(fk_exc2.value)

        new_evidence = snapshot(engine, NEW_TABLES)
        assert all(len(rows) == 1 for rows in new_evidence.values())

        proof.migrate(HEAD, PREDECESSOR)
        assert schema(engine, OLD_TABLES) == old_schema
        assert snapshot(engine, OLD_TABLES) == baseline

        proof.migrate(PREDECESSOR, HEAD)
        parity(proof)
        assert schema(engine, OLD_TABLES) == old_schema
        assert snapshot(engine, OLD_TABLES) == baseline
        assert all(not rows for rows in snapshot(engine, NEW_TABLES).values())
        print("WP03_MIGRATION_PHASE_D_PASS", flush=True)
        print(
            "WP03_MIGRATION_EVIDENCE "
            + json.dumps(
                {
                    "phases": {p: "PASS" for p in "ABCD"},
                    "target": TARGET,
                    "oid": proof.oid,
                    "owner_oid": proof.owner,
                    "final_revision": HEAD,
                    "predecessor_revision": PREDECESSOR,
                    "historical_counts": counts,
                    "new_tables_verified": sorted(NEW_TABLES),
                    "new_rows_after_reupgrade": 0,
                    "baseline_sha256": hashlib.sha256(
                        json.dumps(baseline, sort_keys=True).encode()
                    ).hexdigest(),
                },
                sort_keys=True,
            ),
            flush=True,
        )
    finally:
        engine.dispose()
