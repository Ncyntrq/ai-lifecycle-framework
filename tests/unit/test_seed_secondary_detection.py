"""Offline unit tests for deterministic W2-B seeding in ``seed_secondary_detection()``."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

import pytest
from sqlalchemy.orm import Session

import ai_lifecycle.cli.seed as seed_mod
from ai_lifecycle.common.authorization import ActorContext
from ai_lifecycle.dataset.schemas import (
    CreateDatasetVersionCommand,
    DatasetSnapshot,
    DatasetVersionSnapshot,
    RegisterDatasetCommand,
)
from ai_lifecycle.domain_contract import ComparisonOperator, QualityGateCondition
from ai_lifecycle.evaluation import (
    QualityGatePolicyDisabledError,
    QualityGatePolicySnapshot,
    QualityGatePolicyStatus,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.infrastructure.local_artifact_store import LocalArtifactStore
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot, RegisterPluginCommand
from ai_lifecycle.workflow.schemas import CreateWorkflowCommand, WorkflowSnapshot
from ai_lifecycle.workflow.state import WorkflowState


@dataclass
class InMemorySeedDB:
    datasets: dict[uuid.UUID, DatasetSnapshot] = field(default_factory=dict)
    dataset_versions: dict[uuid.UUID, DatasetVersionSnapshot] = field(default_factory=dict)
    registrations: dict[uuid.UUID, PluginRegistrationSnapshot] = field(default_factory=dict)
    policies: dict[uuid.UUID, QualityGatePolicySnapshot] = field(default_factory=dict)
    workflows: dict[uuid.UUID, WorkflowSnapshot] = field(default_factory=dict)


class DummySession:
    def flush(self) -> None:
        return None


def _install_seed_fakes(monkeypatch: pytest.MonkeyPatch, db: InMemorySeedDB) -> None:
    class FakeDatasetCommandService:
        def __init__(self, _session: Session) -> None:
            pass

        def register_dataset(
            self, command: RegisterDatasetCommand, actor: ActorContext
        ) -> DatasetSnapshot:
            snap = DatasetSnapshot(
                id=uuid.uuid4(),
                name=command.name,
                description=command.description,
                created_at=datetime.now(UTC),
                created_by=actor.actor_id,
                metadata=dict(command.metadata),
            )
            db.datasets[snap.id] = snap
            return snap

        def create_dataset_version(
            self, command: CreateDatasetVersionCommand, actor: ActorContext
        ) -> DatasetVersionSnapshot:
            existing = [
                v for v in db.dataset_versions.values() if v.dataset_id == command.dataset_id
            ]
            snap = DatasetVersionSnapshot(
                id=uuid.uuid4(),
                dataset_id=command.dataset_id,
                version=len(existing) + 1,
                manifest_ref=command.manifest_ref,
                content_identity=command.content_identity,
                created_at=datetime.now(UTC),
                created_by=actor.actor_id,
                metadata=dict(command.metadata),
            )
            db.dataset_versions[snap.id] = snap
            return snap

    class FakeDatasetQueryService:
        def __init__(self, _session: Session) -> None:
            pass

        def find_dataset_by_name(self, name: str) -> DatasetSnapshot | None:
            for ds in db.datasets.values():
                if ds.name == name:
                    return ds
            return None

        def find_dataset_version_by_content(
            self,
            dataset_id: uuid.UUID,
            manifest_ref: str,
            content_identity: str,
        ) -> DatasetVersionSnapshot | None:
            for ver in db.dataset_versions.values():
                if (
                    ver.dataset_id == dataset_id
                    and ver.manifest_ref == manifest_ref
                    and ver.content_identity == content_identity
                ):
                    return ver
            return None

    class FakePluginRegistryQueryService:
        def __init__(self, _session: Session) -> None:
            pass

        def find_exact(self, plugin_id: str, version: str) -> PluginRegistrationSnapshot | None:
            for reg in db.registrations.values():
                if reg.plugin_id == plugin_id and reg.version == version:
                    return reg
            return None

    class FakePluginRegistryCommandService:
        def __init__(self, _session: Session) -> None:
            pass

        def register_plugin(
            self, command: RegisterPluginCommand, actor: ActorContext
        ) -> PluginRegistrationSnapshot:
            for existing in db.registrations.values():
                if existing.plugin_id == command.plugin_id and existing.version == command.version:
                    raise ValueError(
                        f"Duplicate plugin registration ({command.plugin_id}, {command.version})"
                    )
            snap = PluginRegistrationSnapshot(
                id=uuid.uuid4(),
                plugin_id=command.plugin_id,
                version=command.version,
                name=command.name,
                domain_type=command.domain_type,
                capabilities=command.capabilities,
                artifact_ref=command.artifact_ref,
                artifact_hash=command.artifact_hash,
                registration_metadata=dict(command.registration_metadata),
                validation_status=PluginValidationStatus.VALID,
                status=PluginStatus.ACTIVE,
                registered_at=datetime.now(UTC),
                registered_by=actor.actor_id,
            )
            db.registrations[snap.id] = snap
            return snap

    class FakeQualityGatePolicyQueryService:
        def __init__(self, _session: Session) -> None:
            pass

        def find_exact(self, policy_key: str, version: str) -> QualityGatePolicySnapshot | None:
            for pol in db.policies.values():
                if pol.policy_key == policy_key and pol.version == version:
                    return pol
            return None

        def require_active_policy(self, policy_id: uuid.UUID) -> QualityGatePolicySnapshot:
            pol = db.policies.get(policy_id)
            if pol is None:
                raise KeyError(policy_id)
            if pol.status is not QualityGatePolicyStatus.ACTIVE:
                raise QualityGatePolicyDisabledError(policy_id)
            return pol

    class FakeQualityGatePolicyCommandService:
        def __init__(self, _session: Session) -> None:
            pass

        def register_policy(
            self, command: RegisterQualityGatePolicyCommand, actor: ActorContext
        ) -> QualityGatePolicySnapshot:
            for existing in db.policies.values():
                if (
                    existing.policy_key == command.policy_key
                    and existing.version == command.version
                ):
                    raise ValueError(f"Duplicate policy ({command.policy_key}, {command.version})")
            snap = QualityGatePolicySnapshot(
                id=uuid.uuid4(),
                policy_key=command.policy_key,
                version=command.version,
                source_plugin_registration_id=command.source_plugin_registration_id,
                conditions=command.conditions,
                combination_rule=command.combination_rule,
                status=QualityGatePolicyStatus.ACTIVE,
                created_at=datetime.now(UTC),
                created_by=actor.actor_id,
                metadata=dict(command.metadata),
            )
            db.policies[snap.id] = snap
            return snap

    class FakeWorkflowCommandService:
        def __init__(self, _session: Session) -> None:
            pass

        def create_workflow(
            self, command: CreateWorkflowCommand, actor: ActorContext
        ) -> WorkflowSnapshot:
            now = datetime.now(UTC)
            snap = WorkflowSnapshot(
                id=uuid.uuid4(),
                source_dataset_version_id=command.source_dataset_version_id,
                evaluation_dataset_version_id=command.evaluation_dataset_version_id,
                plugin_registration_id=command.plugin_registration_id,
                quality_gate_policy_id=command.quality_gate_policy_id,
                lifecycle_config=command.lifecycle_config.model_dump(mode="json"),
                initiated_by=actor.actor_id,
                state=WorkflowState.CREATED,
                created_at=now,
                started_at=None,
                completed_at=None,
                failure_reason=None,
                metadata=dict(command.metadata),
            )
            db.workflows[snap.id] = snap
            return snap

    class FakeWorkflowQueryService:
        def __init__(self, _session: Session) -> None:
            pass

        def find_created_matching(
            self,
            *,
            source_dataset_version_id: uuid.UUID,
            evaluation_dataset_version_id: uuid.UUID,
            plugin_registration_id: uuid.UUID,
            quality_gate_policy_id: uuid.UUID,
            initiated_by: uuid.UUID,
        ) -> WorkflowSnapshot | None:
            for wf in db.workflows.values():
                if (
                    wf.state is WorkflowState.CREATED
                    and wf.source_dataset_version_id == source_dataset_version_id
                    and wf.evaluation_dataset_version_id == evaluation_dataset_version_id
                    and wf.plugin_registration_id == plugin_registration_id
                    and wf.quality_gate_policy_id == quality_gate_policy_id
                    and wf.initiated_by == initiated_by
                ):
                    return wf
            return None

    monkeypatch.setattr(seed_mod, "DatasetCommandService", FakeDatasetCommandService)
    monkeypatch.setattr(seed_mod, "DatasetQueryService", FakeDatasetQueryService)
    monkeypatch.setattr(seed_mod, "PluginRegistryQueryService", FakePluginRegistryQueryService)
    monkeypatch.setattr(seed_mod, "PluginRegistryCommandService", FakePluginRegistryCommandService)
    monkeypatch.setattr(
        seed_mod, "QualityGatePolicyQueryService", FakeQualityGatePolicyQueryService
    )
    monkeypatch.setattr(
        seed_mod, "QualityGatePolicyCommandService", FakeQualityGatePolicyCommandService
    )
    monkeypatch.setattr(seed_mod, "WorkflowCommandService", FakeWorkflowCommandService)
    monkeypatch.setattr(seed_mod, "WorkflowQueryService", FakeWorkflowQueryService)


def _seed_legacy_100_rows(
    db: InMemorySeedDB,
    *,
    status_100: PluginStatus = PluginStatus.ACTIVE,
    policy_status_100: QualityGatePolicyStatus = QualityGatePolicyStatus.ACTIVE,
) -> tuple[PluginRegistrationSnapshot, QualityGatePolicySnapshot, WorkflowSnapshot]:
    from ai_lifecycle_plugins.secondary_detection import plugin as plugin_100

    now = datetime.now(UTC)
    actor_id = seed_mod.DEFAULT_SEEDED_ACTOR.actor_id
    hash_100 = LocalPluginArtifactHasher().hash_reference(seed_mod.SECONDARY_DETECTION_V1_0_0_REF)
    spec_100 = plugin_100.get_policy()

    reg_100 = PluginRegistrationSnapshot(
        id=uuid.uuid4(),
        plugin_id=plugin_100.metadata.plugin_id,
        version="1.0.0",
        name=plugin_100.metadata.name,
        domain_type=plugin_100.metadata.domain_type,
        capabilities=plugin_100.metadata.capabilities,
        artifact_ref=seed_mod.SECONDARY_DETECTION_V1_0_0_REF,
        artifact_hash=hash_100,
        registration_metadata={"author": "historical"},
        validation_status=PluginValidationStatus.VALID,
        status=status_100,
        registered_at=now,
        registered_by=actor_id,
    )
    pol_100 = QualityGatePolicySnapshot(
        id=uuid.uuid4(),
        policy_key=spec_100.policy_id,
        version="1.0.0",
        source_plugin_registration_id=reg_100.id,
        conditions=spec_100.conditions,
        combination_rule=spec_100.combination_rule,
        status=policy_status_100,
        created_at=now,
        created_by=actor_id,
        metadata={"default": True},
    )
    wf_100 = WorkflowSnapshot.model_validate(
        {
            "id": uuid.uuid4(),
            "source_dataset_version_id": uuid.uuid4(),
            "evaluation_dataset_version_id": uuid.uuid4(),
            "plugin_registration_id": reg_100.id,
            "quality_gate_policy_id": pol_100.id,
            "lifecycle_config": {
                "validation_config": {},
                "training_config": {},
                "evaluation_config": {},
                "preprocessing_config": {},
            },
            "initiated_by": actor_id,
            "state": "CREATED",
            "created_at": now,
            "started_at": None,
            "completed_at": None,
            "failure_reason": None,
            "metadata": {"pinned": "1.0.0"},
        }
    )
    db.registrations[reg_100.id] = reg_100
    db.policies[pol_100.id] = pol_100
    db.workflows[wf_100.id] = wf_100
    return reg_100, pol_100, wf_100


def _seed_legacy_101_rows(
    db: InMemorySeedDB,
    *,
    status_101: PluginStatus = PluginStatus.ACTIVE,
    policy_status_101: QualityGatePolicyStatus = QualityGatePolicyStatus.ACTIVE,
) -> tuple[PluginRegistrationSnapshot, QualityGatePolicySnapshot, WorkflowSnapshot]:
    from ai_lifecycle_plugins.secondary_detection_v1_0_1 import plugin as plugin_101

    now = datetime.now(UTC)
    actor_id = seed_mod.DEFAULT_SEEDED_ACTOR.actor_id
    hash_101 = LocalPluginArtifactHasher().hash_reference(seed_mod.SECONDARY_DETECTION_V1_0_1_REF)
    spec_101 = plugin_101.get_policy()

    reg_101 = PluginRegistrationSnapshot(
        id=uuid.uuid4(),
        plugin_id=plugin_101.metadata.plugin_id,
        version="1.0.1",
        name=plugin_101.metadata.name,
        domain_type=plugin_101.metadata.domain_type,
        capabilities=plugin_101.metadata.capabilities,
        artifact_ref=seed_mod.SECONDARY_DETECTION_V1_0_1_REF,
        artifact_hash=hash_101,
        registration_metadata={"author": "historical-w1b"},
        validation_status=PluginValidationStatus.VALID,
        status=status_101,
        registered_at=now,
        registered_by=actor_id,
    )
    pol_101 = QualityGatePolicySnapshot(
        id=uuid.uuid4(),
        policy_key=spec_101.policy_id,
        version="1.0.1",
        source_plugin_registration_id=reg_101.id,
        conditions=spec_101.conditions,
        combination_rule=spec_101.combination_rule,
        status=policy_status_101,
        created_at=now,
        created_by=actor_id,
        metadata={"default": True, "plugin_version": "1.0.1"},
    )
    wf_101 = WorkflowSnapshot.model_validate(
        {
            "id": uuid.uuid4(),
            "source_dataset_version_id": uuid.uuid4(),
            "evaluation_dataset_version_id": uuid.uuid4(),
            "plugin_registration_id": reg_101.id,
            "quality_gate_policy_id": pol_101.id,
            "lifecycle_config": {
                "validation_config": {},
                "training_config": {},
                "evaluation_config": {},
                "preprocessing_config": {},
            },
            "initiated_by": actor_id,
            "state": "CREATED",
            "created_at": now,
            "started_at": None,
            "completed_at": None,
            "failure_reason": None,
            "metadata": {"pinned": "1.0.1"},
        }
    )
    db.registrations[reg_101.id] = reg_101
    db.policies[pol_101.id] = pol_101
    db.workflows[wf_101.id] = wf_101
    return reg_101, pol_101, wf_101


def test_seed_secondary_detection_fresh_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db = InMemorySeedDB()
    _install_seed_fakes(monkeypatch, db)
    store = LocalArtifactStore(tmp_path / "artifacts")

    out = seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)

    reg_id = uuid.UUID(out["plugin_registration_id"])
    pol_id = uuid.UUID(out["quality_gate_policy_id"])
    wf_id = uuid.UUID(out["workflow_id"])

    reg = db.registrations[reg_id]
    pol = db.policies[pol_id]
    wf = db.workflows[wf_id]

    assert reg.plugin_id == "secondary-bbox-detector"
    assert reg.version == "1.0.2"
    assert reg.artifact_ref == seed_mod.SECONDARY_DETECTION_REF
    assert reg.artifact_hash == LocalPluginArtifactHasher().hash_reference(
        seed_mod.SECONDARY_DETECTION_REF
    )
    assert pol.policy_key == "secondary-detection-default-gate"
    assert pol.version == "1.0.2"
    assert pol.source_plugin_registration_id == reg.id
    assert pol.status is QualityGatePolicyStatus.ACTIVE
    assert wf.plugin_registration_id == reg.id
    assert wf.quality_gate_policy_id == pol.id


def test_seed_secondary_detection_with_existing_active_100_and_101_preserves_legacy(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = InMemorySeedDB()
    reg_100, pol_100, wf_100 = _seed_legacy_100_rows(db)
    reg_101, pol_101, wf_101 = _seed_legacy_101_rows(db)
    _install_seed_fakes(monkeypatch, db)
    store = LocalArtifactStore(tmp_path / "artifacts")

    out = seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)

    reg_102 = db.registrations[uuid.UUID(out["plugin_registration_id"])]
    pol_102 = db.policies[uuid.UUID(out["quality_gate_policy_id"])]
    wf_102 = db.workflows[uuid.UUID(out["workflow_id"])]

    assert reg_102.id not in (reg_100.id, reg_101.id)
    assert reg_102.version == "1.0.2"
    assert pol_102.id not in (pol_100.id, pol_101.id)
    assert pol_102.version == "1.0.2"
    assert pol_102.source_plugin_registration_id == reg_102.id
    assert wf_102.plugin_registration_id == reg_102.id
    assert wf_102.quality_gate_policy_id == pol_102.id

    # Historical 1.0.0 and 1.0.1 rows & workflows remain untouched
    assert db.registrations[reg_100.id] == reg_100
    assert db.policies[pol_100.id] == pol_100
    assert db.workflows[wf_100.id] == wf_100
    assert db.registrations[reg_101.id] == reg_101
    assert db.policies[pol_101.id] == pol_101
    assert db.workflows[wf_101.id] == wf_101


def test_seed_secondary_detection_with_existing_disabled_100_and_101(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = InMemorySeedDB()
    reg_100, pol_100, wf_100 = _seed_legacy_100_rows(
        db,
        status_100=PluginStatus.DISABLED,
        policy_status_100=QualityGatePolicyStatus.DISABLED,
    )
    reg_101, pol_101, wf_101 = _seed_legacy_101_rows(
        db,
        status_101=PluginStatus.DISABLED,
        policy_status_101=QualityGatePolicyStatus.DISABLED,
    )
    _install_seed_fakes(monkeypatch, db)
    store = LocalArtifactStore(tmp_path / "artifacts")

    out = seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)
    reg_102 = db.registrations[uuid.UUID(out["plugin_registration_id"])]
    pol_102 = db.policies[uuid.UUID(out["quality_gate_policy_id"])]

    assert reg_102.version == "1.0.2"
    assert reg_102.status is PluginStatus.ACTIVE
    assert pol_102.version == "1.0.2"
    assert pol_102.status is QualityGatePolicyStatus.ACTIVE
    assert pol_102.source_plugin_registration_id == reg_102.id
    assert db.registrations[reg_100.id] == reg_100
    assert db.policies[pol_100.id] == pol_100
    assert db.workflows[wf_100.id] == wf_100
    assert db.registrations[reg_101.id] == reg_101
    assert db.policies[pol_101.id] == pol_101
    assert db.workflows[wf_101.id] == wf_101


def test_seed_secondary_detection_idempotent_rerun(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = InMemorySeedDB()
    _install_seed_fakes(monkeypatch, db)
    store = LocalArtifactStore(tmp_path / "artifacts")

    first = seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)
    second = seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)

    assert second["dataset_id"] == first["dataset_id"]
    assert second["dataset_version_id"] == first["dataset_version_id"]
    assert second["plugin_registration_id"] == first["plugin_registration_id"]
    assert second["quality_gate_policy_id"] == first["quality_gate_policy_id"]
    assert second["workflow_id"] == first["workflow_id"]
    assert len(db.datasets) == 1
    assert len(db.dataset_versions) == 1
    assert len(db.registrations) == 1
    assert len(db.policies) == 1
    assert len(db.workflows) == 1

    # Opt-in create_new_workflow=True creates a fresh CREATED workflow while reusing catalog rows.
    third = seed_mod.seed_secondary_detection(
        cast(Session, DummySession()), store, create_new_workflow=True
    )
    assert third["dataset_id"] == first["dataset_id"]
    assert third["dataset_version_id"] == first["dataset_version_id"]
    assert third["workflow_id"] != first["workflow_id"]
    assert len(db.workflows) == 2

    # When all matching workflows are non-CREATED, default rerun creates a new CREATED workflow.
    for wf_id, wf_snap in list(db.workflows.items()):
        db.workflows[wf_id] = wf_snap.model_copy(update={"state": WorkflowState.APPROVED})
    fourth = seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)
    assert fourth["workflow_id"] not in (first["workflow_id"], third["workflow_id"])
    assert len(db.workflows) == 3


def test_seed_secondary_detection_fails_closed_when_102_policy_disabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db = InMemorySeedDB()
    _install_seed_fakes(monkeypatch, db)
    store = LocalArtifactStore(tmp_path / "artifacts")

    first = seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)
    pol_id = uuid.UUID(first["quality_gate_policy_id"])
    db.policies[pol_id] = db.policies[pol_id].model_copy(
        update={"status": QualityGatePolicyStatus.DISABLED}
    )

    with pytest.raises(QualityGatePolicyDisabledError):
        seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)
    assert len(db.workflows) == 1


@pytest.mark.parametrize(
    "drift_kind",
    [
        "reg_disabled",
        "reg_hash_drift",
        "reg_ref_drift",
        "policy_source_drift",
        "policy_conditions_drift",
        "policy_rule_drift",
    ],
)
def test_seed_secondary_detection_fails_closed_on_102_drift(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, drift_kind: str
) -> None:
    db = InMemorySeedDB()
    _install_seed_fakes(monkeypatch, db)
    store = LocalArtifactStore(tmp_path / "artifacts")

    first = seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)
    reg_id = uuid.UUID(first["plugin_registration_id"])
    pol_id = uuid.UUID(first["quality_gate_policy_id"])

    if drift_kind == "reg_disabled":
        db.registrations[reg_id] = db.registrations[reg_id].model_copy(
            update={"status": PluginStatus.DISABLED}
        )
    elif drift_kind == "reg_hash_drift":
        db.registrations[reg_id] = db.registrations[reg_id].model_copy(
            update={"artifact_hash": "sha256:" + "f" * 64}
        )
    elif drift_kind == "reg_ref_drift":
        db.registrations[reg_id] = db.registrations[reg_id].model_copy(
            update={"artifact_ref": "python://ai_lifecycle_plugins.other:plugin"}
        )
    elif drift_kind == "policy_source_drift":
        db.policies[pol_id] = db.policies[pol_id].model_copy(
            update={"source_plugin_registration_id": uuid.uuid4()}
        )
    elif drift_kind == "policy_conditions_drift":
        db.policies[pol_id] = db.policies[pol_id].model_copy(
            update={
                "conditions": (
                    QualityGateCondition(
                        metric="mean_iou",
                        operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                        threshold=0.99,
                    ),
                )
            }
        )
    elif drift_kind == "policy_rule_drift":
        db.policies[pol_id] = db.policies[pol_id].model_copy(
            update={"combination_rule": cast(Any, "ANY")}
        )

    with pytest.raises(ValueError):
        seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)
    assert len(db.workflows) == 1


def test_seed_secondary_detection_rejected_writes_zero_dataset_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Pre-disk fail-closed guard: rejected seeds fail before writing any dataset files."""
    from ai_lifecycle_plugins.secondary_detection_v1_0_2 import plugin as plugin_102

    db = InMemorySeedDB()
    _install_seed_fakes(monkeypatch, db)
    store = LocalArtifactStore(tmp_path / "artifacts")

    now = datetime.now(UTC)
    actor_id = seed_mod.DEFAULT_SEEDED_ACTOR.actor_id
    hash_102 = LocalPluginArtifactHasher().hash_reference(seed_mod.SECONDARY_DETECTION_REF)
    spec_102 = plugin_102.get_policy()

    reg_102 = PluginRegistrationSnapshot(
        id=uuid.uuid4(),
        plugin_id=plugin_102.metadata.plugin_id,
        version="1.0.2",
        name=plugin_102.metadata.name,
        domain_type=plugin_102.metadata.domain_type,
        capabilities=plugin_102.metadata.capabilities,
        artifact_ref=seed_mod.SECONDARY_DETECTION_REF,
        artifact_hash=hash_102,
        registration_metadata={"author": "AI Lifecycle Team"},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=now,
        registered_by=actor_id,
    )
    disabled_pol_102 = QualityGatePolicySnapshot(
        id=uuid.uuid4(),
        policy_key=spec_102.policy_id,
        version=spec_102.version,
        source_plugin_registration_id=reg_102.id,
        conditions=spec_102.conditions,
        combination_rule=spec_102.combination_rule,
        status=QualityGatePolicyStatus.DISABLED,
        created_at=now,
        created_by=actor_id,
        metadata={"default": True},
    )
    db.registrations[reg_102.id] = reg_102
    db.policies[disabled_pol_102.id] = disabled_pol_102

    with pytest.raises(QualityGatePolicyDisabledError):
        seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)

    assert not (store.root / "datasets").exists()
    assert db.datasets == {}
    assert db.dataset_versions == {}
    assert db.workflows == {}


def test_seed_secondary_detection_preserves_legacy_100_and_101_dataset_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Successful 1.0.2 seed writes to isolated dir and keeps 1.0.0 and 1.0.1 files intact."""
    db = InMemorySeedDB()
    reg_100, pol_100, wf_100 = _seed_legacy_100_rows(db)
    reg_101, pol_101, wf_101 = _seed_legacy_101_rows(db)
    _install_seed_fakes(monkeypatch, db)
    store = LocalArtifactStore(tmp_path / "artifacts")

    legacy_100_dir = store.root / "datasets" / "secondary_detection"
    (legacy_100_dir / "images").mkdir(parents=True, exist_ok=True)
    sentinel_100_manifest = b'{"schema":"secondary-detection-v1","legacy":"1.0.0-sentinel"}\n'
    sentinel_100_img0 = b"P5\n4 4\n255\n" + (b"\x11" * 16)
    (legacy_100_dir / "manifest.json").write_bytes(sentinel_100_manifest)
    (legacy_100_dir / "images" / "img_0.pgm").write_bytes(sentinel_100_img0)

    legacy_101_dir = store.root / "datasets" / "secondary_detection_v1_0_1"
    (legacy_101_dir / "images").mkdir(parents=True, exist_ok=True)
    sentinel_101_manifest = b'{"schema":"secondary-detection-v1","legacy":"1.0.1-sentinel"}\n'
    sentinel_101_img0 = b"P5\n4 4\n255\n" + (b"\x22" * 16)
    (legacy_101_dir / "manifest.json").write_bytes(sentinel_101_manifest)
    (legacy_101_dir / "images" / "img_0.pgm").write_bytes(sentinel_101_img0)

    out = seed_mod.seed_secondary_detection(cast(Session, DummySession()), store)

    # Historical 1.0.0 and 1.0.1 dataset files remain byte-for-byte identical
    assert (legacy_100_dir / "manifest.json").read_bytes() == sentinel_100_manifest
    assert (legacy_100_dir / "images" / "img_0.pgm").read_bytes() == sentinel_100_img0
    assert (legacy_101_dir / "manifest.json").read_bytes() == sentinel_101_manifest
    assert (legacy_101_dir / "images" / "img_0.pgm").read_bytes() == sentinel_101_img0

    # 1.0.2 dataset written into its isolated v1.0.2 directory
    v102_dir = store.root / "datasets" / "secondary_detection_v1_0_2"
    assert (v102_dir / "manifest.json").is_file()
    assert (v102_dir / "images" / "img_0.pgm").is_file()
    assert (v102_dir / "images" / "img_1.pgm").is_file()
    ds_ver = db.dataset_versions[uuid.UUID(out["dataset_version_id"])]
    assert ds_ver.manifest_ref == str((v102_dir / "manifest.json").resolve())
    assert db.registrations[reg_100.id] == reg_100
    assert db.policies[pol_100.id] == pol_100
    assert db.workflows[wf_100.id] == wf_100
    assert db.registrations[reg_101.id] == reg_101
    assert db.policies[pol_101.id] == pol_101
    assert db.workflows[wf_101.id] == wf_101
