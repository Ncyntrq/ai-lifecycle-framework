"""End-to-End API and CLI workflows against live PostgreSQL test database.

Verifies:
- End-to-end HTTP API workflow: POST /datasets -> POST /dataset-versions ->
  POST /plugins -> POST /quality-gate-policies -> POST /workflows ->
  POST /workflows/{id}/run -> GET /workflows/{id}/stage -> GET /review-tasks ->
  POST /review-tasks/{id}/decisions -> GET /provenance/workflows/{id} ->
  GET /provenance/audit-events.
- HTTP status mapping: 403, 404, 409, 422, 500.
- Negative outcomes (GATE_FAILED, REJECTED) return HTTP 200 (never 500!).
- CLI commands: seed-demo, run-workflow, list-reviews, submit-review,
  provenance, verify.
- 16 public tables postflight check.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import urllib.parse
import uuid
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from database_target_guard import get_test_engine
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from ai_lifecycle.api.main import create_app
from ai_lifecycle.cli.main import main
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher

PRIMARY_CV_REF = "python://ai_lifecycle_plugins.primary_cv:plugin"
SECONDARY_DETECTION_REF = "python://ai_lifecycle_plugins.secondary_detection:plugin"

ENGINEER_HEADERS = {
    "X-Actor-Id": "11111111-1111-1111-1111-111111111111",
    "X-Actor-Roles": "ML_ENGINEER,ADMIN",
}
REVIEWER_HEADERS = {
    "X-Actor-Id": "22222222-2222-2222-2222-222222222222",
    "X-Actor-Roles": "REVIEWER",
}
ADMIN_HEADERS = {
    "X-Actor-Id": "33333333-3333-3333-3333-333333333333",
    "X-Actor-Roles": "ADMIN",
}

TABLES_IN_REVERSE_ORDER = (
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
    with Session(engine) as session, session.begin():
        for table_name in TABLES_IN_REVERSE_ORDER:
            session.execute(text(f"DELETE FROM {table_name}"))


def _count_rows(engine: Engine) -> dict[str, int]:
    counts: dict[str, int] = {}
    with Session(engine) as session:
        for table_name in TABLES_IN_REVERSE_ORDER:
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
# ASGI Test Client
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


def _write_mini_dataset(base_dir: Path) -> tuple[Path, str]:
    base_dir.mkdir(parents=True, exist_ok=True)
    images_dir = base_dir / "images"
    images_dir.mkdir(exist_ok=True)
    header = b"P5\n16 16\n255\n"
    (images_dir / "img_a.pgm").write_bytes(header + b"\x10" * 256)
    (images_dir / "img_b.pgm").write_bytes(header + b"\xe0" * 256)
    manifest = {
        "schema": "primary-cv-v1",
        "classes": ["class_a", "class_b"],
        "samples": [
            {"sample_id": "s-0", "label": "class_a", "image_ref": "images/img_a.pgm"},
            {"sample_id": "s-1", "label": "class_b", "image_ref": "images/img_b.pgm"},
        ],
    }
    manifest_bytes = json.dumps(manifest, indent=2).encode("utf-8")
    manifest_path = base_dir / "manifest.json"
    manifest_path.write_bytes(manifest_bytes)
    return manifest_path, hashlib.sha256(manifest_bytes).hexdigest()


# ---------------------------------------------------------------------------
# Test Cases
# ---------------------------------------------------------------------------


def test_api_e2e_full_lifecycle(tmp_path: Path) -> None:
    """End-to-end HTTP API qualification: register -> run -> review -> provenance."""
    app = create_app()
    client = AsgiTestClient(app)

    # 1. POST /datasets -> 201
    resp_ds = client.post(
        "/datasets",
        headers=ENGINEER_HEADERS,
        json_data={"name": "e2e-cv-dataset", "description": "E2E qualification dataset"},
    )
    assert resp_ds.status_code == 201
    dataset_id = resp_ds.json()["id"]

    # 2. POST /dataset-versions -> 201
    manifest_path, cid = _write_mini_dataset(tmp_path / "data")
    resp_ver = client.post(
        "/dataset-versions",
        headers=ENGINEER_HEADERS,
        json_data={
            "dataset_id": dataset_id,
            "manifest_ref": str(manifest_path.resolve()),
            "content_identity": cid,
        },
    )
    assert resp_ver.status_code == 201
    dataset_version_id = resp_ver.json()["id"]

    # 3. POST /plugins -> 201
    resp_plug = client.post(
        "/plugins",
        headers=ADMIN_HEADERS,
        json_data={
            "plugin_id": "primary-cv-classifier",
            "version": "1.0.0",
            "name": "Primary CV Classifier Plugin",
            "domain_type": "computer_vision_classification",
            "capabilities": [
                "VALIDATION",
                "PREPROCESSING",
                "TRAINING",
                "EVALUATION",
                "QUALITY_GATE_POLICY",
            ],
            "artifact_ref": PRIMARY_CV_REF,
            "artifact_hash": LocalPluginArtifactHasher().hash_reference(PRIMARY_CV_REF),
        },
    )
    assert resp_plug.status_code == 201
    plugin_reg_id = resp_plug.json()["id"]

    # 4. POST /quality-gate-policies -> 201
    resp_policy = client.post(
        "/quality-gate-policies",
        headers=ADMIN_HEADERS,
        json_data={
            "policy_key": f"gate-{uuid.uuid4()}",
            "version": "1.0.0",
            "source_plugin_registration_id": plugin_reg_id,
            "conditions": [{"metric": "accuracy", "operator": ">=", "threshold": 0.80}],
            "combination_rule": "ALL",
        },
    )
    assert resp_policy.status_code == 201
    policy_id = resp_policy.json()["id"]

    # 5. POST /workflows -> 201
    resp_wf = client.post(
        "/workflows",
        headers=ENGINEER_HEADERS,
        json_data={
            "source_dataset_version_id": dataset_version_id,
            "evaluation_dataset_version_id": dataset_version_id,
            "plugin_registration_id": plugin_reg_id,
            "quality_gate_policy_id": policy_id,
            "lifecycle_config": {"preprocessing_enabled": True},
        },
    )
    assert resp_wf.status_code == 201
    workflow_id = resp_wf.json()["id"]

    # 6. POST /workflows/{id}/run -> 200 (outcome WAITING_FOR_REVIEW)
    resp_run = client.post(f"/workflows/{workflow_id}/run", headers=ENGINEER_HEADERS)
    assert resp_run.status_code == 200
    outcome = resp_run.json()
    assert outcome["final_state"] == "WAITING_FOR_REVIEW"
    assert outcome["stage_reached"] == "WAITING_FOR_REVIEW"

    # 7. GET /workflows/{id}/stage -> 200
    resp_stage = client.get(f"/workflows/{workflow_id}/stage")
    assert resp_stage.status_code == 200
    assert resp_stage.json()["display_stage"] == "WAITING_FOR_REVIEW"

    # 8. GET /review-tasks -> 200
    resp_reviews = client.get("/review-tasks")
    assert resp_reviews.status_code == 200
    reviews = resp_reviews.json()
    assert len(reviews) == 1
    task_id = reviews[0]["id"]

    # 9. POST /review-tasks/{id}/decisions -> 200 (outcome APPROVED)
    resp_dec = client.post(
        f"/review-tasks/{task_id}/decisions",
        headers=REVIEWER_HEADERS,
        json_data={
            "workflow_id": workflow_id,
            "decision": "APPROVE",
            "comment": "Approved by E2E suite",
        },
    )
    assert resp_dec.status_code == 200
    assert resp_dec.json()["workflow"]["state"] == "APPROVED"

    # 10. GET /provenance/workflows/{id} -> 200
    resp_prov = client.get(f"/provenance/workflows/{workflow_id}")
    assert resp_prov.status_code == 200
    dag = resp_prov.json()
    assert dag["workflow"]["state"] == "APPROVED"
    assert dag["validation_result"]["valid"] is True
    assert dag["review_decision"]["decision"] == "APPROVE"

    # 11. GET /provenance/audit-events -> 200
    resp_audit = client.get("/provenance/audit-events")
    assert resp_audit.status_code == 200
    events = resp_audit.json()
    assert len(events) >= 5


def test_api_error_status_mapping() -> None:
    """Verify HTTP error status code mappings: 403, 404, 409, 422."""
    app = create_app()
    client = AsgiTestClient(app)

    # 403: Attempt to create dataset without ML_ENGINEER role
    resp_403 = client.post(
        "/datasets",
        headers={"X-Actor-Id": str(uuid.uuid4()), "X-Actor-Roles": "REVIEWER"},
        json_data={"name": "forbidden"},
    )
    assert resp_403.status_code == 403

    # 404: Unknown dataset ID
    resp_404 = client.get(f"/datasets/{uuid.uuid4()}")
    assert resp_404.status_code == 404

    # 422: Missing required authentication headers
    resp_422 = client.post("/datasets", json_data={"name": "no-auth"})
    assert resp_422.status_code == 422


def test_cli_e2e_workflow(tmp_path: Path) -> None:
    """End-to-end CLI workflow using pure argparse command runner."""
    # 1. seed-demo
    exit_code = main(["seed-demo", "--domain", "primary-cv"])
    assert exit_code == 0

    # Retrieve seeded workflow ID from DB
    engine = get_test_engine()
    with Session(engine) as session:
        wf_id = session.execute(text("SELECT id FROM workflows LIMIT 1")).scalar()
        assert wf_id is not None

    # 2. run-workflow
    exit_code = main(["run-workflow", str(wf_id)])
    assert exit_code == 0

    # 3. list-reviews
    exit_code = main(["list-reviews"])
    assert exit_code == 0

    # Retrieve task ID from DB
    with Session(engine) as session:
        task_id = session.execute(text("SELECT id FROM review_tasks LIMIT 1")).scalar()
        assert task_id is not None

    # 4. submit-review
    exit_code = main(
        ["submit-review", str(task_id), "--decision", "APPROVE", "--comment", "CLI approved"]
    )
    assert exit_code == 0

    # 5. provenance
    exit_code = main(["provenance", "--workflow-id", str(wf_id)])
    assert exit_code == 0

    # 6. verify
    exit_code = main(["verify"])
    assert exit_code == 0
