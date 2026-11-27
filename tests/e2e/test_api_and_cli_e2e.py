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

import hashlib
import json
import os
import subprocess
import sys
import uuid
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from database_target_guard import get_test_engine
from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from _asgi_client import AsgiTestClient
from ai_lifecycle.api.dependencies import get_artifact_store, get_dataset_query_service
from ai_lifecycle.api.main import create_app
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher

PRIMARY_CV_REF = "python://ai_lifecycle_plugins.primary_cv_v1_0_1:plugin"
SECONDARY_DETECTION_REF = "python://ai_lifecycle_plugins.secondary_detection_v1_0_2:plugin"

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
def isolated_artifact_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """Isolate ARTIFACT_ROOT inside tmp_path so E2E never writes to repo var/artifacts."""
    artifact_root = tmp_path / "artifacts"
    artifact_root.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("ARTIFACT_ROOT", str(artifact_root))
    get_settings.cache_clear()
    get_artifact_store.cache_clear()
    try:
        yield artifact_root
    finally:
        get_settings.cache_clear()
        get_artifact_store.cache_clear()


@pytest.fixture(autouse=True)
def clean_database_before_and_after() -> Iterator[None]:
    engine = get_test_engine()
    _clean_tables(engine)
    yield
    _clean_tables(engine)
    post_counts = _count_rows(engine)
    for table_name, count in post_counts.items():
        assert count == 0, f"Postflight check failed: table {table_name} has {count} rows left!"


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

    # 0. GET /ready -> 200 (public readiness probe)
    resp_ready = client.get("/ready")
    assert resp_ready.status_code == 200
    assert resp_ready.json()["status"] == "ready"
    assert resp_ready.json()["schema_current"] is True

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
            "version": "1.0.1",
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

    # Bounded paginated list endpoints
    assert len(client.get("/datasets", headers=ENGINEER_HEADERS).json()) == 1
    assert len(client.get("/plugins", headers=ENGINEER_HEADERS).json()) == 1
    assert len(client.get("/quality-gate-policies", headers=ENGINEER_HEADERS).json()) == 1
    assert len(client.get("/workflows", headers=ENGINEER_HEADERS).json()) == 1

    # 6. POST /workflows/{id}/run -> 200 (outcome WAITING_FOR_REVIEW)
    resp_run = client.post(f"/workflows/{workflow_id}/run", headers=ENGINEER_HEADERS)
    assert resp_run.status_code == 200
    outcome = resp_run.json()
    assert outcome["final_state"] == "WAITING_FOR_REVIEW"
    assert outcome["stage_reached"] == "WAITING_FOR_REVIEW"

    # 7. GET /workflows/{id}/stage -> 200
    resp_stage = client.get(f"/workflows/{workflow_id}/stage", headers=ENGINEER_HEADERS)
    assert resp_stage.status_code == 200
    assert resp_stage.json()["display_stage"] == "WAITING_FOR_REVIEW"

    # 8. GET /review-tasks & GET /review-tasks/{id}/detail -> 200
    resp_reviews = client.get("/review-tasks", headers=REVIEWER_HEADERS)
    assert resp_reviews.status_code == 200
    reviews = resp_reviews.json()
    assert len(reviews) == 1
    task_id = reviews[0]["id"]

    resp_detail = client.get(f"/review-tasks/{task_id}/detail", headers=REVIEWER_HEADERS)
    assert resp_detail.status_code == 200
    assert resp_detail.json()["workflow_id"] == workflow_id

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
    resp_prov = client.get(f"/provenance/workflows/{workflow_id}", headers=ENGINEER_HEADERS)
    assert resp_prov.status_code == 200
    dag = resp_prov.json()
    assert dag["workflow"]["state"] == "APPROVED"
    assert dag["validation_result"]["valid"] is True
    assert dag["review_decision"]["decision"] == "APPROVE"

    # 11. GET /provenance/audit-events -> 200 (observes Core-emitted admin & lifecycle events)
    resp_audit = client.get("/provenance/audit-events", headers=ENGINEER_HEADERS)
    assert resp_audit.status_code == 200
    events = resp_audit.json()
    assert len(events) >= 5
    event_types = {ev["event_type"] for ev in events}
    assert {
        "DATASET_REGISTERED",
        "DATASET_VERSION_CREATED",
        "PLUGIN_REGISTERED",
        "QUALITY_GATE_POLICY_REGISTERED",
        "WORKFLOW_CREATED",
    }.issubset(event_types)

    # 12. POST /quality-gate-policies/{id}/disable -> 200
    resp_disable = client.post(f"/quality-gate-policies/{policy_id}/disable", headers=ADMIN_HEADERS)
    assert resp_disable.status_code == 200
    assert resp_disable.json()["status"] == "DISABLED"


def test_api_negative_outcomes_gate_failed_and_rejected_return_200(tmp_path: Path) -> None:
    """Negative outcomes (GATE_FAILED, REJECTED) return HTTP 200 with structured DTOs."""
    app = create_app()
    client = AsgiTestClient(app)

    ds_id = client.post(
        "/datasets",
        headers=ENGINEER_HEADERS,
        json_data={"name": "e2e-neg-ds", "description": "neg"},
    ).json()["id"]
    manifest_path, cid = _write_mini_dataset(tmp_path / "neg_data")
    ver_id = client.post(
        "/dataset-versions",
        headers=ENGINEER_HEADERS,
        json_data={
            "dataset_id": ds_id,
            "manifest_ref": str(manifest_path.resolve()),
            "content_identity": cid,
        },
    ).json()["id"]
    plug_id = client.post(
        "/plugins",
        headers=ADMIN_HEADERS,
        json_data={
            "plugin_id": "primary-cv-classifier",
            "version": "1.0.1",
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
    ).json()["id"]

    # Case 1: Impossible threshold -> GATE_FAILED HTTP 200
    strict_pol_id = client.post(
        "/quality-gate-policies",
        headers=ADMIN_HEADERS,
        json_data={
            "policy_key": f"strict-gate-{uuid.uuid4()}",
            "version": "1.0.0",
            "source_plugin_registration_id": plug_id,
            "conditions": [{"metric": "accuracy", "operator": ">", "threshold": 1.0}],
            "combination_rule": "ALL",
        },
    ).json()["id"]
    wf_gate = client.post(
        "/workflows",
        headers=ENGINEER_HEADERS,
        json_data={
            "source_dataset_version_id": ver_id,
            "evaluation_dataset_version_id": ver_id,
            "plugin_registration_id": plug_id,
            "quality_gate_policy_id": strict_pol_id,
            "lifecycle_config": {"preprocessing_enabled": True},
        },
    ).json()["id"]
    resp_gate = client.post(f"/workflows/{wf_gate}/run", headers=ENGINEER_HEADERS)
    assert resp_gate.status_code == 200
    assert resp_gate.json()["final_state"] == "GATE_FAILED"

    # Case 2: Passing gate + REJECT review decision -> REJECTED HTTP 200
    pass_pol_id = client.post(
        "/quality-gate-policies",
        headers=ADMIN_HEADERS,
        json_data={
            "policy_key": f"pass-gate-{uuid.uuid4()}",
            "version": "1.0.0",
            "source_plugin_registration_id": plug_id,
            "conditions": [{"metric": "accuracy", "operator": ">=", "threshold": 0.5}],
            "combination_rule": "ALL",
        },
    ).json()["id"]
    wf_rej = client.post(
        "/workflows",
        headers=ENGINEER_HEADERS,
        json_data={
            "source_dataset_version_id": ver_id,
            "evaluation_dataset_version_id": ver_id,
            "plugin_registration_id": plug_id,
            "quality_gate_policy_id": pass_pol_id,
            "lifecycle_config": {"preprocessing_enabled": True},
        },
    ).json()["id"]
    resp_run = client.post(f"/workflows/{wf_rej}/run", headers=ENGINEER_HEADERS)
    assert resp_run.status_code == 200
    assert resp_run.json()["final_state"] == "WAITING_FOR_REVIEW"
    task_id = client.get("/review-tasks", headers=REVIEWER_HEADERS).json()[0]["id"]
    resp_rej = client.post(
        f"/review-tasks/{task_id}/decisions",
        headers=REVIEWER_HEADERS,
        json_data={"decision": "REJECT", "comment": "Rejected in E2E"},
    )
    assert resp_rej.status_code == 200
    assert resp_rej.json()["workflow"]["state"] == "REJECTED"


def test_api_error_status_mapping() -> None:
    """Verify HTTP error status code mappings: 403, 404, 409, 422, and sanitized 500."""
    app = create_app()
    client = AsgiTestClient(app)

    # 403: Attempt to create dataset without ML_ENGINEER role
    resp_403 = client.post(
        "/datasets",
        headers={"X-Actor-Id": str(uuid.uuid4()), "X-Actor-Roles": "REVIEWER"},
        json_data={"name": "forbidden"},
    )
    assert resp_403.status_code == 403

    # 404: Unknown dataset ID (authenticated per W2E-D1 Option A)
    resp_404 = client.get(f"/datasets/{uuid.uuid4()}", headers=ENGINEER_HEADERS)
    assert resp_404.status_code == 404

    # 409: Duplicate quality gate policy registration
    policy_payload = {
        "policy_key": f"dup-policy-{uuid.uuid4()}",
        "version": "1.0.0",
        "conditions": [{"metric": "accuracy", "operator": ">=", "threshold": 0.8}],
        "combination_rule": "ALL",
    }
    assert (
        client.post(
            "/quality-gate-policies", headers=ADMIN_HEADERS, json_data=policy_payload
        ).status_code
        == 201
    )
    resp_409 = client.post(
        "/quality-gate-policies", headers=ADMIN_HEADERS, json_data=policy_payload
    )
    assert resp_409.status_code == 409
    assert resp_409.json()["error_code"] == "DuplicateQualityGatePolicyError"

    # 422: Missing required authentication headers (POST & business GET)
    resp_422 = client.post("/datasets", json_data={"name": "no-auth"})
    assert resp_422.status_code == 422
    resp_get_422 = client.get("/datasets")
    assert resp_get_422.status_code == 422

    # 500: Unhandled internal error returns sanitized ErrorResponse (zero secret leakage)
    err_app = create_app()
    boom_qs = MagicMock()
    boom_qs.list_datasets.side_effect = RuntimeError("SECRET_DB_PASSWORD_SHOULD_NOT_LEAK")
    err_app.dependency_overrides[get_dataset_query_service] = lambda: boom_qs
    err_client = AsgiTestClient(err_app, raise_server_exceptions=False)
    resp_500 = err_client.get("/datasets", headers=ENGINEER_HEADERS)
    assert resp_500.status_code == 500
    assert resp_500.json() == {
        "detail": "Internal server error",
        "error_code": "InternalServerError",
    }
    assert "SECRET_DB_PASSWORD_SHOULD_NOT_LEAK" not in resp_500.text


def test_cli_e2e_workflow(isolated_artifact_root: Path) -> None:
    """End-to-end CLI workflow via real subprocesses asserting exit codes & JSON stdout."""
    child_env = dict(os.environ)
    child_env["ARTIFACT_ROOT"] = str(isolated_artifact_root)
    child_env["PYTHONDONTWRITEBYTECODE"] = "1"

    def run_cli(*args: str) -> dict[str, object]:
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "ai_lifecycle.cli", *args],
            env=child_env,
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, f"CLI {args} failed ({proc.returncode}): {proc.stderr}"
        parsed: dict[str, object] = json.loads(proc.stdout)
        return parsed

    # 1. seed-demo
    seeded = run_cli("seed-demo", "--domain", "primary-cv")
    assert seeded["status"] == "SUCCESS"
    seeded_map = seeded["seeded"]
    assert isinstance(seeded_map, dict)
    wf_id = seeded_map["primary_cv"]["workflow_id"]

    # 2. run-workflow
    run_out = run_cli("run-workflow", str(wf_id))
    assert run_out["final_state"] == "WAITING_FOR_REVIEW"

    # 3. list-reviews
    reviews_out = run_cli("list-reviews")
    assert reviews_out["pending_reviews_count"] == 1
    reviews_list = reviews_out["reviews"]
    assert isinstance(reviews_list, list)
    task_id = reviews_list[0]["id"]

    # 4. submit-review
    submit_out = run_cli(
        "submit-review", str(task_id), "--decision", "APPROVE", "--comment", "CLI approved"
    )
    assert submit_out["status"] == "SUCCESS"
    assert submit_out["workflow_state"] == "APPROVED"

    # 5. provenance
    prov_out = run_cli("provenance", "--workflow-id", str(wf_id))
    assert isinstance(prov_out["workflow"], dict)
    assert prov_out["workflow"]["state"] == "APPROVED"

    # 6. verify
    verify_out = run_cli("verify")
    assert verify_out["status"] == "PASS"
    assert isinstance(verify_out["diagnostics"], dict)
    assert verify_out["diagnostics"]["artifact_root_accessible"] is True
    assert verify_out["diagnostics"]["schema_current"] is True
