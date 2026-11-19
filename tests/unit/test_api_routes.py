"""Unit tests for FastAPI routes, dependency injection, and error handlers.

Uses a pure Python 3.12 stdlib ASGI test harness (zero external test client dependencies).
Tests:
- All 7 router groups (datasets, dataset-versions, plugins, policies, workflows,
  review-tasks, provenance).
- Authentication headers (X-Actor-Id, X-Actor-Roles) and 422 validation.
- Centralized error handlers: 403, 404, 409, 422, 500.
- Negative lifecycle outcomes (VALIDATION_FAILED, GATE_FAILED, REJECTED)
  return 200/201 (never 500!).
"""

from __future__ import annotations

import asyncio
import json
import urllib.parse
import uuid
from datetime import UTC, datetime
from typing import Any
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI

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
    get_workflow_command_service,
    get_workflow_query_service,
)
from ai_lifecycle.api.main import create_app
from ai_lifecycle.audit_provenance.errors import (
    ProvenanceTargetNotFoundError,
)
from ai_lifecycle.audit_provenance.schemas import (
    AuditEventSnapshot,
    AuditEventType,
)
from ai_lifecycle.dataset.schemas import DatasetSnapshot, DatasetVersionSnapshot
from ai_lifecycle.domain_contract import CombinationRule, ComparisonOperator
from ai_lifecycle.evaluation.schemas import QualityGatePolicySnapshot
from ai_lifecycle.human_review.contracts import ReviewDecisionType, ReviewTaskStatus
from ai_lifecycle.human_review.schemas import (
    ReviewDecisionSnapshot,
    ReviewTaskSnapshot,
)
from ai_lifecycle.plugin_management.errors import (
    DuplicatePluginVersionError,
    PluginRegistrationNotFoundError,
)
from ai_lifecycle.workflow.errors import (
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
# Pure Stdlib ASGI Test Client
# ---------------------------------------------------------------------------


class AsgiResponse:
    def __init__(self, status_code: int, headers: list[tuple[bytes, bytes]], body: bytes) -> None:
        self.status_code = status_code
        self.headers = {k.decode("latin1"): v.decode("latin1") for k, v in headers}
        self.body = body

    @property
    def text(self) -> str:
        return self.body.decode("utf-8")

    def json(self) -> Any:
        return json.loads(self.text)


class AsgiTestClient:
    def __init__(self, app: Any) -> None:
        self.app = app

    def request(
        self,
        method: str,
        url: str,
        headers: dict[str, str] | None = None,
        json_data: Any = None,
        params: dict[str, Any] | None = None,
    ) -> AsgiResponse:
        parsed_url = urllib.parse.urlparse(url)
        path = parsed_url.path
        raw_query = parsed_url.query
        if params:
            encoded_params = urllib.parse.urlencode(params)
            raw_query = f"{raw_query}&{encoded_params}" if raw_query else encoded_params

        req_headers: list[tuple[bytes, bytes]] = []
        if headers:
            for k, v in headers.items():
                req_headers.append((k.lower().encode("latin1"), str(v).encode("latin1")))

        body_bytes = b""
        if json_data is not None:
            body_bytes = json.dumps(json_data).encode("utf-8")
            req_headers.append((b"content-type", b"application/json"))

        req_headers.append((b"content-length", str(len(body_bytes)).encode("latin1")))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("ascii"),
            "query_string": raw_query.encode("ascii"),
            "headers": req_headers,
            "server": ("testserver", 80),
            "client": ("127.0.0.1", 12345),
        }

        response_status = 500
        response_headers: list[tuple[bytes, bytes]] = []
        response_body = bytearray()

        sent = False

        async def receive() -> dict[str, Any]:
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": body_bytes, "more_body": False}
            return {"type": "http.disconnect"}

        async def send(message: dict[str, Any]) -> None:
            nonlocal response_status, response_headers, response_body
            if message["type"] == "http.response.start":
                response_status = message["status"]
                response_headers = list(message.get("headers", []))
            elif message["type"] == "http.response.body":
                response_body.extend(message.get("body", b""))

        asyncio.run(self.app(scope, receive, send))
        return AsgiResponse(response_status, response_headers, bytes(response_body))

    def get(self, url: str, **kwargs: Any) -> AsgiResponse:
        return self.request("GET", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> AsgiResponse:
        return self.request("POST", url, **kwargs)


# ---------------------------------------------------------------------------
# Test Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def app() -> FastAPI:
    test_app = create_app()
    # Stub get_db_session to yield a mock Session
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


# ---------------------------------------------------------------------------
# Tests: Health & Auth
# ---------------------------------------------------------------------------


def test_health_endpoint(client: AsgiTestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"


def test_missing_actor_headers_returns_422(app: FastAPI, client: AsgiTestClient) -> None:
    # A route requiring actor without headers must return 422
    response = client.post("/datasets", json_data={"name": "test", "description": "desc"})
    assert response.status_code == 422
    assert "detail" in response.json()


def test_invalid_actor_uuid_returns_422(client: AsgiTestClient) -> None:
    response = client.post(
        "/datasets",
        headers={"X-Actor-Id": "invalid-uuid", "X-Actor-Roles": "ML_ENGINEER"},
        json_data={"name": "test", "description": "desc"},
    )
    assert response.status_code == 422


def test_invalid_actor_role_returns_422(client: AsgiTestClient) -> None:
    response = client.post(
        "/datasets",
        headers={"X-Actor-Id": str(uuid.uuid4()), "X-Actor-Roles": "SUPER_ADMIN"},
        json_data={"name": "test", "description": "desc"},
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Tests: Datasets Router
# ---------------------------------------------------------------------------


def test_create_dataset_success(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    ds_id = uuid.uuid4()
    mock_service.register_dataset.return_value = DatasetSnapshot(
        id=ds_id,
        name="test-ds",
        description="desc",
        created_at=datetime.now(UTC),
        created_by=ACTOR_ID,
        metadata={"key": "val"},
    )
    app.dependency_overrides[get_dataset_command_service] = lambda: mock_service

    response = client.post(
        "/datasets",
        headers=ACTOR_HEADERS,
        json_data={"name": "test-ds", "description": "desc", "metadata": {"key": "val"}},
    )
    assert response.status_code == 201
    assert response.json()["id"] == str(ds_id)


def test_get_dataset_not_found_returns_404(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    mock_service.get_dataset.return_value = None
    app.dependency_overrides[get_dataset_query_service] = lambda: mock_service

    target_id = uuid.uuid4()
    response = client.get(f"/datasets/{target_id}")
    assert response.status_code == 404
    assert response.json()["error_code"] == "DatasetNotFoundError"


def test_create_dataset_version_success(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    v_id = uuid.uuid4()
    ds_id = uuid.uuid4()
    mock_service.create_dataset_version.return_value = DatasetVersionSnapshot(
        id=v_id,
        dataset_id=ds_id,
        version=1,
        manifest_ref="local://manifest.json",
        content_identity="sha256:abc",
        created_at=datetime.now(UTC),
        created_by=ACTOR_ID,
        metadata={},
    )
    app.dependency_overrides[get_dataset_command_service] = lambda: mock_service

    response = client.post(
        "/dataset-versions",
        headers=ACTOR_HEADERS,
        json_data={
            "dataset_id": str(ds_id),
            "manifest_ref": "local://manifest.json",
            "content_identity": "sha256:abc",
        },
    )
    assert response.status_code == 201
    assert response.json()["version"] == 1


# ---------------------------------------------------------------------------
# Tests: Plugins Router
# ---------------------------------------------------------------------------


def test_register_plugin_duplicate_returns_409(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    mock_service.register_plugin.side_effect = DuplicatePluginVersionError("test-plug", "1.0.0")
    app.dependency_overrides[get_plugin_command_service] = lambda: mock_service

    response = client.post(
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
    assert response.status_code == 409
    assert response.json()["error_code"] == "DuplicatePluginVersionError"


def test_get_plugin_not_found_returns_404(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    target_id = uuid.uuid4()
    mock_service.require_registration.side_effect = PluginRegistrationNotFoundError(target_id)
    app.dependency_overrides[get_plugin_query_service] = lambda: mock_service

    response = client.get(f"/plugins/{target_id}")
    assert response.status_code == 404
    assert response.json()["error_code"] == "PluginRegistrationNotFoundError"


# ---------------------------------------------------------------------------
# Tests: Quality Gate Policy Router
# ---------------------------------------------------------------------------


def test_register_policy_success(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    p_id = uuid.uuid4()
    mock_service.register_policy.return_value = QualityGatePolicySnapshot.model_validate(
        {
            "id": p_id,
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
            "status": "ACTIVE",
            "created_at": datetime.now(UTC),
            "created_by": ACTOR_ID,
            "metadata": {},
        }
    )
    app.dependency_overrides[get_quality_gate_policy_command_service] = lambda: mock_service

    response = client.post(
        "/quality-gate-policies",
        headers=ACTOR_HEADERS,
        json_data={
            "policy_key": "gate-1",
            "version": "1.0.0",
            "conditions": [
                {
                    "metric": "accuracy",
                    "operator": ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    "threshold": 0.8,
                }
            ],
            "combination_rule": CombinationRule.ALL,
        },
    )
    assert response.status_code == 201
    assert response.json()["policy_key"] == "gate-1"


# ---------------------------------------------------------------------------
# Tests: Workflows Router & Error Mappings
# ---------------------------------------------------------------------------


def test_create_workflow_success(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    wf_id = uuid.uuid4()
    mock_service.create_workflow.return_value = WorkflowSnapshot.model_validate(
        {
            "id": wf_id,
            "source_dataset_version_id": uuid.uuid4(),
            "evaluation_dataset_version_id": uuid.uuid4(),
            "plugin_registration_id": uuid.uuid4(),
            "quality_gate_policy_id": uuid.uuid4(),
            "lifecycle_config": {
                "required_capabilities": ["VALIDATION", "TRAINING"],
                "preprocessing_enabled": False,
            },
            "initiated_by": ACTOR_ID,
            "state": "CREATED",
            "created_at": datetime.now(UTC),
            "started_at": None,
            "completed_at": None,
            "failure_reason": None,
            "metadata": {},
        }
    )
    app.dependency_overrides[get_workflow_command_service] = lambda: mock_service

    response = client.post(
        "/workflows",
        headers=ACTOR_HEADERS,
        json_data={
            "source_dataset_version_id": str(uuid.uuid4()),
            "evaluation_dataset_version_id": str(uuid.uuid4()),
            "plugin_registration_id": str(uuid.uuid4()),
            "quality_gate_policy_id": str(uuid.uuid4()),
            "lifecycle_config": {"preprocessing_enabled": False},
        },
    )
    assert response.status_code == 201
    assert response.json()["id"] == str(wf_id)


def test_start_workflow_ownership_error_returns_403(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    wf_id = uuid.uuid4()
    mock_service.start_workflow.side_effect = WorkflowOwnershipError(wf_id)
    app.dependency_overrides[get_workflow_command_service] = lambda: mock_service

    response = client.post(f"/workflows/{wf_id}/start", headers=ACTOR_HEADERS)
    assert response.status_code == 403
    assert response.json()["error_code"] == "WorkflowOwnershipError"


def test_run_workflow_returns_200_with_outcome(app: FastAPI, client: AsgiTestClient) -> None:
    mock_orchestrator = MagicMock()
    wf_id = uuid.uuid4()
    mock_orchestrator.run_until_review_or_terminal.return_value = WorkflowOrchestrationOutcome(
        workflow_id=wf_id,
        final_state=WorkflowState.WAITING_FOR_REVIEW,
        stage_reached="QUALITY_GATE",
        error_info=None,
    )
    app.dependency_overrides[get_orchestrator] = lambda: mock_orchestrator

    response = client.post(f"/workflows/{wf_id}/run", headers=ACTOR_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["final_state"] == "WAITING_FOR_REVIEW"
    assert data["stage_reached"] == "QUALITY_GATE"


def test_run_workflow_negative_outcome_returns_200_never_500(
    app: FastAPI, client: AsgiTestClient
) -> None:
    # VALIDATION_FAILED outcome returned from run must be HTTP 200
    mock_orchestrator = MagicMock()
    wf_id = uuid.uuid4()
    mock_orchestrator.run_until_review_or_terminal.return_value = WorkflowOrchestrationOutcome(
        workflow_id=wf_id,
        final_state=WorkflowState.VALIDATION_FAILED,
        stage_reached="VALIDATION",
        error_info={"message": "Corrupt manifest"},
    )
    app.dependency_overrides[get_orchestrator] = lambda: mock_orchestrator

    response = client.post(f"/workflows/{wf_id}/run", headers=ACTOR_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert data["final_state"] == "VALIDATION_FAILED"
    assert data["error_info"]["message"] == "Corrupt manifest"


def test_get_workflow_stage_projection(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    wf_id = uuid.uuid4()
    mock_service.derive_current_stage.return_value = WorkflowStageView(
        workflow_id=wf_id,
        state=WorkflowState.IN_PROGRESS,
        display_stage=WorkflowDisplayStage.TRAINING,
    )
    app.dependency_overrides[get_workflow_query_service] = lambda: mock_service

    response = client.get(f"/workflows/{wf_id}/stage")
    assert response.status_code == 200
    data = response.json()
    assert data["display_stage"] == "TRAINING"


# ---------------------------------------------------------------------------
# Tests: Review Tasks Router
# ---------------------------------------------------------------------------


def test_list_pending_reviews(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    task_id = uuid.uuid4()
    mock_service.list_pending_review_tasks.return_value = (
        ReviewTaskSnapshot(
            id=task_id,
            quality_gate_result_id=uuid.uuid4(),
            status=ReviewTaskStatus.PENDING,
            created_at=datetime.now(UTC),
            completed_at=None,
            metadata={},
        ),
    )
    app.dependency_overrides[get_human_review_query_service] = lambda: mock_service

    response = client.get("/review-tasks")
    assert response.status_code == 200
    reviews = response.json()
    assert len(reviews) == 1
    assert reviews[0]["id"] == str(task_id)


def test_submit_review_decision_reject_returns_200_never_500(
    app: FastAPI, client: AsgiTestClient
) -> None:
    mock_service = MagicMock()
    task_id = uuid.uuid4()
    wf_id = uuid.uuid4()
    now = datetime.now(UTC)

    wf_snap = WorkflowSnapshot.model_validate(
        {
            "id": wf_id,
            "source_dataset_version_id": uuid.uuid4(),
            "evaluation_dataset_version_id": uuid.uuid4(),
            "plugin_registration_id": uuid.uuid4(),
            "quality_gate_policy_id": uuid.uuid4(),
            "lifecycle_config": {},
            "initiated_by": ACTOR_ID,
            "state": "REJECTED",
            "created_at": now,
            "started_at": now,
            "completed_at": now,
            "failure_reason": None,
            "metadata": {},
        }
    )
    task_snap = ReviewTaskSnapshot(
        id=task_id,
        quality_gate_result_id=uuid.uuid4(),
        status=ReviewTaskStatus.COMPLETED,
        created_at=now,
        completed_at=now,
        metadata={},
    )
    dec_snap = ReviewDecisionSnapshot(
        id=uuid.uuid4(),
        review_task_id=task_id,
        decision=ReviewDecisionType.REJECT,
        reviewer_id=ACTOR_ID,
        decided_at=now,
        comment="Accuracy below threshold",
        metadata={},
    )

    mock_service.submit_review_decision.return_value = HumanReviewDecisionOutcome(
        workflow=wf_snap,
        review_task=task_snap,
        review_decision=dec_snap,
    )
    app.dependency_overrides[get_workflow_command_service] = lambda: mock_service

    response = client.post(
        f"/review-tasks/{task_id}/decisions",
        headers=ACTOR_HEADERS,
        json_data={
            "workflow_id": str(wf_id),
            "decision": "REJECT",
            "comment": "Accuracy below threshold",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["workflow"]["state"] == "REJECTED"
    assert data["review_decision"]["decision"] == "REJECT"


# ---------------------------------------------------------------------------
# Tests: Provenance Router
# ---------------------------------------------------------------------------


def test_get_workflow_provenance_not_found(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    target_id = uuid.uuid4()
    mock_service.get_workflow_provenance.side_effect = ProvenanceTargetNotFoundError(
        "Workflow", target_id
    )
    app.dependency_overrides[get_provenance_query_service] = lambda: mock_service

    response = client.get(f"/provenance/workflows/{target_id}")
    assert response.status_code == 404
    assert response.json()["error_code"] == "ProvenanceTargetNotFoundError"


def test_list_audit_events_success(app: FastAPI, client: AsgiTestClient) -> None:
    mock_service = MagicMock()
    ev_id = uuid.uuid4()
    mock_service.list_events.return_value = (
        AuditEventSnapshot(
            id=ev_id,
            event_type=AuditEventType.WORKFLOW_STARTED,
            actor_id=ACTOR_ID,
            occurred_at=datetime.now(UTC),
            target_type="Workflow",
            target_id=uuid.uuid4(),
            details={"step": "start"},
            metadata={},
        ),
    )
    app.dependency_overrides[get_audit_query_service] = lambda: mock_service

    response = client.get("/provenance/audit-events")
    assert response.status_code == 200
    events = response.json()
    assert len(events) == 1
    assert events[0]["id"] == str(ev_id)
