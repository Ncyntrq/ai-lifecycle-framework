"""Unit tests for DomainValidationCoordinator & WorkflowStartCoordinator lock-free boundaries."""

from __future__ import annotations

import copy
import uuid
from collections.abc import Callable
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, cast

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.events import AuditEventType
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.dataset.errors import DatasetVersionNotFoundError
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.domain_contract import (
    CombinationRule,
    ComparisonOperator,
    QualityGateCondition,
    ValidationInput,
    ValidationOutput,
)
from ai_lifecycle.evaluation import (
    QualityGatePolicyNotFoundError,
    QualityGatePolicySnapshot,
    QualityGatePolicyStatus,
)
from ai_lifecycle.plugin_management import (
    PluginCapabilityVerificationInput,
    PluginRegistrationSnapshot,
    ResolvedCapability,
    verify_capability_snapshot,
)
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.errors import PluginRegistrationNotFoundError
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.workflow import (
    DomainValidationCoordinator,
    InvalidWorkflowTransitionError,
    PreExecutionFailureCode,
    ValidationContextChangedError,
    ValidationFailureCode,
    WorkflowStartCoordinator,
    WorkflowState,
)
from ai_lifecycle.workflow import service as workflow_service_module
from ai_lifecycle.workflow import validation as validation_module
from ai_lifecycle.workflow.models import ValidationResult, Workflow
from ai_lifecycle_plugins.fake_demo import FakeDemoPlugin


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


def _clone_validation(row: ValidationResult) -> ValidationResult:
    return ValidationResult(
        id=row.id,
        workflow_id=row.workflow_id,
        valid=row.valid,
        violations=list(row.violations),
        warnings=list(row.warnings),
        summary=row.summary,
        created_at=row.created_at,
        metadata_=copy.deepcopy(row.metadata_),
    )


class _InMemoryState:
    def __init__(self) -> None:
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.validations: dict[uuid.UUID, ValidationResult] = {}
        self.dataset_versions: dict[uuid.UUID, DatasetVersionSnapshot] = {}
        self.registrations: dict[uuid.UUID, PluginRegistrationSnapshot] = {}
        self.policies: dict[uuid.UUID, QualityGatePolicySnapshot] = {}
        self.audit_events: list[Any] = []
        self.active_sessions = 0
        self.tx_count = 0
        self.tx_events: list[tuple[int, str]] = []
        self.on_commit: Callable[[int], None] | None = None


class _FakeSession:
    def __init__(self, state: _InMemoryState) -> None:
        self.state = state
        self.tx_index = 0
        self.workflows: dict[uuid.UUID, Workflow] = {}
        self.validations: dict[uuid.UUID, ValidationResult] = {}
        self.audit_events: list[Any] = []

    def __enter__(self) -> _FakeSession:
        self.state.active_sessions += 1
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.state.active_sessions -= 1

    @contextmanager
    def begin(self) -> Any:
        self.state.tx_count += 1
        self.tx_index = self.state.tx_count
        self.workflows = {k: _clone_workflow(v) for k, v in self.state.workflows.items()}
        self.validations = {k: _clone_validation(v) for k, v in self.state.validations.items()}
        self.audit_events = list(self.state.audit_events)
        try:
            yield self
            if self.state.on_commit is not None:
                self.state.on_commit(self.tx_index)
        except BaseException:
            raise
        self.state.workflows = self.workflows
        self.state.validations = self.validations
        self.state.audit_events = self.audit_events

    def flush(self) -> None:
        self.state.tx_events.append((self.tx_index, "flush"))
        for result in self.validations.values():
            if result.id is None:
                result.id = uuid.uuid4()
            if result.created_at is None:
                result.created_at = datetime.now(UTC)


def _sessions(state: _InMemoryState) -> Callable[[], Session]:
    return lambda: cast(Session, _FakeSession(state))


def _install_fakes(monkeypatch: pytest.MonkeyPatch, state: _InMemoryState) -> None:
    class FakeWorkflowRepo:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def get(self, workflow_id: uuid.UUID) -> Workflow | None:
            self._s.state.tx_events.append((self._s.tx_index, "wf.get"))
            return self._s.workflows.get(workflow_id)

        def get_for_update(self, workflow_id: uuid.UUID) -> Workflow | None:
            self._s.state.tx_events.append((self._s.tx_index, "wf.get_for_update"))
            return self._s.workflows.get(workflow_id)

    class FakeValidationRepo:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def find_by_workflow(self, workflow_id: uuid.UUID) -> ValidationResult | None:
            return self._s.validations.get(workflow_id)

        def add(self, result: ValidationResult) -> None:
            self._s.state.tx_events.append((self._s.tx_index, "vr.add"))
            self._s.validations[result.workflow_id] = result

    class FakeDatasetQuery:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def get_dataset_version(self, dv_id: uuid.UUID) -> DatasetVersionSnapshot | None:
            return self._s.state.dataset_versions.get(dv_id)

        def require_dataset_version(self, dv_id: uuid.UUID) -> DatasetVersionSnapshot:
            dv = self.get_dataset_version(dv_id)
            if dv is None:
                raise DatasetVersionNotFoundError(dv_id)
            return dv

    class FakePluginQuery:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def get_registration(self, reg_id: uuid.UUID) -> PluginRegistrationSnapshot | None:
            return self._s.state.registrations.get(reg_id)

        def require_registration(self, reg_id: uuid.UUID) -> PluginRegistrationSnapshot:
            reg = self.get_registration(reg_id)
            if reg is None:
                raise PluginRegistrationNotFoundError(reg_id)
            return reg

    class FakePolicyQuery:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def require_active_policy(self, policy_id: uuid.UUID) -> QualityGatePolicySnapshot:
            pol = self._s.state.policies.get(policy_id)
            if pol is None:
                raise QualityGatePolicyNotFoundError(policy_id)
            return pol

    class FakeAuditCommand:
        def __init__(self, session: _FakeSession) -> None:
            self._s = session

        def record_event(self, command: Any) -> Any:
            self._s.state.tx_events.append((self._s.tx_index, f"audit:{command.event_type.value}"))
            self._s.audit_events.append(command)
            return command

    for mod in (validation_module, workflow_service_module):
        monkeypatch.setattr(mod, "WorkflowRepository", FakeWorkflowRepo)
        monkeypatch.setattr(mod, "DatasetQueryService", FakeDatasetQuery)
        monkeypatch.setattr(mod, "PluginRegistryQueryService", FakePluginQuery)
        monkeypatch.setattr(mod, "AuditCommandService", FakeAuditCommand)
    monkeypatch.setattr(validation_module, "ValidationResultRepository", FakeValidationRepo)
    monkeypatch.setattr(workflow_service_module, "QualityGatePolicyQueryService", FakePolicyQuery)


def _seed_state(
    *,
    wf_state: WorkflowState = WorkflowState.IN_PROGRESS,
    preprocessing_enabled: bool = False,
) -> tuple[_InMemoryState, ActorContext, uuid.UUID]:
    state = _InMemoryState()
    actor = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    now = datetime.now(UTC)
    dataset_id = uuid.uuid4()
    src_id = uuid.uuid4()
    eval_id = uuid.uuid4()
    reg_id = uuid.uuid4()
    policy_id = uuid.uuid4()
    wf_id = uuid.uuid4()

    artifact_ref = "python://ai_lifecycle_plugins.fake_demo:plugin"
    meta = FakeDemoPlugin().metadata
    art_hash = LocalPluginArtifactHasher().hash_reference(artifact_ref)

    state.dataset_versions[src_id] = DatasetVersionSnapshot(
        id=src_id,
        dataset_id=dataset_id,
        version=1,
        manifest_ref="fake://source",
        content_identity="src-id",
        created_at=now,
        created_by=actor.actor_id,
        metadata={"split": "train"},
    )
    state.dataset_versions[eval_id] = DatasetVersionSnapshot(
        id=eval_id,
        dataset_id=dataset_id,
        version=2,
        manifest_ref="fake://eval",
        content_identity="eval-id",
        created_at=now,
        created_by=actor.actor_id,
        metadata={"split": "eval"},
    )
    state.registrations[reg_id] = PluginRegistrationSnapshot(
        id=reg_id,
        plugin_id=meta.plugin_id,
        version=meta.version,
        name=meta.name,
        domain_type=meta.domain_type,
        capabilities=meta.capabilities,
        artifact_ref=artifact_ref,
        artifact_hash=art_hash,
        registration_metadata={"env": "unit"},
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_at=now,
        registered_by=actor.actor_id,
    )
    state.policies[policy_id] = QualityGatePolicySnapshot(
        id=policy_id,
        policy_key="unit-policy",
        version="1.0",
        source_plugin_registration_id=reg_id,
        conditions=(
            QualityGateCondition(
                metric="accuracy",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.8,
            ),
        ),
        combination_rule=CombinationRule.ALL,
        status=QualityGatePolicyStatus.ACTIVE,
        created_at=now,
        created_by=actor.actor_id,
        metadata={},
    )
    cfg: dict[str, Any] = {
        "validation_config": {"mode": "strict"},
        "training_config": {},
        "evaluation_config": {},
    }
    if preprocessing_enabled:
        cfg["preprocessing_config"] = {}
    state.workflows[wf_id] = Workflow(
        id=wf_id,
        source_dataset_version_id=src_id,
        evaluation_dataset_version_id=eval_id,
        plugin_registration_id=reg_id,
        quality_gate_policy_id=policy_id,
        lifecycle_config=cfg,
        initiated_by=actor.actor_id,
        state=wf_state,
        created_at=now,
        started_at=now if wf_state is WorkflowState.IN_PROGRESS else None,
        completed_at=None,
        failure_reason=None,
        metadata_={},
    )
    return state, actor, wf_id


def test_validation_coordinator_holds_zero_sessions_during_verify_and_validate_and_emits_audit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state, actor, wf_id = _seed_state()
    _install_fakes(monkeypatch, state)
    sessions_seen: list[tuple[str, int]] = []

    def spy_verifier(basis: PluginCapabilityVerificationInput) -> ResolvedCapability:
        sessions_seen.append(("verify", state.active_sessions))
        return verify_capability_snapshot(basis)

    real_validate = FakeDemoPlugin.validate

    def spy_validate(self: FakeDemoPlugin, inp: ValidationInput) -> ValidationOutput:
        sessions_seen.append(("validate", state.active_sessions))
        return real_validate(self, inp)

    monkeypatch.setattr(FakeDemoPlugin, "validate", spy_validate)
    outcome = DomainValidationCoordinator(
        _sessions(state), capability_verifier=spy_verifier
    ).execute_validation(wf_id, actor)

    assert sessions_seen == [("verify", 0), ("validate", 0)]
    assert outcome.validation_result is not None and outcome.validation_result.valid is True
    assert outcome.workflow.state is WorkflowState.IN_PROGRESS
    assert [e.event_type for e in state.audit_events] == [
        AuditEventType.DOMAIN_VALIDATION_COMPLETED
    ]
    # Tx1b (tx 2) MUST be strictly read-only: zero get_for_update, zero flush, zero audit/vr writes.
    tx2_events = [ev for tx, ev in state.tx_events if tx == 2]
    assert "wf.get" in tx2_events
    assert "wf.get_for_update" not in tx2_events
    assert "flush" not in tx2_events
    assert not any(ev.startswith("audit:") or ev == "vr.add" for ev in tx2_events)


def test_validation_coordinator_tx1b_plugin_disabled_commits_failed_in_tx2_and_detects_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Case 1: Plugin disabled during detached verification -> Tx1b detects ineligible ->
    # commits FAILED + DOMAIN_VALIDATION_EXECUTION_FAILED via Tx2 FOR UPDATE (zero writes in Tx1b).
    state, actor, wf_id = _seed_state()
    _install_fakes(monkeypatch, state)
    reg_id = state.workflows[wf_id].plugin_registration_id

    def disable_during_verify(basis: PluginCapabilityVerificationInput) -> ResolvedCapability:
        resolved = verify_capability_snapshot(basis)
        state.registrations[reg_id] = state.registrations[reg_id].model_copy(
            update={"status": PluginStatus.DISABLED}
        )
        return resolved

    def forbidden_validate(self: FakeDemoPlugin, inp: ValidationInput) -> ValidationOutput:
        raise AssertionError("Plugin must not be invoked after Tx1b sees DISABLED")

    monkeypatch.setattr(FakeDemoPlugin, "validate", forbidden_validate)
    outcome = DomainValidationCoordinator(
        _sessions(state), capability_verifier=disable_during_verify
    ).execute_validation(wf_id, actor)

    assert outcome.workflow.state is WorkflowState.FAILED
    assert outcome.workflow.failure_reason is not None
    assert outcome.workflow.failure_reason.code is ValidationFailureCode.PLUGIN_UNAVAILABLE
    assert outcome.validation_result is None
    assert [e.event_type for e in state.audit_events] == [
        AuditEventType.DOMAIN_VALIDATION_EXECUTION_FAILED
    ]
    tx2_events = [ev for tx, ev in state.tx_events if tx == 2]
    assert "wf.get_for_update" not in tx2_events
    assert "flush" not in tx2_events
    tx3_events = [ev for tx, ev in state.tx_events if tx == 3]
    assert "wf.get_for_update" in tx3_events

    # Case 2: Workflow pinned config mutates during verify -> ValidationContextChangedError.
    state2, actor2, wf_id2 = _seed_state()
    _install_fakes(monkeypatch, state2)

    def mutate_wf_during_verify(basis: PluginCapabilityVerificationInput) -> ResolvedCapability:
        resolved = verify_capability_snapshot(basis)
        state2.workflows[wf_id2].lifecycle_config = {
            "validation_config": {"mode": "mutated"},
            "training_config": {},
            "evaluation_config": {},
        }
        return resolved

    with pytest.raises(ValidationContextChangedError):
        DomainValidationCoordinator(
            _sessions(state2), capability_verifier=mutate_wf_during_verify
        ).execute_validation(wf_id2, actor2)
    assert state2.audit_events == []


def test_validation_coordinator_post_invoke_disable_and_valid_true_violations(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Post-invocation disable_plugin() preserves release identity -> Tx2 commits COMPLETED!
    state, actor, wf_id = _seed_state()
    _install_fakes(monkeypatch, state)
    reg_id = state.workflows[wf_id].plugin_registration_id

    def disable_during_validate(self: FakeDemoPlugin, inp: ValidationInput) -> ValidationOutput:
        state.registrations[reg_id] = state.registrations[reg_id].model_copy(
            update={"status": PluginStatus.DISABLED}
        )
        return ValidationOutput(valid=True, summary="ok")

    monkeypatch.setattr(FakeDemoPlugin, "validate", disable_during_validate)
    outcome = DomainValidationCoordinator(_sessions(state)).execute_validation(wf_id, actor)
    assert outcome.validation_result is not None and outcome.validation_result.valid is True
    assert [e.event_type for e in state.audit_events] == [
        AuditEventType.DOMAIN_VALIDATION_COMPLETED
    ]

    # Negative domain outcome emits DOMAIN_VALIDATION_REJECTED atomically.
    state_rej, actor_rej, wf_rej = _seed_state()
    _install_fakes(monkeypatch, state_rej)
    monkeypatch.setattr(
        FakeDemoPlugin,
        "validate",
        lambda self, inp: ValidationOutput(valid=False, violations=("bad",), summary="rejected"),
    )
    out_rej = DomainValidationCoordinator(_sessions(state_rej)).execute_validation(
        wf_rej, actor_rej
    )
    assert out_rej.workflow.state is WorkflowState.VALIDATION_FAILED
    assert [e.event_type for e in state_rej.audit_events] == [
        AuditEventType.DOMAIN_VALIDATION_REJECTED
    ]

    # CORE-13: ValidationOutput(valid=True, violations=("err",)) -> OUTPUT_INVALID + FAILED.
    state_bad, actor_bad, wf_bad = _seed_state()
    _install_fakes(monkeypatch, state_bad)
    monkeypatch.setattr(
        FakeDemoPlugin,
        "validate",
        lambda self, inp: ValidationOutput(valid=True, violations=("err",), summary="bad"),
    )
    out_bad = DomainValidationCoordinator(_sessions(state_bad)).execute_validation(
        wf_bad, actor_bad
    )
    assert out_bad.workflow.state is WorkflowState.FAILED
    assert out_bad.validation_result is None
    assert out_bad.workflow.failure_reason is not None
    assert out_bad.workflow.failure_reason.code is ValidationFailureCode.OUTPUT_INVALID
    assert [e.event_type for e in state_bad.audit_events] == [
        AuditEventType.DOMAIN_VALIDATION_EXECUTION_FAILED
    ]

    # Tx2 rollback discards audit event and ValidationResult atomically.
    state_rb, actor_rb, wf_rb = _seed_state()
    _install_fakes(monkeypatch, state_rb)
    monkeypatch.setattr(
        FakeDemoPlugin,
        "validate",
        lambda self, inp: ValidationOutput(valid=True, summary="ok"),
    )
    state_rb.on_commit = lambda tx_idx: (
        (_ for _ in ()).throw(SQLAlchemyError("tx2 rollback")) if tx_idx == 3 else None
    )
    with pytest.raises(SQLAlchemyError, match="tx2 rollback"):
        DomainValidationCoordinator(_sessions(state_rb)).execute_validation(wf_rb, actor_rb)
    assert state_rb.validations == {}
    assert state_rb.audit_events == []


def test_workflow_start_coordinator_lock_free_1x_hash_concurrency_and_atomic_audit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    state, actor, wf_id = _seed_state(wf_state=WorkflowState.CREATED, preprocessing_enabled=True)
    _install_fakes(monkeypatch, state)
    hash_sessions: list[int] = []
    real_hash = LocalPluginArtifactHasher.hash_reference

    def spy_hash(self: LocalPluginArtifactHasher, ref: str) -> str:
        hash_sessions.append(state.active_sessions)
        return real_hash(self, ref)

    monkeypatch.setattr(LocalPluginArtifactHasher, "hash_reference", spy_hash)
    started = WorkflowStartCoordinator(_sessions(state)).start_workflow(wf_id, actor)

    assert started.state is WorkflowState.IN_PROGRESS
    assert hash_sessions == [0]  # 1x hash, zero DB sessions open!
    tx1_events = [ev for tx, ev in state.tx_events if tx == 1]
    assert "wf.get" in tx1_events
    assert "wf.get_for_update" not in tx1_events
    assert "flush" not in tx1_events
    tx2_events = [ev for tx, ev in state.tx_events if tx == 2]
    assert "wf.get_for_update" in tx2_events
    assert [e.event_type for e in state.audit_events] == [AuditEventType.WORKFLOW_STARTED]

    # Concurrent winner between Tx1 and Tx2 raises InvalidWorkflowTransitionError even on failure.
    state2, actor2, wf_id2 = _seed_state(wf_state=WorkflowState.CREATED)
    _install_fakes(monkeypatch, state2)
    reg2_id = state2.workflows[wf_id2].plugin_registration_id

    def simulate_race(basis: PluginCapabilityVerificationInput) -> ResolvedCapability:
        state2.workflows[wf_id2].state = WorkflowState.IN_PROGRESS
        state2.workflows[wf_id2].started_at = datetime.now(UTC)
        return verify_capability_snapshot(basis)

    with pytest.raises(InvalidWorkflowTransitionError):
        WorkflowStartCoordinator(
            _sessions(state2), capability_verifier=simulate_race
        ).start_workflow(wf_id2, actor2)
    assert state2.audit_events == []

    # Release identity drift between Tx1 and Tx2 -> PINNED_CONTEXT_MISMATCH + WORKFLOW_START_FAILED.
    state3, actor3, wf_id3 = _seed_state(wf_state=WorkflowState.CREATED)
    _install_fakes(monkeypatch, state3)
    reg3_id = state3.workflows[wf_id3].plugin_registration_id

    def drift_release(basis: PluginCapabilityVerificationInput) -> ResolvedCapability:
        resolved = verify_capability_snapshot(basis)
        state3.registrations[reg3_id] = state3.registrations[reg3_id].model_copy(
            update={"artifact_hash": "sha256:" + "f" * 64}
        )
        return resolved

    failed = WorkflowStartCoordinator(
        _sessions(state3), capability_verifier=drift_release
    ).start_workflow(wf_id3, actor3)
    assert failed.state is WorkflowState.FAILED
    assert failed.failure_reason is not None
    assert failed.failure_reason.code is PreExecutionFailureCode.PINNED_CONTEXT_MISMATCH
    assert [e.event_type for e in state3.audit_events] == [AuditEventType.WORKFLOW_START_FAILED]

    # Tx2 rollback discards WORKFLOW_STARTED audit event cleanly.
    state4, actor4, wf_id4 = _seed_state(wf_state=WorkflowState.CREATED)
    _install_fakes(monkeypatch, state4)
    state4.on_commit = lambda tx_idx: (
        (_ for _ in ()).throw(SQLAlchemyError("start rollback")) if tx_idx == 2 else None
    )
    with pytest.raises(SQLAlchemyError, match="start rollback"):
        WorkflowStartCoordinator(_sessions(state4)).start_workflow(wf_id4, actor4)
    assert state4.workflows[wf_id4].state is WorkflowState.CREATED
    assert state4.audit_events == []
    assert reg2_id != reg3_id


def test_validation_coordinator_rbac_ownership_state_and_execution_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """W2-E2 QA-08 additive tests: RBAC, ownership, missing/state guards, technical plugin error."""
    from ai_lifecycle.common.authorization import AuthorizationError
    from ai_lifecycle.workflow.errors import (
        ValidationAlreadyRecordedError,
        ValidationNotAllowedError,
        WorkflowNotFoundError,
        WorkflowOwnershipError,
    )

    state, actor, wf_id = _seed_state()
    _install_fakes(monkeypatch, state)
    coord = DomainValidationCoordinator(_sessions(state))

    # 1. Wrong role -> AuthorizationError
    reviewer = ActorContext(actor_id=actor.actor_id, roles=frozenset({Role.REVIEWER}))
    with pytest.raises(AuthorizationError):
        coord.execute_validation(wf_id, reviewer)

    # 2. Non-owner ML_ENGINEER -> WorkflowOwnershipError
    other = ActorContext(actor_id=uuid.uuid4(), roles=frozenset({Role.ML_ENGINEER}))
    with pytest.raises(WorkflowOwnershipError):
        coord.execute_validation(wf_id, other)

    # 3. Unknown workflow -> WorkflowNotFoundError
    with pytest.raises(WorkflowNotFoundError):
        coord.execute_validation(uuid.uuid4(), actor)

    # 4. Wrong workflow state (CREATED) -> ValidationNotAllowedError
    state_created, actor_c, wf_c = _seed_state(wf_state=WorkflowState.CREATED)
    _install_fakes(monkeypatch, state_created)
    with pytest.raises(ValidationNotAllowedError):
        DomainValidationCoordinator(_sessions(state_created)).execute_validation(wf_c, actor_c)

    # 5. Already recorded validation -> ValidationAlreadyRecordedError
    state_dup, actor_d, wf_d = _seed_state()
    _install_fakes(monkeypatch, state_dup)
    state_dup.validations[wf_d] = ValidationResult(
        id=uuid.uuid4(),
        workflow_id=wf_d,
        valid=True,
        violations=[],
        warnings=[],
        summary="done",
        created_at=datetime.now(UTC),
        metadata_={},
    )
    with pytest.raises(ValidationAlreadyRecordedError):
        DomainValidationCoordinator(_sessions(state_dup)).execute_validation(wf_d, actor_d)

    # 6. Technical plugin exception -> FAILED + EXECUTION_FAILED + atomic audit
    state_err, actor_e, wf_e = _seed_state()
    _install_fakes(monkeypatch, state_err)
    monkeypatch.setattr(
        FakeDemoPlugin,
        "validate",
        lambda self, inp: (_ for _ in ()).throw(RuntimeError("plugin exploded")),
    )
    out_err = DomainValidationCoordinator(_sessions(state_err)).execute_validation(wf_e, actor_e)
    assert out_err.workflow.state is WorkflowState.FAILED
    assert out_err.validation_result is None
    assert out_err.workflow.failure_reason is not None
    assert out_err.workflow.failure_reason.code is ValidationFailureCode.EXECUTION_FAILED
    assert [e.event_type for e in state_err.audit_events] == [
        AuditEventType.DOMAIN_VALIDATION_EXECUTION_FAILED
    ]


def test_validation_invocation_guard_overlap_and_capacity() -> None:
    """W2-E2 QA-08 additive tests: _InvocationGuard rejects overlap and respects capacity."""
    from ai_lifecycle.workflow.errors import (
        ValidationCapacityError,
        ValidationInProgressError,
    )

    guard = validation_module._InvocationGuard(capacity=2)
    wf1, wf2, wf3 = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()

    with guard.claim(wf1):
        with pytest.raises(ValidationInProgressError):
            with guard.claim(wf1):
                pass
        with guard.claim(wf2):
            with pytest.raises(ValidationCapacityError):
                with guard.claim(wf3):
                    pass

    # Claims released cleanly after exit.
    with guard.claim(wf1):
        pass
