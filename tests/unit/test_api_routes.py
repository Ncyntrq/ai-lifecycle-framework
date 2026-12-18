"""Unit tests for FastAPI routes, dependency injection, auth, and error handlers.

Uses the shared pure Python 3.12 stdlib ASGI test harness (`tests._asgi_client`).
Covers:
- All 30/30 OpenAPI operations across system + 7 domain routers.
- W2E-D1 Option A: all 17 business GET routes require auth; /health & /ready stay public.
- W2E-D3 Option A: missing/malformed actor headers return HTTP 422 via ErrorResponse.
- API-01 bounded pagination (`limit`, `offset`) and bounds validation (422).
- API-02 all 5 client-input 422 regressions (bool/NaN thresholds) & API-09 checks.
- API-03 complete ModelLifecycleError hierarchy & PluginVersionNotFoundError mappings.
- API-04 complete 10-case LifecycleConfigRequest truth table.
- API-05 POST /review-tasks/{id}/decisions 404 existence oracle closed before DB lookup.
- API-06 decoupled get_workflow_command_service (zero get_orchestrator invocation).
- API-10 read-only GET session rollback vs POST commit + 100% error_handlers.py coverage.
- Negative lifecycle outcomes (VALIDATION_FAILED, GATE_FAILED, REJECTED) return 200 (never 500).
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from fastapi import FastAPI
from pydantic import BaseModel, ValidationError

from _asgi_client import AsgiTestClient
from ai_lifecycle.api.dependencies import (
    get_audit_query_service,
    get_dataset_command_service,
    get_dataset_query_service,
    get_db_session,
    get_human_review_query_service,
    get_orchestrator,
    get_plugin_command_service,
    get_plugin_query_service,
    get_provenance_query_service,
    get_quality_gate_policy_command_service,
    get_quality_gate_policy_query_service,
    get_readiness_checker,
    get_recommended_policy_resolver,
    get_workflow_command_service,
    get_workflow_query_service,
)
from ai_lifecycle.api.main import create_app
from ai_lifecycle.audit_provenance.errors import (
    AuditProvenanceError,
    ProvenanceTargetNotFoundError,
)
from ai_lifecycle.audit_provenance.schemas import (
    AuditEventSnapshot,
    AuditEventType,
    ModelProvenanceView,
    ReviewDecisionProvenanceView,
    WorkflowProvenanceView,
)
from ai_lifecycle.common.authorization import AuthorizationError, Role
from ai_lifecycle.dataset.errors import (
    DatasetError,
    DatasetNotFoundError,
    DatasetVersionNotFoundError,
)
from ai_lifecycle.dataset.schemas import DatasetSnapshot, DatasetVersionSnapshot
from ai_lifecycle.domain_contract import (
    CombinationRule,
    ComparisonOperator,
    PluginCapability,
    QualityGateCondition,
    QualityGatePolicySpec,
)
from ai_lifecycle.evaluation.contracts import (
    EvaluatedCondition,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    QualityGateDecision,
    QualityGateResultSnapshot,
)
from ai_lifecycle.evaluation.errors import EvaluationError, QualityGatePolicyNotFoundError
from ai_lifecycle.evaluation.schemas import QualityGatePolicySnapshot
from ai_lifecycle.human_review.contracts import ReviewDecisionType, ReviewTaskStatus
from ai_lifecycle.human_review.errors import HumanReviewError, ReviewTaskNotFoundError
from ai_lifecycle.human_review.schemas import (
    ReviewDecisionSnapshot,
    ReviewTaskEvidenceView,
    ReviewTaskSnapshot,
)
from ai_lifecycle.infrastructure.database import DatabaseReadinessResult
from ai_lifecycle.model_lifecycle.contracts import (
    ProducedModelArtifactEvidence,
    TrainingCompletionEnvelope,
    TrainingRunStatus,
)
from ai_lifecycle.model_lifecycle.errors import (
    DuplicateModelVersionError,
    ModelLifecycleError,
    ModelRegistrationNotEligibleError,
    ModelVersionNotFoundError,
    TrainingConflictError,
    TrainingInputProvenanceError,
    TrainingRunNotFoundError,
)
from ai_lifecycle.model_lifecycle.snapshots import ModelVersionSnapshot, TrainingRunSnapshot
from ai_lifecycle.plugin_management.errors import (
    DuplicatePluginVersionError,
    InvalidPluginArtifactReferenceError,
    InvalidPluginRegistrationError,
    InvalidPluginStatusTransitionError,
    MissingCapabilityImplementationError,
    PluginArtifactIntegrityError,
    PluginArtifactLoadError,
    PluginManagementError,
    PluginRegistrationNotFoundError,
    PluginResolutionError,
    PluginVersionNotFoundError,
)
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot
from ai_lifecycle.workflow.errors import (
    WorkflowError,
    WorkflowNotFoundError,
    WorkflowOwnershipError,
)
from ai_lifecycle.workflow.orchestrator import WorkflowOrchestrationOutcome
from ai_lifecycle.workflow.review_contracts import HumanReviewDecisionOutcome
from ai_lifecycle.workflow.schemas import WorkflowSnapshot
from ai_lifecycle.workflow.stage_projection import (
    WorkflowDisplayStage,
    WorkflowStageView,
)
from ai_lifecycle.workflow.state import WorkflowState

# ---------------------------------------------------------------------------
# Test Fixtures & Snapshot Builders
# ---------------------------------------------------------------------------


@pytest.fixture
def app() -> FastAPI:
    test_app = create_app()
    mock_session = MagicMock()
    test_app.dependency_overrides[get_db_session] = lambda: mock_session
    return test_app


@pytest.fixture
def client(app: FastAPI) -> AsgiTestClient:
    return AsgiTestClient(app)


ACTOR_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
ACTOR_HEADERS = {
    "X-Actor-Id": str(ACTOR_ID),
    "X-Actor-Roles": "ML_ENGINEER,ADMIN,REVIEWER",
}
ENGINEER_ONLY_HEADERS = {
    "X-Actor-Id": str(ACTOR_ID),
    "X-Actor-Roles": "ML_ENGINEER",
}


def _make_dataset_snap(ds_id: uuid.UUID | None = None) -> DatasetSnapshot:
    return DatasetSnapshot(
        id=ds_id or uuid.uuid4(),
        name="test-ds",
        description="desc",
        created_at=datetime.now(UTC),
        created_by=ACTOR_ID,
        metadata={"key": "val"},
    )


def _make_dataset_version_snap(
    ver_id: uuid.UUID | None = None,
    ds_id: uuid.UUID | None = None,
) -> DatasetVersionSnapshot:
    return DatasetVersionSnapshot(
        id=ver_id or uuid.uuid4(),
        dataset_id=ds_id or uuid.uuid4(),
        version=1,
        manifest_ref="local://manifest.json",
        content_identity="sha256:abc",
        created_at=datetime.now(UTC),
        created_by=ACTOR_ID,
        metadata={},
    )


def _make_plugin_snap(
    reg_id: uuid.UUID | None = None,
    *,
    status: PluginStatus = PluginStatus.ACTIVE,
) -> PluginRegistrationSnapshot:
    return PluginRegistrationSnapshot(
        id=reg_id or uuid.uuid4(),
        plugin_id="test-plug",
        version="1.0.0",
        name="Test Plugin",
        domain_type="test_domain",
        capabilities=frozenset({PluginCapability.VALIDATION}),
        artifact_ref="python://ai_lifecycle_plugins.fake_demo:plugin",
        artifact_hash="sha256:" + "a" * 64,
        registration_metadata={},
        validation_status=PluginValidationStatus.VALID,
        status=status,
        registered_at=datetime.now(UTC),
        registered_by=ACTOR_ID,
    )


def _make_policy_snap(
    policy_id: uuid.UUID | None = None,
    *,
    status: str = "ACTIVE",
) -> QualityGatePolicySnapshot:
    return QualityGatePolicySnapshot.model_validate(
        {
            "id": policy_id or uuid.uuid4(),
            "policy_key": "gate-1",
            "version": "1.0.0",
            "source_plugin_registration_id": None,
            "conditions": [
                {
                    "metric": "accuracy",
                    "operator": ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    "threshold": 0.8,
                }
            ],
            "combination_rule": CombinationRule.ALL,
            "status": status,
            "created_at": datetime.now(UTC),
            "created_by": ACTOR_ID,
            "metadata": {},
        }
    )


def _make_workflow_snap(
    wf_id: uuid.UUID | None = None,
    *,
    state: str = "CREATED",
    src_ver_id: uuid.UUID | None = None,
    eval_ver_id: uuid.UUID | None = None,
    plug_id: uuid.UUID | None = None,
    pol_id: uuid.UUID | None = None,
    now: datetime | None = None,
) -> WorkflowSnapshot:
    ts = now or datetime.now(UTC)
    return WorkflowSnapshot.model_validate(
        {
            "id": wf_id or uuid.uuid4(),
            "source_dataset_version_id": src_ver_id or uuid.uuid4(),
            "evaluation_dataset_version_id": eval_ver_id or uuid.uuid4(),
            "plugin_registration_id": plug_id or uuid.uuid4(),
            "quality_gate_policy_id": pol_id or uuid.uuid4(),
            "lifecycle_config": {
                "validation_config": {},
                "training_config": {},
                "evaluation_config": {},
                "preprocessing_config": None,
            },
            "initiated_by": ACTOR_ID,
            "state": state,
            "created_at": ts,
            "started_at": ts if state != "CREATED" else None,
            "completed_at": ts if state in ("APPROVED", "REJECTED", "FAILED") else None,
            "failure_reason": None,
            "metadata": {},
        }
    )


def _make_full_provenance_chain() -> dict[str, Any]:
    now = datetime.now(UTC)
    ds_id = uuid.uuid4()
    src_ver = _make_dataset_version_snap(ds_id=ds_id)
    eval_ver = _make_dataset_version_snap(ds_id=ds_id)
    plug = _make_plugin_snap()
    pol = _make_policy_snap()
    wf = _make_workflow_snap(
        state="APPROVED",
        src_ver_id=src_ver.id,
        eval_ver_id=eval_ver.id,
        plug_id=plug.id,
        pol_id=pol.id,
        now=now,
    )
    train_run_id = uuid.uuid4()
    model_artifact_ref = f"local://models/{wf.id}/{train_run_id}/{uuid.uuid4()}/model.bin"
    model_artifact_hash = "sha256:" + "b" * 64
    produced_artifact = ProducedModelArtifactEvidence(
        artifact_ref=model_artifact_ref,
        artifact_hash=model_artifact_hash,
        metadata={},
    )
    completion = TrainingCompletionEnvelope(
        produced_model_artifact=produced_artifact,
        training_summary="trained",
        training_metrics={"loss": 0.1},
        output_metadata={},
    )
    train_run = TrainingRunSnapshot(
        id=train_run_id,
        workflow_id=wf.id,
        source_dataset_version_id=src_ver.id,
        prepared_data_artifact_id=None,
        plugin_registration_id=plug.id,
        training_config={},
        status=TrainingRunStatus.SUCCEEDED,
        started_at=now,
        completed_at=now,
        error_info=None,
        metadata={"completion": completion.model_dump(mode="json")},
        training_summary="trained",
        training_metrics={"loss": 0.1},
        output_metadata={},
        produced_model_artifact=produced_artifact,
    )
    model_ver = ModelVersionSnapshot(
        id=uuid.uuid4(),
        training_run_id=train_run.id,
        model_artifact_ref=model_artifact_ref,
        model_artifact_hash=model_artifact_hash,
        created_at=now,
        metadata={},
    )
    eval_run = EvaluationRunSnapshot(
        id=uuid.uuid4(),
        workflow_id=wf.id,
        model_version_id=model_ver.id,
        evaluation_dataset_version_id=eval_ver.id,
        prepared_data_artifact_id=None,
        plugin_registration_id=plug.id,
        evaluation_config={},
        status=EvaluationRunStatus.SUCCEEDED,
        started_at=now,
        completed_at=now,
        error_info=None,
        metadata={},
    )
    eval_res = EvaluationResultSnapshot(
        id=uuid.uuid4(),
        evaluation_run_id=eval_run.id,
        metrics={"accuracy": 0.95},
        summary="evaluated",
        artifact_refs=(),
        created_at=now,
        metadata={},
    )
    gate_res = QualityGateResultSnapshot(
        id=uuid.uuid4(),
        evaluation_result_id=eval_res.id,
        quality_gate_policy_id=pol.id,
        decision=QualityGateDecision.PASS,
        evaluated_conditions=(
            EvaluatedCondition(
                metric="accuracy",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.8,
                observed_value=0.95,
                passed=True,
            ),
        ),
        created_at=now,
        metadata={},
    )
    task = ReviewTaskSnapshot(
        id=uuid.uuid4(),
        quality_gate_result_id=gate_res.id,
        status=ReviewTaskStatus.COMPLETED,
        created_at=now,
        completed_at=now,
        metadata={},
    )
    dec = ReviewDecisionSnapshot(
        id=uuid.uuid4(),
        review_task_id=task.id,
        decision=ReviewDecisionType.APPROVE,
        reviewer_id=ACTOR_ID,
        decided_at=now,
        comment="LGTM",
        metadata={},
    )
    return {
        "wf": wf,
        "src_ver": src_ver,
        "eval_ver": eval_ver,
        "plug": plug,
        "pol": pol,
        "train_run": train_run,
        "model_ver": model_ver,
        "eval_run": eval_run,
        "eval_res": eval_res,
        "gate_res": gate_res,
        "task": task,
        "dec": dec,
    }


# ---------------------------------------------------------------------------
# Tests: Health, Ready & Auth (W2E-D1 / W2E-D3 Option A)
# ---------------------------------------------------------------------------


def test_health_endpoint_is_public(client: AsgiTestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_ready_endpoint_is_public_and_handles_200_and_503(
    app: FastAPI, client: AsgiTestClient
) -> None:
    # 1. Ready (200)
    app.dependency_overrides[get_readiness_checker] = lambda: (
        lambda: DatabaseReadinessResult(
            database_connected=True,
            alembic_current=("d83e5a17c402",),
            alembic_expected_heads=("d83e5a17c402",),
            schema_current=True,
        )
    )
    r_ok = client.get("/ready")
    assert r_ok.status_code == 200
    assert r_ok.json() == {
        "status": "ready",
        "database": "ok",
        "alembic_current": ["d83e5a17c402"],
        "alembic_heads": ["d83e5a17c402"],
        "schema_current": True,
    }

    # 2. DB unavailable (503, strictly sanitized)
    app.dependency_overrides[get_readiness_checker] = lambda: (
        lambda: DatabaseReadinessResult(
            database_connected=False,
            alembic_current=(),
            alembic_expected_heads=("d83e5a17c402",),
            schema_current=False,
            error="postgresql://secret:pw@host/db",
        )
    )
    r_down = client.get("/ready")
    assert r_down.status_code == 503
    assert r_down.json()["status"] == "not_ready"
    assert r_down.json()["database"] == "unavailable"
    assert "secret" not in r_down.text

    # 3. Schema drift (503)
    app.dependency_overrides[get_readiness_checker] = lambda: (
        lambda: DatabaseReadinessResult(
            database_connected=True,
            alembic_current=("old_rev",),
            alembic_expected_heads=("d83e5a17c402",),
            schema_current=False,
            error="drift",
        )
    )
    r_drift = client.get("/ready")
    assert r_drift.status_code == 503
    assert r_drift.json()["database"] == "schema_drift"
    assert r_drift.json()["schema_current"] is False


def test_missing_actor_headers_returns_422_error_response(client: AsgiTestClient) -> None:
    response = client.post("/datasets", json_data={"name": "test", "description": "desc"})
    assert response.status_code == 422
    body = response.json()
    assert "detail" in body
    assert body["error_code"] == "HTTP_422"


@pytest.mark.parametrize(
    "path",
    [
        "/datasets",
        f"/datasets/{uuid.uuid4()}",
        f"/datasets/{uuid.uuid4()}/versions",
        f"/dataset-versions/{uuid.uuid4()}",
        "/plugins",
        f"/plugins/{uuid.uuid4()}",
        f"/plugins/{uuid.uuid4()}/recommended-policy",
        "/quality-gate-policies",
        f"/quality-gate-policies/{uuid.uuid4()}",
        "/workflows",
        f"/workflows/{uuid.uuid4()}",
        f"/workflows/{uuid.uuid4()}/stage",
        "/review-tasks",
        f"/review-tasks/{uuid.uuid4()}",
        f"/review-tasks/{uuid.uuid4()}/detail",
        f"/provenance/workflows/{uuid.uuid4()}",
        f"/provenance/models/{uuid.uuid4()}",
        f"/provenance/review-decisions/{uuid.uuid4()}",
        "/provenance/audit-events",
    ],
)
def test_all_19_business_get_routes_require_actor_headers(
    client: AsgiTestClient, path: str
) -> None:
    response = client.get(path)
    assert response.status_code == 422
    assert response.json()["error_code"] == "HTTP_422"


def test_invalid_actor_uuid_and_roles_return_422(client: AsgiTestClient) -> None:
    r_uuid = client.post(
        "/datasets",
        headers={"X-Actor-Id": "invalid-uuid", "X-Actor-Roles": "ML_ENGINEER"},
        json_data={"name": "test", "description": "desc"},
    )
    assert r_uuid.status_code == 422
    assert r_uuid.json()["error_code"] == "HTTP_422"

    r_role = client.post(
        "/datasets",
        headers={"X-Actor-Id": str(uuid.uuid4()), "X-Actor-Roles": "SUPER_ADMIN"},
        json_data={"name": "test", "description": "desc"},
    )
    assert r_role.status_code == 422
    assert r_role.json()["error_code"] == "HTTP_422"

    r_blank = client.post(
        "/datasets",
        headers={"X-Actor-Id": str(uuid.uuid4()), "X-Actor-Roles": " , , "},
        json_data={"name": "test", "description": "desc"},
    )
    assert r_blank.status_code == 422


# ---------------------------------------------------------------------------
# Tests: Datasets & Dataset Versions Routers
# ---------------------------------------------------------------------------


def test_datasets_routes_crud_list_pagination_and_whitespace(
    app: FastAPI, client: AsgiTestClient
) -> None:
    snap = _make_dataset_snap()
    mock_cmd = MagicMock()
    mock_cmd.register_dataset.return_value = snap
    mock_qry = MagicMock()
    mock_qry.list_datasets.return_value = (snap,)
    mock_qry.get_dataset.side_effect = lambda ds_id: snap if ds_id == snap.id else None
    app.dependency_overrides[get_dataset_command_service] = lambda: mock_cmd
    app.dependency_overrides[get_dataset_query_service] = lambda: mock_qry

    # POST /datasets -> 201
    r_create = client.post(
        "/datasets",
        headers=ACTOR_HEADERS,
        json_data={"name": "test-ds", "description": "desc", "metadata": {"key": "val"}},
    )
    assert r_create.status_code == 201
    assert r_create.json()["id"] == str(snap.id)

    # Whitespace-only name rejected -> 422 (API-09)
    r_blank = client.post("/datasets", headers=ACTOR_HEADERS, json_data={"name": "   "})
    assert r_blank.status_code == 422

    # GET /datasets with pagination -> 200 (API-01)
    r_list = client.get("/datasets", headers=ACTOR_HEADERS, params={"limit": 10, "offset": 5})
    assert r_list.status_code == 200
    assert len(r_list.json()) == 1
    mock_qry.list_datasets.assert_called_once_with(limit=10, offset=5)

    # Out-of-bounds pagination -> 422
    assert client.get("/datasets", headers=ACTOR_HEADERS, params={"limit": 0}).status_code == 422
    assert client.get("/datasets", headers=ACTOR_HEADERS, params={"limit": 1001}).status_code == 422
    assert client.get("/datasets", headers=ACTOR_HEADERS, params={"offset": -1}).status_code == 422

    # GET /datasets/{id} -> 200 & 404
    assert client.get(f"/datasets/{snap.id}", headers=ACTOR_HEADERS).status_code == 200
    r_404 = client.get(f"/datasets/{uuid.uuid4()}", headers=ACTOR_HEADERS)
    assert r_404.status_code == 404
    assert r_404.json()["error_code"] == "DatasetNotFoundError"

    # GET /datasets/{id}/versions -> 200, 422 pagination bounds, & 404
    ver_snap = _make_dataset_version_snap(ds_id=snap.id)
    mock_qry.list_dataset_versions.side_effect = lambda ds_id, limit=100, offset=0: (
        (ver_snap,) if ds_id == snap.id else (_ for _ in ()).throw(DatasetNotFoundError(ds_id))
    )
    r_vers = client.get(
        f"/datasets/{snap.id}/versions",
        headers=ACTOR_HEADERS,
        params={"limit": 5, "offset": 1},
    )
    assert r_vers.status_code == 200
    assert len(r_vers.json()) == 1
    assert r_vers.json()[0]["id"] == str(ver_snap.id)
    mock_qry.list_dataset_versions.assert_called_once_with(snap.id, limit=5, offset=1)
    assert (
        client.get(
            f"/datasets/{snap.id}/versions", headers=ACTOR_HEADERS, params={"limit": 0}
        ).status_code
        == 422
    )
    r_vers_404 = client.get(f"/datasets/{uuid.uuid4()}/versions", headers=ACTOR_HEADERS)
    assert r_vers_404.status_code == 404
    assert r_vers_404.json()["error_code"] == "DatasetNotFoundError"


def test_dataset_versions_routes(app: FastAPI, client: AsgiTestClient) -> None:
    snap = _make_dataset_version_snap()
    mock_cmd = MagicMock()
    mock_cmd.create_dataset_version.return_value = snap
    mock_qry = MagicMock()
    mock_qry.require_dataset_version.side_effect = lambda vid: (
        snap if vid == snap.id else (_ for _ in ()).throw(DatasetVersionNotFoundError(vid))
    )
    app.dependency_overrides[get_dataset_command_service] = lambda: mock_cmd
    app.dependency_overrides[get_dataset_query_service] = lambda: mock_qry

    r_create = client.post(
        "/dataset-versions",
        headers=ACTOR_HEADERS,
        json_data={
            "dataset_id": str(snap.dataset_id),
            "manifest_ref": "local://manifest.json",
            "content_identity": "sha256:abc",
        },
    )
    assert r_create.status_code == 201
    assert r_create.json()["version"] == 1

    # Whitespace-only manifest_ref / content_identity -> 422 (API-09)
    assert (
        client.post(
            "/dataset-versions",
            headers=ACTOR_HEADERS,
            json_data={
                "dataset_id": str(snap.dataset_id),
                "manifest_ref": "   ",
                "content_identity": "sha256:abc",
            },
        ).status_code
        == 422
    )

    # GET /dataset-versions/{id} -> 200 & 404
    assert client.get(f"/dataset-versions/{snap.id}", headers=ACTOR_HEADERS).status_code == 200
    r_404 = client.get(f"/dataset-versions/{uuid.uuid4()}", headers=ACTOR_HEADERS)
    assert r_404.status_code == 404
    assert r_404.json()["error_code"] == "DatasetVersionNotFoundError"


# ---------------------------------------------------------------------------
# Tests: Plugins Router (API-01, API-02, API-09)
# ---------------------------------------------------------------------------


def test_plugins_routes_all_endpoints_and_422_guards(app: FastAPI, client: AsgiTestClient) -> None:
    snap = _make_plugin_snap()
    disabled_snap = _make_plugin_snap(reg_id=snap.id, status=PluginStatus.DISABLED)
    mock_cmd = MagicMock()
    mock_cmd.register_plugin.return_value = snap
    mock_cmd.enable_plugin.return_value = snap
    mock_cmd.disable_plugin.return_value = disabled_snap
    mock_qry = MagicMock()
    mock_qry.list_registrations.return_value = (snap,)
    mock_qry.require_registration.side_effect = lambda pid: (
        snap if pid == snap.id else (_ for _ in ()).throw(PluginRegistrationNotFoundError(pid))
    )
    app.dependency_overrides[get_plugin_command_service] = lambda: mock_cmd
    app.dependency_overrides[get_plugin_query_service] = lambda: mock_qry

    # Full DB-width IDs (255/100 chars) accepted -> 201 (API-09)
    r_wide = client.post(
        "/plugins",
        headers=ACTOR_HEADERS,
        json_data={
            "plugin_id": "p" * 255,
            "version": "1" * 100,
            "name": "n" * 255,
            "domain_type": "d" * 255,
            "capabilities": ["VALIDATION"],
            "artifact_ref": "python://ai_lifecycle_plugins.fake_demo:plugin",
            "artifact_hash": "sha256:" + "a" * 64,
        },
    )
    assert r_wide.status_code == 201

    # API-02 Leak #1: invalid PluginCapability -> 422 (never 500)
    r_bad_cap = client.post(
        "/plugins",
        headers=ACTOR_HEADERS,
        json_data={
            "plugin_id": "test-plug",
            "version": "1.0.0",
            "name": "Test",
            "domain_type": "test_domain",
            "capabilities": ["NOT_A_CAP"],
            "artifact_ref": "python://test:plugin",
            "artifact_hash": "sha256:123",
        },
    )
    assert r_bad_cap.status_code == 422
    assert r_bad_cap.json()["error_code"] == "RequestValidationError"

    # GET /plugins & GET /plugins/{id}
    r_list = client.get("/plugins", headers=ACTOR_HEADERS, params={"limit": 20, "offset": 2})
    assert r_list.status_code == 200
    assert len(r_list.json()) == 1
    mock_qry.list_registrations.assert_called_once_with(limit=20, offset=2)

    assert client.get(f"/plugins/{snap.id}", headers=ACTOR_HEADERS).status_code == 200
    r_404 = client.get(f"/plugins/{uuid.uuid4()}", headers=ACTOR_HEADERS)
    assert r_404.status_code == 404
    assert r_404.json()["error_code"] == "PluginRegistrationNotFoundError"

    # GET /plugins/{id}/recommended-policy -> 200, 404, 409
    policy_spec = QualityGatePolicySpec(
        policy_id="test-default-gate",
        version="1.0.0",
        conditions=(
            QualityGateCondition(
                metric="accuracy",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=0.80,
            ),
        ),
        combination_rule=CombinationRule.ALL,
    )
    app.dependency_overrides[get_recommended_policy_resolver] = lambda: lambda _reg: policy_spec
    r_rec = client.get(f"/plugins/{snap.id}/recommended-policy", headers=ACTOR_HEADERS)
    assert r_rec.status_code == 200
    rec_body = r_rec.json()
    assert rec_body["plugin_registration_id"] == str(snap.id)
    assert rec_body["policy_key"] == "test-default-gate"
    assert rec_body["conditions"][0]["metric"] == "accuracy"
    assert rec_body["conditions"][0]["threshold"] == 0.80

    assert (
        client.get(f"/plugins/{uuid.uuid4()}/recommended-policy", headers=ACTOR_HEADERS).status_code
        == 404
    )

    def _raise_resolution(_reg: PluginRegistrationSnapshot) -> QualityGatePolicySpec:
        raise PluginResolutionError(
            snap.plugin_id,
            snap.version,
            "missing policy capability",
            required_capability=PluginCapability.QUALITY_GATE_POLICY,
        )

    app.dependency_overrides[get_recommended_policy_resolver] = lambda: _raise_resolution
    r_rec_409 = client.get(f"/plugins/{snap.id}/recommended-policy", headers=ACTOR_HEADERS)
    assert r_rec_409.status_code == 409
    assert r_rec_409.json()["error_code"] == "PluginResolutionError"

    # POST /plugins/{id}/enable & /disable (200, 403, 404, 409)
    assert client.post(f"/plugins/{snap.id}/enable", headers=ACTOR_HEADERS).status_code == 200
    r_dis = client.post(f"/plugins/{snap.id}/disable", headers=ACTOR_HEADERS)
    assert r_dis.status_code == 200
    assert r_dis.json()["status"] == "DISABLED"

    mock_cmd.enable_plugin.side_effect = AuthorizationError(Role.ADMIN)
    assert client.post(f"/plugins/{snap.id}/enable", headers=ACTOR_HEADERS).status_code == 403
    mock_cmd.enable_plugin.side_effect = PluginRegistrationNotFoundError(snap.id)
    assert client.post(f"/plugins/{snap.id}/enable", headers=ACTOR_HEADERS).status_code == 404
    mock_cmd.disable_plugin.side_effect = InvalidPluginStatusTransitionError(snap.id, "invalid")
    assert client.post(f"/plugins/{snap.id}/disable", headers=ACTOR_HEADERS).status_code == 409

    # Duplicate registration -> 409
    mock_cmd.register_plugin.side_effect = DuplicatePluginVersionError("test-plug", "1.0.0")
    r_dup = client.post(
        "/plugins",
        headers=ACTOR_HEADERS,
        json_data={
            "plugin_id": "test-plug",
            "version": "1.0.0",
            "name": "Test",
            "domain_type": "test_domain",
            "capabilities": ["VALIDATION"],
            "artifact_ref": "python://test:plugin",
            "artifact_hash": "sha256:123",
        },
    )
    assert r_dup.status_code == 409
    assert r_dup.json()["error_code"] == "DuplicatePluginVersionError"


# ---------------------------------------------------------------------------
# Tests: Quality Gate Policy Router (API-01, API-02, API-07, W2E-DR-03)
# ---------------------------------------------------------------------------


def test_quality_gate_policy_routes_and_input_validation(
    app: FastAPI, client: AsgiTestClient
) -> None:
    snap = _make_policy_snap()
    disabled_snap = _make_policy_snap(policy_id=snap.id, status="DISABLED")
    mock_cmd = MagicMock()
    mock_cmd.register_policy.return_value = snap
    mock_cmd.disable_policy.return_value = disabled_snap
    mock_qry = MagicMock()
    mock_qry.list_policies.return_value = (snap,)
    mock_qry.require_policy.side_effect = lambda pid: (
        snap if pid == snap.id else (_ for _ in ()).throw(QualityGatePolicyNotFoundError(pid))
    )
    app.dependency_overrides[get_quality_gate_policy_command_service] = lambda: mock_cmd
    app.dependency_overrides[get_quality_gate_policy_query_service] = lambda: mock_qry

    # Accepts both canonical ComparisonOperator names AND symbolic aliases (">=", etc.)
    for op in (ComparisonOperator.GREATER_THAN_OR_EQUAL, ">=", ">", "<=", "<", "==", "="):
        r_ok = client.post(
            "/quality-gate-policies",
            headers=ACTOR_HEADERS,
            json_data={
                "policy_key": "k" * 255,
                "version": "v" * 100,
                "conditions": [{"metric": "accuracy", "operator": op, "threshold": 0.8}],
                "combination_rule": "ALL",
            },
        )
        assert r_ok.status_code == 201

    # API-02 Leak #2: bogus operator -> 422
    r_bad_op = client.post(
        "/quality-gate-policies",
        headers=ACTOR_HEADERS,
        json_data={
            "policy_key": "gate-1",
            "version": "1.0.0",
            "conditions": [{"metric": "accuracy", "operator": "BOGUS_OP", "threshold": 0.8}],
        },
    )
    assert r_bad_op.status_code == 422

    # W2E-DR-03: JSON bool on threshold rejected -> 422 (never coerced to 1.0/0.0!)
    for bad_thresh in (True, False, "nan", "inf"):
        r_bad_t = client.post(
            "/quality-gate-policies",
            headers=ACTOR_HEADERS,
            json_data={
                "policy_key": "gate-1",
                "version": "1.0.0",
                "conditions": [{"metric": "accuracy", "operator": ">=", "threshold": bad_thresh}],
            },
        )
        assert r_bad_t.status_code == 422

    # API-02 Leak #3: invalid combination_rule -> 422
    r_bad_rule = client.post(
        "/quality-gate-policies",
        headers=ACTOR_HEADERS,
        json_data={
            "policy_key": "gate-1",
            "version": "1.0.0",
            "conditions": [{"metric": "accuracy", "operator": ">=", "threshold": 0.8}],
            "combination_rule": "ANY",
        },
    )
    assert r_bad_rule.status_code == 422

    # GET /quality-gate-policies & GET /{id}
    r_list = client.get(
        "/quality-gate-policies", headers=ACTOR_HEADERS, params={"limit": 15, "offset": 3}
    )
    assert r_list.status_code == 200
    mock_qry.list_policies.assert_called_once_with(limit=15, offset=3)
    assert client.get(f"/quality-gate-policies/{snap.id}", headers=ACTOR_HEADERS).status_code == 200
    assert (
        client.get(f"/quality-gate-policies/{uuid.uuid4()}", headers=ACTOR_HEADERS).status_code
        == 404
    )

    # API-07: POST /quality-gate-policies/{id}/disable (200, 403, 404)
    r_dis = client.post(f"/quality-gate-policies/{snap.id}/disable", headers=ACTOR_HEADERS)
    assert r_dis.status_code == 200
    assert r_dis.json()["status"] == "DISABLED"
    mock_cmd.disable_policy.side_effect = AuthorizationError(Role.ADMIN)
    assert (
        client.post(f"/quality-gate-policies/{snap.id}/disable", headers=ACTOR_HEADERS).status_code
        == 403
    )
    mock_cmd.disable_policy.side_effect = QualityGatePolicyNotFoundError(snap.id)
    assert (
        client.post(f"/quality-gate-policies/{snap.id}/disable", headers=ACTOR_HEADERS).status_code
        == 404
    )


# ---------------------------------------------------------------------------
# Tests: Workflows Router (API-04 10-Case Truth Table, API-06, API-07)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("lifecycle_config", "expected_status", "expected_prep_cfg"),
    [
        (None, 201, None),  # 1a (omitted lifecycle_config key)
        ({}, 201, None),  # 1b
        ({"preprocessing_config": None}, 201, None),  # 2
        ({"preprocessing_enabled": False}, 201, None),  # 3
        ({"preprocessing_enabled": False, "preprocessing_config": None}, 201, None),  # 4
        ({"preprocessing_enabled": True}, 201, {}),  # 5
        ({"preprocessing_config": {}}, 201, {}),  # 6a
        ({"preprocessing_config": {"resize": 16}}, 201, {"resize": 16}),  # 6b
        (
            {"preprocessing_enabled": True, "preprocessing_config": {"resize": 16}},
            201,
            {"resize": 16},
        ),  # 7
        ({"preprocessing_enabled": False, "preprocessing_config": {}}, 422, None),  # 8
        ({"preprocessing_enabled": True, "preprocessing_config": None}, 422, None),  # 9
        ({"preprocessing_enabled": "false"}, 422, None),  # 10a
        ({"extra_key": 1}, 422, None),  # 10b
        ({"validation_config": "not-a-dict"}, 422, None),  # 10c
    ],
)
def test_create_workflow_lifecycle_config_10_case_truth_table(
    app: FastAPI,
    client: AsgiTestClient,
    lifecycle_config: dict[str, Any] | None,
    expected_status: int,
    expected_prep_cfg: dict[str, Any] | None,
) -> None:
    snap = _make_workflow_snap()
    mock_service = MagicMock()
    mock_service.create_workflow.return_value = snap
    app.dependency_overrides[get_workflow_command_service] = lambda: mock_service

    body: dict[str, Any] = {
        "source_dataset_version_id": str(uuid.uuid4()),
        "evaluation_dataset_version_id": str(uuid.uuid4()),
        "plugin_registration_id": str(uuid.uuid4()),
        "quality_gate_policy_id": str(uuid.uuid4()),
    }
    if lifecycle_config is not None:
        body["lifecycle_config"] = lifecycle_config

    response = client.post(
        "/workflows",
        headers=ACTOR_HEADERS,
        json_data=body,
    )
    assert response.status_code == expected_status
    if expected_status == 201:
        cmd = mock_service.create_workflow.call_args.args[0]
        actual_prep = cmd.lifecycle_config.preprocessing_config
        if expected_prep_cfg is None:
            assert actual_prep is None
            assert cmd.lifecycle_config.preprocessing_enabled is False
        else:
            assert dict(actual_prep) == expected_prep_cfg
            assert cmd.lifecycle_config.preprocessing_enabled is True


def test_workflow_routes_list_get_start_run_stage(app: FastAPI, client: AsgiTestClient) -> None:
    snap = _make_workflow_snap(state="IN_PROGRESS")
    mock_cmd = MagicMock()
    mock_cmd.start_workflow.return_value = snap
    mock_qry = MagicMock()
    mock_qry.list_workflows.return_value = (snap,)
    mock_qry.require_workflow.side_effect = lambda wid: (
        snap if wid == snap.id else (_ for _ in ()).throw(WorkflowNotFoundError(wid))
    )
    mock_qry.derive_current_stage.return_value = WorkflowStageView(
        workflow_id=snap.id,
        state=WorkflowState.IN_PROGRESS,
        display_stage=WorkflowDisplayStage.TRAINING,
    )
    mock_orch = MagicMock()
    mock_orch.run_until_review_or_terminal.return_value = WorkflowOrchestrationOutcome(
        workflow_id=snap.id,
        final_state=WorkflowState.WAITING_FOR_REVIEW,
        stage_reached="QUALITY_GATE",
        error_info=None,
    )
    app.dependency_overrides[get_workflow_command_service] = lambda: mock_cmd
    app.dependency_overrides[get_workflow_query_service] = lambda: mock_qry
    app.dependency_overrides[get_orchestrator] = lambda: mock_orch

    # GET /workflows (API-07) with state filter + invalid state 422
    r_list = client.get(
        "/workflows",
        headers=ACTOR_HEADERS,
        params={"limit": 25, "offset": 1, "state": "IN_PROGRESS"},
    )
    assert r_list.status_code == 200
    mock_qry.list_workflows.assert_called_once_with(
        limit=25, offset=1, state=WorkflowState.IN_PROGRESS
    )
    assert (
        client.get("/workflows", headers=ACTOR_HEADERS, params={"state": "BOGUS"}).status_code
        == 422
    )

    # GET /workflows/{id} -> 200 & 404
    assert client.get(f"/workflows/{snap.id}", headers=ACTOR_HEADERS).status_code == 200
    assert client.get(f"/workflows/{uuid.uuid4()}", headers=ACTOR_HEADERS).status_code == 404

    # POST /workflows/{id}/start -> 200 & 403
    assert client.post(f"/workflows/{snap.id}/start", headers=ACTOR_HEADERS).status_code == 200
    mock_cmd.start_workflow.side_effect = WorkflowOwnershipError(snap.id)
    r_403 = client.post(f"/workflows/{snap.id}/start", headers=ACTOR_HEADERS)
    assert r_403.status_code == 403
    assert r_403.json()["error_code"] == "WorkflowOwnershipError"

    # POST /workflows/{id}/run -> 200 (happy & VALIDATION_FAILED negative outcome)
    r_run = client.post(f"/workflows/{snap.id}/run", headers=ACTOR_HEADERS)
    assert r_run.status_code == 200
    assert r_run.json()["final_state"] == "WAITING_FOR_REVIEW"

    mock_orch.run_until_review_or_terminal.return_value = WorkflowOrchestrationOutcome(
        workflow_id=snap.id,
        final_state=WorkflowState.VALIDATION_FAILED,
        stage_reached="VALIDATION",
        error_info={"message": "Corrupt manifest"},
    )
    r_neg = client.post(f"/workflows/{snap.id}/run", headers=ACTOR_HEADERS)
    assert r_neg.status_code == 200
    assert r_neg.json()["final_state"] == "VALIDATION_FAILED"

    # GET /workflows/{id}/stage -> 200
    r_stage = client.get(f"/workflows/{snap.id}/stage", headers=ACTOR_HEADERS)
    assert r_stage.status_code == 200
    assert r_stage.json()["display_stage"] == "TRAINING"


def test_api06_get_workflow_command_service_decoupled_from_orchestrator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Only get_db_session overridden + DATABASE_URL unset: get_orchestrator is NEVER called."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    test_app = create_app()
    mock_session = MagicMock()
    test_app.dependency_overrides[get_db_session] = lambda: mock_session
    test_client = AsgiTestClient(test_app)
    chain = _make_full_provenance_chain()
    decision_outcome = HumanReviewDecisionOutcome(
        workflow=chain["wf"],
        review_task=chain["task"],
        review_decision=chain["dec"],
    )

    with (
        patch(
            "ai_lifecycle.api.dependencies.get_orchestrator",
            side_effect=AssertionError("get_orchestrator must NOT be called"),
        ),
        patch(
            "ai_lifecycle.workflow.service.WorkflowCommandService.create_workflow",
            return_value=_make_workflow_snap(state="CREATED"),
        ),
        patch(
            "ai_lifecycle.workflow.service.WorkflowCommandService.start_workflow",
            return_value=_make_workflow_snap(state="IN_PROGRESS"),
        ),
        patch(
            "ai_lifecycle.workflow.service.WorkflowCommandService.submit_review_decision",
            return_value=decision_outcome,
        ),
    ):
        r_create = test_client.post(
            "/workflows",
            headers=ACTOR_HEADERS,
            json_data={
                "source_dataset_version_id": str(uuid.uuid4()),
                "evaluation_dataset_version_id": str(uuid.uuid4()),
                "plugin_registration_id": str(uuid.uuid4()),
                "quality_gate_policy_id": str(uuid.uuid4()),
            },
        )
        assert r_create.status_code == 201
        r_start = test_client.post(f"/workflows/{uuid.uuid4()}/start", headers=ACTOR_HEADERS)
        assert r_start.status_code == 200
        r_dec = test_client.post(
            f"/review-tasks/{chain['task'].id}/decisions",
            headers=ACTOR_HEADERS,
            json_data={"workflow_id": str(chain["wf"].id), "decision": "APPROVE"},
        )
        assert r_dec.status_code == 200


# ---------------------------------------------------------------------------
# Tests: Review Tasks Router (API-05 404 Oracle Closed, API-07 Detail)
# ---------------------------------------------------------------------------


def test_review_task_routes_oracle_closed_and_detail_endpoint(
    app: FastAPI, client: AsgiTestClient
) -> None:
    chain = _make_full_provenance_chain()
    task: ReviewTaskSnapshot = chain["task"]
    dec: ReviewDecisionSnapshot = chain["dec"]
    wf: WorkflowSnapshot = chain["wf"]
    evidence = ReviewTaskEvidenceView(
        review_task=task,
        review_decision=dec,
        workflow_id=wf.id,
        quality_gate_result=chain["gate_res"],
        quality_gate_policy=chain["pol"],
        evaluation_result=chain["eval_res"],
        evaluation_run=chain["eval_run"],
        model_version=chain["model_ver"],
        training_run=chain["train_run"],
        source_dataset_version=chain["src_ver"],
        evaluation_dataset_version=chain["eval_ver"],
        plugin_registration=chain["plug"],
    )

    mock_hr = MagicMock()
    mock_hr.list_pending_review_tasks.return_value = (task,)
    mock_hr.require_review_task.side_effect = lambda tid: (
        task if tid == task.id else (_ for _ in ()).throw(ReviewTaskNotFoundError(tid))
    )
    mock_hr.get_review_task_detail.side_effect = lambda tid: (
        evidence if tid == task.id else (_ for _ in ()).throw(ReviewTaskNotFoundError(tid))
    )
    mock_cmd = MagicMock()
    mock_cmd.submit_review_decision.return_value = HumanReviewDecisionOutcome(
        workflow=wf.model_copy(update={"state": WorkflowState.REJECTED}),
        review_task=task,
        review_decision=dec.model_copy(update={"decision": ReviewDecisionType.REJECT}),
    )
    app.dependency_overrides[get_human_review_query_service] = lambda: mock_hr
    app.dependency_overrides[get_workflow_command_service] = lambda: mock_cmd

    # GET /review-tasks, GET /{id} (200/404), GET /{id}/detail (200/404)
    assert len(client.get("/review-tasks", headers=ACTOR_HEADERS).json()) == 1
    assert client.get(f"/review-tasks/{task.id}", headers=ACTOR_HEADERS).status_code == 200
    assert client.get(f"/review-tasks/{uuid.uuid4()}", headers=ACTOR_HEADERS).status_code == 404
    r_det = client.get(f"/review-tasks/{task.id}/detail", headers=ACTOR_HEADERS)
    assert r_det.status_code == 200
    assert r_det.json()["workflow_id"] == str(wf.id)
    assert (
        client.get(f"/review-tasks/{uuid.uuid4()}/detail", headers=ACTOR_HEADERS).status_code == 404
    )

    # API-05 SECURITY FIX: non-REVIEWER posting with workflow_id=None gets 403 BEFORE DB lookup!
    mock_hr.get_review_task_detail.reset_mock()
    r_oracle = client.post(
        f"/review-tasks/{uuid.uuid4()}/decisions",
        headers=ENGINEER_ONLY_HEADERS,
        json_data={"decision": "APPROVE"},
    )
    assert r_oracle.status_code == 403
    assert r_oracle.json()["error_code"] == "AuthorizationError"
    mock_hr.get_review_task_detail.assert_not_called()
    mock_cmd.submit_review_decision.assert_not_called()

    # REVIEWER with workflow_id=None looks up detail and returns 200 even on REJECT
    r_rej = client.post(
        f"/review-tasks/{task.id}/decisions",
        headers=ACTOR_HEADERS,
        json_data={"decision": "REJECT", "comment": "Accuracy below threshold"},
    )
    assert r_rej.status_code == 200
    assert r_rej.json()["workflow"]["state"] == "REJECTED"
    assert r_rej.json()["review_decision"]["decision"] == "REJECT"
    mock_hr.get_review_task_detail.assert_called_once_with(task.id)


# ---------------------------------------------------------------------------
# Tests: Provenance & Audit Router (API-02 Leaks #4 & #5)
# ---------------------------------------------------------------------------


def test_provenance_routes_and_audit_filter_422_guards(
    app: FastAPI, client: AsgiTestClient
) -> None:
    chain = _make_full_provenance_chain()
    wf_view = WorkflowProvenanceView(
        workflow=chain["wf"],
        source_dataset_version=chain["src_ver"],
        evaluation_dataset_version=chain["eval_ver"],
        plugin_registration=chain["plug"],
        quality_gate_policy=chain["pol"],
    )
    model_view = ModelProvenanceView(
        model_version=chain["model_ver"],
        training_run=chain["train_run"],
        workflow=chain["wf"],
        source_dataset_version=chain["src_ver"],
        evaluation_dataset_version=chain["eval_ver"],
        plugin_registration=chain["plug"],
        quality_gate_policy=chain["pol"],
    )
    dec_view = ReviewDecisionProvenanceView(
        review_decision=chain["dec"],
        review_task=chain["task"],
        quality_gate_result=chain["gate_res"],
        quality_gate_policy=chain["pol"],
        evaluation_result=chain["eval_res"],
        evaluation_run=chain["eval_run"],
        model_version=chain["model_ver"],
        training_run=chain["train_run"],
        workflow=chain["wf"],
        source_dataset_version=chain["src_ver"],
        evaluation_dataset_version=chain["eval_ver"],
        plugin_registration=chain["plug"],
    )

    mock_prov = MagicMock()
    mock_prov.get_workflow_provenance.side_effect = lambda wid: (
        wf_view
        if wid == chain["wf"].id
        else (_ for _ in ()).throw(ProvenanceTargetNotFoundError("Workflow", wid))
    )
    mock_prov.get_model_provenance.side_effect = lambda mid: (
        model_view
        if mid == chain["model_ver"].id
        else (_ for _ in ()).throw(ProvenanceTargetNotFoundError("ModelVersion", mid))
    )
    mock_prov.get_review_decision_provenance.side_effect = lambda did: (
        dec_view
        if did == chain["dec"].id
        else (_ for _ in ()).throw(ProvenanceTargetNotFoundError("ReviewDecision", did))
    )

    ev_id = uuid.uuid4()
    mock_audit = MagicMock()
    mock_audit.list_events.return_value = (
        AuditEventSnapshot(
            id=ev_id,
            event_type=AuditEventType.WORKFLOW_STARTED,
            actor_id=ACTOR_ID,
            occurred_at=datetime.now(UTC),
            target_type="workflow",
            target_id=chain["wf"].id,
            details={"step": "start"},
            metadata={},
        ),
    )

    app.dependency_overrides[get_provenance_query_service] = lambda: mock_prov
    app.dependency_overrides[get_audit_query_service] = lambda: mock_audit

    # 200 & 404 on all 3 provenance endpoints
    assert (
        client.get(f"/provenance/workflows/{chain['wf'].id}", headers=ACTOR_HEADERS).status_code
        == 200
    )
    assert (
        client.get(f"/provenance/workflows/{uuid.uuid4()}", headers=ACTOR_HEADERS).status_code
        == 404
    )
    assert (
        client.get(f"/provenance/models/{chain['model_ver'].id}", headers=ACTOR_HEADERS).status_code
        == 200
    )
    assert (
        client.get(f"/provenance/models/{uuid.uuid4()}", headers=ACTOR_HEADERS).status_code == 404
    )
    assert (
        client.get(
            f"/provenance/review-decisions/{chain['dec'].id}", headers=ACTOR_HEADERS
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/provenance/review-decisions/{uuid.uuid4()}", headers=ACTOR_HEADERS
        ).status_code
        == 404
    )

    # GET /provenance/audit-events with all valid filters
    r_ev = client.get(
        "/provenance/audit-events",
        headers=ACTOR_HEADERS,
        params={
            "limit": 50,
            "target_type": "workflow",
            "event_type": "WORKFLOW_STARTED",
            "actor_id": str(ACTOR_ID),
        },
    )
    assert r_ev.status_code == 200
    assert r_ev.json()[0]["id"] == str(ev_id)
    mock_audit.list_events.assert_called_once_with(
        limit=50,
        target_type="workflow",
        event_type=AuditEventType.WORKFLOW_STARTED,
        actor_id=ACTOR_ID,
    )

    # API-02 Leak #4: invalid / empty event_type -> 422
    assert (
        client.get(
            "/provenance/audit-events", headers=ACTOR_HEADERS, params={"event_type": "BOGUS_EVENT"}
        ).status_code
        == 422
    )
    assert (
        client.get(
            "/provenance/audit-events", headers=ACTOR_HEADERS, params={"event_type": ""}
        ).status_code
        == 422
    )

    # API-02 Leak #5: blank / oversized target_type -> 422
    assert (
        client.get(
            "/provenance/audit-events", headers=ACTOR_HEADERS, params={"target_type": "   "}
        ).status_code
        == 422
    )
    assert (
        client.get(
            "/provenance/audit-events", headers=ACTOR_HEADERS, params={"target_type": "x" * 129}
        ).status_code
        == 422
    )


# ---------------------------------------------------------------------------
# Tests: Complete Error Handler Coverage (API-03, API-09, API-10, QA-02)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("exc", "expected_status"),
    [
        # API-03 ModelLifecycleError subclasses
        (TrainingRunNotFoundError(uuid.uuid4()), 404),
        (ModelVersionNotFoundError(uuid.uuid4()), 404),
        (TrainingConflictError("conflict"), 409),
        (TrainingInputProvenanceError("provenance"), 409),
        (ModelRegistrationNotEligibleError("not eligible"), 409),
        (DuplicateModelVersionError(uuid.uuid4()), 409),
        # PluginVersionNotFoundError -> 404
        (PluginVersionNotFoundError("plug", "1.0.0"), 404),
        # API-09 Plugin client-input errors -> 422
        (InvalidPluginRegistrationError("bad"), 422),
        (InvalidPluginArtifactReferenceError("bad://ref", "invalid"), 422),
        (MissingCapabilityImplementationError("VALIDATION"), 422),
        (PluginArtifactLoadError("python://x:y", "load fail"), 422),
        (PluginArtifactIntegrityError("python://x:y", "hash fail"), 422),
        # Generic domain base catch-alls -> 409
        (WorkflowError("generic wf"), 409),
        (DatasetError("generic ds"), 409),
        (PluginManagementError("generic pm"), 409),
        (ModelLifecycleError("generic ml"), 409),
        (EvaluationError("generic ev"), 409),
        (HumanReviewError("generic hr"), 409),
        (AuditProvenanceError("generic ap"), 409),
    ],
)
def test_error_handlers_map_all_core_exceptions_deterministically(
    app: FastAPI,
    client: AsgiTestClient,
    exc: Exception,
    expected_status: int,
) -> None:
    mock_qry = MagicMock()
    mock_qry.list_datasets.side_effect = exc
    app.dependency_overrides[get_dataset_query_service] = lambda: mock_qry

    resp = client.get("/datasets", headers=ACTOR_HEADERS)
    assert resp.status_code == expected_status
    body = resp.json()
    assert body["error_code"] == exc.__class__.__name__
    assert isinstance(body["detail"], str)


def test_error_handlers_domain_not_found_fallback_pydantic_422_http_404_and_sanitized_500(
    app: FastAPI,
) -> None:
    class _CustomModelNotFoundError(ModelLifecycleError):
        pass

    class _StrictModel(BaseModel):
        count: int

    mock_qry = MagicMock()
    app.dependency_overrides[get_dataset_query_service] = lambda: mock_qry
    client = AsgiTestClient(app, raise_server_exceptions=False)

    # 1. Domain catch-all with "NotFound" in class name -> 404
    mock_qry.list_datasets.side_effect = _CustomModelNotFoundError("missing custom")
    r_nf = client.get("/datasets", headers=ACTOR_HEADERS)
    assert r_nf.status_code == 404
    assert r_nf.json()["error_code"] == "_CustomModelNotFoundError"

    # 2. Service-raised Pydantic ValidationError -> 422
    try:
        _StrictModel.model_validate({"count": "not-an-int"})
    except ValidationError as val_exc:
        mock_qry.list_datasets.side_effect = val_exc
    r_val = client.get("/datasets", headers=ACTOR_HEADERS)
    assert r_val.status_code == 422
    assert r_val.json()["error_code"] == "ValidationError"
    assert isinstance(r_val.json()["detail"], list)

    # 3. Unknown route -> StarletteHTTPException formatted via ErrorResponse
    r_unknown = client.get("/nonexistent-endpoint")
    assert r_unknown.status_code == 404
    assert r_unknown.json()["error_code"] == "HTTP_404"

    # 4. Unhandled RuntimeError -> sanitized 500 with zero secret leakage
    mock_qry.list_datasets.side_effect = RuntimeError("TOP_SECRET_DATABASE_URL_LEAK")
    r_500 = client.get("/datasets", headers=ACTOR_HEADERS)
    assert r_500.status_code == 500
    assert r_500.json() == {
        "detail": "Internal server error",
        "error_code": "InternalServerError",
    }
    assert "TOP_SECRET_DATABASE_URL_LEAK" not in r_500.text


def test_api10_get_db_session_rolls_back_read_only_get_and_commits_post() -> None:
    test_app = create_app()
    fake_session = MagicMock()
    mock_qry = MagicMock()
    mock_qry.list_datasets.return_value = ()
    mock_cmd = MagicMock()
    mock_cmd.register_dataset.return_value = _make_dataset_snap()

    # Override only the services' session usage by letting real get_db_session run!
    with (
        patch(
            "ai_lifecycle.api.dependencies.get_session_factory", return_value=lambda: fake_session
        ),
        patch("ai_lifecycle.api.dependencies.DatasetQueryService", return_value=mock_qry),
        patch("ai_lifecycle.api.dependencies.DatasetCommandService", return_value=mock_cmd),
    ):
        test_client = AsgiTestClient(test_app)

        r_get = test_client.get("/datasets", headers=ACTOR_HEADERS)
        assert r_get.status_code == 200
        fake_session.rollback.assert_called_once()
        fake_session.commit.assert_not_called()
        fake_session.close.assert_called_once()

        fake_session.reset_mock()

        r_post = test_client.post(
            "/datasets", headers=ACTOR_HEADERS, json_data={"name": "mutating-ds"}
        )
        assert r_post.status_code == 201
        fake_session.commit.assert_called_once()
        fake_session.rollback.assert_not_called()
        fake_session.close.assert_called_once()

        fake_session.reset_mock()
        mock_cmd.register_dataset.side_effect = AuthorizationError(Role.ML_ENGINEER)
        r_err = test_client.post("/datasets", headers=ACTOR_HEADERS, json_data={"name": "err-ds"})
        assert r_err.status_code == 403
        fake_session.rollback.assert_called_once()
        fake_session.commit.assert_not_called()
        fake_session.close.assert_called_once()


def test_w2e_r01_01_raw_non_finite_floats_return_422_strict_json() -> None:
    """W2E-R01-01: raw JSON NaN/Infinity/-Infinity must return 422 ErrorResponse (never 500)."""
    import json

    test_app = create_app()
    mock_session = MagicMock()
    test_app.dependency_overrides[get_db_session] = lambda: mock_session
    test_app.dependency_overrides[get_quality_gate_policy_command_service] = lambda: MagicMock()
    test_app.dependency_overrides[get_dataset_command_service] = lambda: MagicMock()
    test_app.dependency_overrides[get_workflow_command_service] = lambda: MagicMock()
    strict_client = AsgiTestClient(test_app, raise_server_exceptions=False)

    def _reject_non_finite(token: str) -> Any:
        raise AssertionError(f"Non-RFC-8259 JSON token in response: {token}")

    def _assert_422_strict_json(resp: Any) -> None:
        assert resp.status_code == 422, f"Expected 422, got {resp.status_code}: {resp.text}"
        parsed = json.loads(resp.text, parse_constant=_reject_non_finite)
        assert parsed["error_code"] in {"RequestValidationError", "ValidationError"}
        assert isinstance(parsed["detail"], list)

    for raw_float in (float("nan"), float("inf"), float("-inf")):
        _assert_422_strict_json(
            strict_client.post(
                "/quality-gate-policies",
                headers=ACTOR_HEADERS,
                json_data={
                    "policy_key": "gate-nan",
                    "version": "1.0.0",
                    "conditions": [
                        {"metric": "accuracy", "operator": ">=", "threshold": raw_float}
                    ],
                },
            )
        )

    _assert_422_strict_json(
        strict_client.post(
            "/datasets",
            headers=ACTOR_HEADERS,
            json_data={"name": "ds-nan", "metadata": {"x": float("nan")}},
        )
    )

    _assert_422_strict_json(
        strict_client.post(
            "/workflows",
            headers=ACTOR_HEADERS,
            json_data={
                "source_dataset_version_id": str(uuid.uuid4()),
                "evaluation_dataset_version_id": str(uuid.uuid4()),
                "plugin_registration_id": str(uuid.uuid4()),
                "quality_gate_policy_id": str(uuid.uuid4()),
                "lifecycle_config": {"validation_config": {"lr": float("nan")}},
            },
        )
    )
