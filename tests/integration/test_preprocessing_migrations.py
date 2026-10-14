"""M2-007 ONLY: explicit opt-in, newly owned disposable DB, no bootstrap/cleanup.

Ordinary pytest skips this destructive scenario before fixtures/connections.
The authorized operator must separately establish absence/creation, record OID,
owner and Docker identity, and supply those process-local proofs. Never run on
either ai_lifecycle or ai_lifecycle_m2_test. No downgrade below the predecessor.
Synthetic descriptors establish DB behavior only, never D1 byte publication.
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
from sqlalchemy import Engine, inspect, select, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from database_target_guard import (
    configured_test_target,
    create_test_engine,
    validate_test_target,
)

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
from ai_lifecycle.evaluation.models import QualityGatePolicy, QualityGatePolicyStatus
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.infrastructure.database import Base
from ai_lifecycle.plugin_management.models import (
    PluginRegistration,
    PluginStatus,
    PluginValidationStatus,
)
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle.workflow.schemas import LifecycleConfig, ValidationResultSnapshot
from ai_lifecycle.workflow.state import WorkflowState

TARGET = "ai_lifecycle_m2_migration_test"
HEAD = "b62f4e9a730c"
PREDECESSOR = "e72a9c418b06"
NEW_TABLES = {"preprocessing_operations", "prepared_data_artifacts"}
OLD_TABLES = {
    "datasets",
    "dataset_versions",
    "plugin_registrations",
    "quality_gate_policies",
    "workflows",
    "validation_results",
}
pytestmark = pytest.mark.skipif(
    os.environ.get("AI_LIFECYCLE_M2_MIGRATION_OPT_IN") != TARGET,
    reason="M2-007 destructive scenario requires explicit new-disposable-target opt-in",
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
        """Fresh identity/config/chain proof before EVERY migration, including drops."""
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
        assert len(list(script.walk_revisions())) == 7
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
            assert current == HEAD  # The ONLY permitted downgrade, never base.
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
    # UUIDs and aware timestamp ISO strings are stable persisted identities.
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
        expected_unique = (
            "workflow_id" if name == "preprocessing_operations" else "preprocessing_operation_id"
        )
        assert [u["column_names"] for u in details["unique"]] == [[expected_unique]]
        # PostgreSQL's implicit unique backing indexes appear as duplicates_constraint.
        assert len(details["indexes"]) == 1
        assert details["indexes"][0]["unique"] is True
        assert details["indexes"][0]["column_names"] == [expected_unique]
        assert details["indexes"][0]["duplicates_constraint"] == details["unique"][0]["name"]
    checks = reflected["preprocessing_operations"]["checks"]
    assert len(checks) == 1 and checks[0]["name"] == "preprocessing_status"
    assert all(
        f"'{status}'" in checks[0]["sqltext"]
        for status in ("CREATED", "RUNNING", "SUCCEEDED", "FAILED")
    )
    assert reflected["prepared_data_artifacts"]["checks"] == []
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
        )
    }
    now = datetime.now(UTC)
    metadata = {"m2_007": str(ids["dataset"]), "nested": [1, {"flag": True, "null": None}]}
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
                name=f"m2-007-{ids['dataset']}",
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
                    manifest_ref=f"synthetic://m2-007/{key}",
                    content_identity="sha256:" + str(version) * 64,
                    created_by=ids["actor"],
                    metadata_=metadata,
                )
            )
        session.add(
            PluginRegistration(
                id=ids["plugin"],
                plugin_id=f"m2-007-{ids['plugin']}",
                version="1.0.0",
                name="owned migration sentinel",
                domain_type="migration-fixture",
                capabilities=["VALIDATION", "PREPROCESSING", "TRAINING", "EVALUATION"],
                artifact_ref="synthetic://m2-007/plugin",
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
                policy_key=f"m2-007-{ids['policy']}",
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
    return ids


def test_disposable_migration_parity_preservation_roundtrip() -> None:
    # No shared db_session/get_engine fixture, creation, DROP DATABASE or cleanup.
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
        proof.migrate(None, HEAD)  # A: genuinely empty base, single reviewed head.
        parity(proof)
        assert all(not rows for rows in snapshot(engine, OLD_TABLES | NEW_TABLES).values())
        print("M2-007_PHASE_A_PASS", flush=True)

        proof.migrate(HEAD, PREDECESSOR)  # B: ONLY new tables removed.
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
        }
        assert {row["valid"] for row in baseline["validation_results"]} == {True, False}
        print("M2-007_SENTINELS " + json.dumps(baseline, sort_keys=True), flush=True)
        print("M2-007_PHASE_B_PASS", flush=True)

        proof.migrate(PREDECESSOR, HEAD)  # C: compare every persisted field.
        parity(proof)
        assert schema(engine, OLD_TABLES) == old_schema
        assert snapshot(engine, OLD_TABLES) == baseline
        assert all(not rows for rows in snapshot(engine, NEW_TABLES).values())
        print("M2-007_PHASE_C_PASS", flush=True)

        # D: synthetic DB evidence ONLY; no plugin/files/real publication claim.
        with Session(engine) as session, session.begin():
            service = DatasetCommandService(session)
            operation = service.create_preprocessing_operation(
                CreatePreprocessingOperationCommand(
                    workflow_id=ids["valid_workflow"],
                    source_dataset_version_id=ids["source"],
                    plugin_registration_id=ids["plugin"],
                    preprocessing_config={"normalize": True},
                    metadata={"purpose": "M2-007 synthetic DB proof"},
                )
            )
            service.mark_preprocessing_running(
                MarkPreprocessingRunningCommand(preprocessing_operation_id=operation.id)
            )
            completion = service.complete_preprocessing(
                CompletePreprocessingCommand(
                    preprocessing_operation_id=operation.id,
                    prepared_data_ref=PublishedPreparedDataDescriptor(
                        artifact_ref=f"local://prepared/{ids['valid_workflow']}/{operation.id}/{uuid.uuid4()}/artifact.bin",
                        artifact_hash="sha256:" + "b" * 64,
                        metadata={"synthetic": True},
                    ),
                    completion=PreprocessingCompletionEnvelope(
                        schema_version=1,
                        preprocessing_summary="synthetic persistence only",
                        applied_config={"normalize": True},
                        output_metadata={"synthetic": True},
                    ),
                )
            )
            synthetic_ids = [str(operation.id), str(completion.prepared_data_artifact.id)]
        new_evidence = snapshot(engine, NEW_TABLES)
        assert all(len(rows) == 1 for rows in new_evidence.values())
        print("M2-007_INTENTIONAL_LOSS " + json.dumps(new_evidence, sort_keys=True), flush=True)
        proof.migrate(HEAD, PREDECESSOR)
        assert schema(engine, OLD_TABLES) == old_schema
        assert snapshot(engine, OLD_TABLES) == baseline
        proof.migrate(PREDECESSOR, HEAD)
        parity(proof)
        assert schema(engine, OLD_TABLES) == old_schema
        assert snapshot(engine, OLD_TABLES) == baseline
        assert all(not rows for rows in snapshot(engine, NEW_TABLES).values())
        print("M2-007_PHASE_D_PASS", flush=True)
        print(
            "M2-007_EVIDENCE "
            + json.dumps(
                {
                    "phases": {p: "PASS" for p in "ABCD"},
                    "target": TARGET,
                    "oid": proof.oid,
                    "owner_oid": proof.owner,
                    "final_revision": HEAD,
                    "historical_counts": counts,
                    "all_rows_owned": True,
                    "synthetic_lost_ids": synthetic_ids,
                    "new_rows_after_reupgrade": 0,
                    "baseline_sha256": hashlib.sha256(
                        json.dumps(baseline, sort_keys=True).encode()
                    ).hexdigest(),
                    "protected_connections": 0,
                    "cleanup": "PENDING operator conditional gate",
                },
                sort_keys=True,
            ),
            flush=True,
        )
    finally:
        engine.dispose()
