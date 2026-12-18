from fastapi import FastAPI
from fastapi.routing import APIRoute

from ai_lifecycle.api.main import create_app

EXPECTED_OPERATIONS: frozenset[tuple[str, str]] = frozenset(
    {
        # Auth & Users (6)
        ("POST", "/auth/login"),
        ("POST", "/auth/logout"),
        ("GET", "/auth/me"),
        ("GET", "/users"),
        ("POST", "/users"),
        ("PATCH", "/users/{user_id}"),
        # System (2)
        ("GET", "/health"),
        ("GET", "/ready"),
        # Datasets (5)
        ("POST", "/datasets"),
        ("GET", "/datasets"),
        ("GET", "/datasets/{dataset_id}"),
        ("GET", "/datasets/{dataset_id}/versions"),
        ("POST", "/datasets/{dataset_id}/versions/upload"),
        # Dataset Versions (2)
        ("POST", "/dataset-versions"),
        ("GET", "/dataset-versions/{dataset_version_id}"),
        # Plugins (8)
        ("POST", "/plugins"),
        ("GET", "/plugins"),
        ("GET", "/plugins/available"),
        ("POST", "/plugins/inspect"),
        ("GET", "/plugins/{plugin_registration_id}"),
        ("GET", "/plugins/{plugin_registration_id}/recommended-policy"),
        ("POST", "/plugins/{plugin_registration_id}/enable"),
        ("POST", "/plugins/{plugin_registration_id}/disable"),
        # Quality Gate Policies (4)
        ("POST", "/quality-gate-policies"),
        ("GET", "/quality-gate-policies"),
        ("GET", "/quality-gate-policies/{policy_id}"),
        ("POST", "/quality-gate-policies/{policy_id}/disable"),
        # Workflows (8)
        ("POST", "/workflows"),
        ("GET", "/workflows"),
        ("GET", "/workflows/{workflow_id}"),
        ("POST", "/workflows/{workflow_id}/start"),
        ("POST", "/workflows/{workflow_id}/run"),
        ("POST", "/workflows/{workflow_id}/run-async"),
        ("GET", "/workflows/{workflow_id}/job"),
        ("GET", "/workflows/{workflow_id}/stage"),
        # Review Tasks (4)
        ("GET", "/review-tasks"),
        ("GET", "/review-tasks/{review_task_id}"),
        ("GET", "/review-tasks/{review_task_id}/detail"),
        ("POST", "/review-tasks/{review_task_id}/decisions"),
        # Provenance & Audit (4)
        ("GET", "/provenance/workflows/{workflow_id}"),
        ("GET", "/provenance/models/{model_version_id}"),
        ("GET", "/provenance/review-decisions/{review_decision_id}"),
        ("GET", "/provenance/audit-events"),
    }
)


def test_create_app_registers_all_43_operations_and_openapi_schemas() -> None:
    app = create_app()

    assert isinstance(app, FastAPI)
    assert app.title == "AI Lifecycle Framework"
    assert any(isinstance(route, APIRoute) and route.path == "/health" for route in app.routes)
    assert any(isinstance(route, APIRoute) and route.path == "/ready" for route in app.routes)

    schema = app.openapi()
    registered: set[tuple[str, str]] = {
        (method.upper(), path)
        for path, operations in schema["paths"].items()
        for method in operations
        if method.lower() in {"get", "post", "put", "patch", "delete"}
    }

    assert len(EXPECTED_OPERATIONS) == 43
    assert registered == EXPECTED_OPERATIONS

    components_schemas = schema["components"]["schemas"]
    assert "ErrorResponse" in components_schemas
    assert "ReadinessResponse" in components_schemas
    assert "LifecycleConfigRequest" in components_schemas
    assert "RecommendedQualityGatePolicyResponse" in components_schemas
    assert "/ready" in schema["paths"]
    assert "/workflows" in schema["paths"]
    assert "/review-tasks/{review_task_id}/detail" in schema["paths"]
    assert "/quality-gate-policies/{policy_id}/disable" in schema["paths"]

    dataset_get_responses = schema["paths"]["/datasets"]["get"]["responses"]
    for code in ("403", "404", "409", "422", "500"):
        assert code in dataset_get_responses
