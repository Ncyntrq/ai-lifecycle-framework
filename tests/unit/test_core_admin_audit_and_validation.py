"""Unit tests for W2-D1 atomic admin/setup audit events, CORE-12/13 validation, and PEP 562."""

from __future__ import annotations

import ast
import subprocess
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import MagicMock, Mock

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.events import AuditEventType
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.dataset import service as dataset_service_module
from ai_lifecycle.dataset.models import Dataset, DatasetVersion
from ai_lifecycle.dataset.repository import DatasetRepository
from ai_lifecycle.dataset.schemas import (
    CreateDatasetVersionCommand,
    DatasetSnapshot,
    DatasetVersionSnapshot,
    RegisterDatasetCommand,
)
from ai_lifecycle.dataset.service import DatasetCommandService
from ai_lifecycle.domain_contract import (
    CombinationRule,
    ComparisonOperator,
    PluginCapability,
    QualityGateCondition,
)
from ai_lifecycle.evaluation import service as eval_service_module
from ai_lifecycle.evaluation.models import QualityGatePolicy, QualityGatePolicyStatus
from ai_lifecycle.evaluation.schemas import RegisterQualityGatePolicyCommand
from ai_lifecycle.evaluation.service import QualityGatePolicyCommandService
from ai_lifecycle.plugin_management import service as plugin_service_module
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.errors import InvalidPluginStatusTransitionError
from ai_lifecycle.plugin_management.models import (
    PluginRegistration,
    PluginStatus,
    PluginValidationStatus,
)
from ai_lifecycle.plugin_management.schemas import (
    PluginRegistrationSnapshot,
    RegisterPluginCommand,
)
from ai_lifecycle.plugin_management.service import PluginRegistryCommandService
from ai_lifecycle.workflow import (
    CreateWorkflowCommand,
    LifecycleConfig,
    WorkflowCommandService,
    WorkflowOrchestrator,
)
from ai_lifecycle.workflow import service as workflow_service_module
from ai_lifecycle_plugins.fake_demo import FakeDemoPlugin

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_w2d_d3_all_28_audit_events_referenced_and_no_orchestrator_emitters() -> None:
    assert len(AuditEventType) == 28
    referenced: set[str] = set()
    for py_path in (REPO_ROOT / "src" / "ai_lifecycle").rglob("*.py"):
        if py_path.name == "events.py" and py_path.parent.name == "audit_provenance":
            continue
        tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.value.id == "AuditEventType"
            ):
                referenced.add(node.attr)

    missing = {member.name for member in AuditEventType} - referenced
    assert missing == set(), f"Unreferenced AuditEventType values: {sorted(missing)}"

    # WorkflowOrchestrator must NOT retain any detached _emit_audit* helpers.
    orch_attrs = [name for name in dir(WorkflowOrchestrator) if name.startswith("_emit_audit")]
    assert orch_attrs == []


def test_audit_provenance_pep562_lazy_exports_have_zero_eager_domain_imports() -> None:
    code = (
        "import sys; "
        "import ai_lifecycle.audit_provenance as ap; "
        "forbidden = ["
        "  'ai_lifecycle.audit_provenance.provenance',"
        "  'ai_lifecycle.audit_provenance.schemas',"
        "  'ai_lifecycle.workflow',"
        "  'ai_lifecycle.dataset.service',"
        "  'ai_lifecycle.plugin_management',"
        "  'ai_lifecycle.evaluation',"
        "  'ai_lifecycle.model_lifecycle',"
        "  'ai_lifecycle.human_review',"
        "]; "
        "loaded = [m for m in forbidden if m in sys.modules]; "
        "assert loaded == [], f'Eager imports leaked: {loaded}'; "
        "assert ap.AuditEventType.WORKFLOW_CREATED.value == 'WORKFLOW_CREATED'; "
        "svc = ap.ProvenanceQueryService; "
        "view = ap.WorkflowProvenanceView; "
        "assert svc.__name__ == 'ProvenanceQueryService'; "
        "assert view.__name__ == 'WorkflowProvenanceView'"
    )
    proc = subprocess.run(
        [sys.executable, "-B", "-c", code],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout


def test_dataset_command_service_emits_atomic_audit_events(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    actor = ActorContext(uuid.uuid4(), frozenset({Role.ML_ENGINEER}))
    now = datetime.now(UTC)
    recorded: list[Any] = []
    datasets: dict[uuid.UUID, Dataset] = {}
    versions: list[DatasetVersion] = []

    class FakeRepo:
        def __init__(self, session: Session) -> None:
            self._s = session

        def add_dataset(self, ds: Dataset) -> None:
            if ds.id is None:
                ds.id = uuid.uuid4()
            if ds.created_at is None:
                ds.created_at = now
            datasets[ds.id] = ds

        def get_dataset_for_update(self, ds_id: uuid.UUID) -> Dataset | None:
            return datasets.get(ds_id)

        def next_version_number(self, ds_id: uuid.UUID) -> int:
            return len([v for v in versions if v.dataset_id == ds_id]) + 1

        def add_dataset_version(self, dv: DatasetVersion) -> None:
            if dv.id is None:
                dv.id = uuid.uuid4()
            if dv.created_at is None:
                dv.created_at = now
            versions.append(dv)

    class FakeAudit:
        def __init__(self, session: Session) -> None:
            self._s = session

        def record_event(self, command: Any) -> Any:
            recorded.append(command)
            return command

    monkeypatch.setattr(dataset_service_module, "DatasetRepository", FakeRepo)
    monkeypatch.setattr(dataset_service_module, "AuditCommandService", FakeAudit)

    session = Mock(spec=Session)
    svc = DatasetCommandService(session)
    ds = svc.register_dataset(RegisterDatasetCommand(name="xray-ds", description=""), actor)
    dv = svc.create_dataset_version(
        CreateDatasetVersionCommand(
            dataset_id=ds.id,
            manifest_ref="local://datasets/xray/v1/manifest.json",
            content_identity="sha256:abc",
        ),
        actor,
    )
    assert [e.event_type for e in recorded] == [
        AuditEventType.DATASET_REGISTERED,
        AuditEventType.DATASET_VERSION_CREATED,
    ]
    assert recorded[0].target_id == ds.id
    assert recorded[1].target_id == dv.id
    assert recorded[1].details["dataset_id"] == str(ds.id)


def test_plugin_policy_and_workflow_create_emit_atomic_audit_events_and_core13_invalid_disable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    actor = ActorContext(uuid.uuid4(), frozenset({Role.ADMIN, Role.ML_ENGINEER}))
    now = datetime.now(UTC)

    # 1. PluginRegistryCommandService: REGISTERED, DISABLED, ENABLED + CORE-13 INVALID reject.
    plugin_events: list[Any] = []
    plugins: dict[uuid.UUID, PluginRegistration] = {}

    class FakePluginRepo:
        def __init__(self, session: Session) -> None:
            self._s = session

        def find_exact(self, pid: str, ver: str) -> PluginRegistration | None:
            return next(
                (p for p in plugins.values() if p.plugin_id == pid and p.version == ver),
                None,
            )

        def exists_exact(self, pid: str, ver: str) -> bool:
            return self.find_exact(pid, ver) is not None

        def add(self, reg: PluginRegistration) -> None:
            if reg.id is None:
                reg.id = uuid.uuid4()
            if reg.registered_at is None:
                reg.registered_at = now
            plugins[reg.id] = reg

        def get_for_update(self, reg_id: uuid.UUID) -> PluginRegistration | None:
            return plugins.get(reg_id)

    class FakeAudit:
        def __init__(self, target_list: list[Any]) -> None:
            self._list = target_list

        def record_event(self, command: Any) -> Any:
            self._list.append(command)
            return command

    monkeypatch.setattr(plugin_service_module, "PluginRegistrationRepository", FakePluginRepo)
    monkeypatch.setattr(
        plugin_service_module, "AuditCommandService", lambda _s: FakeAudit(plugin_events)
    )
    artifact_ref = "python://ai_lifecycle_plugins.fake_demo:plugin"
    meta = FakeDemoPlugin().metadata
    art_hash = LocalPluginArtifactHasher().hash_reference(artifact_ref)
    plug_svc = PluginRegistryCommandService(Mock(spec=Session))
    reg_snap = plug_svc.register_plugin(
        RegisterPluginCommand(
            plugin_id=meta.plugin_id,
            version=meta.version,
            name=meta.name,
            domain_type=meta.domain_type,
            capabilities=meta.capabilities,
            artifact_ref=artifact_ref,
            artifact_hash=art_hash,
        ),
        actor,
    )
    plug_svc.disable_plugin(reg_snap.id, actor)
    plug_svc.enable_plugin(reg_snap.id, actor)
    assert [e.event_type for e in plugin_events] == [
        AuditEventType.PLUGIN_REGISTERED,
        AuditEventType.PLUGIN_DISABLED,
        AuditEventType.PLUGIN_ENABLED,
    ]

    # CORE-13: disable_plugin on PluginStatus.INVALID raises InvalidPluginStatusTransitionError.
    plugins[reg_snap.id].status = PluginStatus.INVALID
    with pytest.raises(InvalidPluginStatusTransitionError):
        plug_svc.disable_plugin(reg_snap.id, actor)
    assert len(plugin_events) == 3

    # 2. QualityGatePolicyCommandService: REGISTERED, DISABLED.
    policy_events: list[Any] = []
    policies: dict[uuid.UUID, QualityGatePolicy] = {}

    class FakePolicyRepo:
        def __init__(self, session: Session) -> None:
            self._s = session

        def find_exact(self, key: str, ver: str) -> QualityGatePolicy | None:
            return next(
                (p for p in policies.values() if p.policy_key == key and p.version == ver),
                None,
            )

        def add(self, pol: QualityGatePolicy) -> None:
            if pol.id is None:
                pol.id = uuid.uuid4()
            if pol.created_at is None:
                pol.created_at = now
            policies[pol.id] = pol

        def get_for_update(self, pol_id: uuid.UUID) -> QualityGatePolicy | None:
            return policies.get(pol_id)

    monkeypatch.setattr(eval_service_module, "QualityGatePolicyRepository", FakePolicyRepo)
    monkeypatch.setattr(
        eval_service_module, "AuditCommandService", lambda _s: FakeAudit(policy_events)
    )
    pol_svc = QualityGatePolicyCommandService(Mock(spec=Session))
    pol_snap = pol_svc.register_policy(
        RegisterQualityGatePolicyCommand(
            policy_key="pol-a",
            version="1.0",
            conditions=(
                QualityGateCondition(
                    metric="accuracy",
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=0.9,
                ),
            ),
            combination_rule=CombinationRule.ALL,
        ),
        actor,
    )
    pol_svc.disable_policy(pol_snap.id, actor)
    assert policies[pol_snap.id].status is QualityGatePolicyStatus.DISABLED
    assert [e.event_type for e in policy_events] == [
        AuditEventType.QUALITY_GATE_POLICY_REGISTERED,
        AuditEventType.QUALITY_GATE_POLICY_DISABLED,
    ]

    # 3. WorkflowCommandService.create_workflow: WORKFLOW_CREATED.
    wf_events: list[Any] = []
    wf_session = Mock(spec=Session)
    wf_svc = WorkflowCommandService(wf_session)
    wf_svc._dataset_query = MagicMock(
        require_dataset_version=MagicMock(side_effect=lambda vid: SimpleNamespace(id=vid))
    )
    wf_svc._plugin_query = MagicMock(
        require_registration=MagicMock(side_effect=lambda rid: SimpleNamespace(id=rid))
    )
    wf_svc._policy_query = MagicMock(
        require_policy=MagicMock(side_effect=lambda pid: SimpleNamespace(id=pid))
    )

    def assign_wf_defaults(wf: Any) -> None:
        if wf.id is None:
            wf.id = uuid.uuid4()
        if wf.created_at is None:
            wf.created_at = now

    wf_svc._repository = MagicMock(add=MagicMock(side_effect=assign_wf_defaults))
    monkeypatch.setattr(
        workflow_service_module, "AuditCommandService", lambda _s: FakeAudit(wf_events)
    )
    created_wf = wf_svc.create_workflow(
        CreateWorkflowCommand(
            source_dataset_version_id=uuid.uuid4(),
            evaluation_dataset_version_id=uuid.uuid4(),
            plugin_registration_id=uuid.uuid4(),
            quality_gate_policy_id=uuid.uuid4(),
            lifecycle_config=LifecycleConfig(
                validation_config={}, training_config={}, evaluation_config={}
            ),
        ),
        actor,
    )
    assert [e.event_type for e in wf_events] == [AuditEventType.WORKFLOW_CREATED]
    assert wf_events[0].target_id == created_wf.id


def test_core12_dataset_and_plugin_schemas_and_populate_existing() -> None:
    now = datetime.now(UTC)
    uid = uuid.uuid4()

    # Blank identity fields and extra fields rejected; empty description remains allowed.
    cmd_ok = RegisterDatasetCommand(name="valid-name", description="")
    assert cmd_ok.description == ""
    with pytest.raises(ValidationError):
        RegisterDatasetCommand(name="   ", description="")
    with pytest.raises(ValidationError):
        RegisterDatasetCommand.model_validate({"name": "ok", "extra_field": 1})
    with pytest.raises(ValidationError):
        CreateDatasetVersionCommand(dataset_id=uid, manifest_ref="   ", content_identity="sha256:1")
    with pytest.raises(ValidationError):
        CreateDatasetVersionCommand(
            dataset_id=uid, manifest_ref="local://datasets/a/b", content_identity="  "
        )
    with pytest.raises(ValidationError, match="finite"):
        CreateDatasetVersionCommand(
            dataset_id=uid,
            manifest_ref="local://datasets/a/b",
            content_identity="id-1",
            metadata={"bad": float("nan")},
        )

    # Snapshot metadata deeply immutable.
    ds_snap = DatasetSnapshot(
        id=uid,
        name="ds",
        description="",
        created_at=now,
        created_by=uid,
        metadata={"nested": [{"k": "v"}]},
    )
    dv_snap = DatasetVersionSnapshot(
        id=uid,
        dataset_id=uid,
        version=1,
        manifest_ref="local://datasets/a/b",
        content_identity="id",
        created_at=now,
        created_by=uid,
        metadata={"nested": [{"k": "v"}]},
    )
    reg_snap = PluginRegistrationSnapshot(
        id=uid,
        plugin_id="p",
        version="1.0",
        name="P",
        domain_type="d",
        capabilities=frozenset({PluginCapability.VALIDATION}),
        artifact_ref="python://ai_lifecycle_plugins.fake_demo:plugin",
        artifact_hash="sha256:" + "a" * 64,
        registration_metadata={"nested": [{"k": "v"}]},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=now,
        registered_by=uid,
    )
    for snap_meta in (ds_snap.metadata, dv_snap.metadata, reg_snap.registration_metadata):
        with pytest.raises(TypeError):
            cast(dict[str, Any], snap_meta)["nested"][0]["k"] = "mutated"

    # DatasetRepository passes populate_existing=True on get_dataset, get_dataset_for_update,
    # and get_dataset_version.
    session = MagicMock(spec=Session)
    repo = DatasetRepository(session)
    repo.get_dataset(uid)
    repo.get_dataset_for_update(uid)
    repo.get_dataset_version(uid)
    get_calls = session.get.call_args_list
    assert len(get_calls) == 2
    assert get_calls[0].kwargs.get("populate_existing") is True
    assert get_calls[1].kwargs.get("populate_existing") is True
    scalar_calls = session.scalar.call_args_list
    assert len(scalar_calls) == 1
    stmt = scalar_calls[0].args[0]
    assert stmt._execution_options.get("populate_existing") is True
    assert stmt._for_update_arg is not None
