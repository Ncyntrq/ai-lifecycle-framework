"""FastAPI main application entrypoint for AI Lifecycle Framework.

Includes all domain routers and registers centralized error handlers.
Preserves the architecture rule:
API layer NEVER imports .models or .repository.
"""

from __future__ import annotations

from collections.abc import Callable
from http import HTTPStatus
from typing import Annotated, Any

from fastapi import Depends, FastAPI, status
from fastapi.responses import JSONResponse

from ai_lifecycle.api.dependencies import get_readiness_checker
from ai_lifecycle.api.error_handlers import register_error_handlers
from ai_lifecycle.api.routers import (
    auth,
    dataset_versions,
    datasets,
    plugins,
    provenance,
    quality_gate_policies,
    review_tasks,
    workflows,
)
from ai_lifecycle.api.schemas import ErrorResponse, ReadinessResponse
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.infrastructure.database import DatabaseReadinessResult

DEFAULT_ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    status.HTTP_401_UNAUTHORIZED: {"model": ErrorResponse},
    status.HTTP_403_FORBIDDEN: {"model": ErrorResponse},
    status.HTTP_404_NOT_FOUND: {"model": ErrorResponse},
    status.HTTP_409_CONFLICT: {"model": ErrorResponse},
    int(HTTPStatus.UNPROCESSABLE_ENTITY): {"model": ErrorResponse},
    status.HTTP_500_INTERNAL_SERVER_ERROR: {"model": ErrorResponse},
}


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="P0 AI Lifecycle Framework API",
        swagger_ui_parameters={"defaultModelsExpandDepth": -1},
    )

    # Register centralized exception handlers
    register_error_handlers(app)

    # Include thin API routers with unified ErrorResponse OpenAPI contract
    app.include_router(auth.auth_router, responses=DEFAULT_ERROR_RESPONSES)
    app.include_router(auth.users_router, responses=DEFAULT_ERROR_RESPONSES)
    app.include_router(datasets.router, responses=DEFAULT_ERROR_RESPONSES)
    app.include_router(dataset_versions.router, responses=DEFAULT_ERROR_RESPONSES)
    app.include_router(plugins.router, responses=DEFAULT_ERROR_RESPONSES)
    app.include_router(quality_gate_policies.router, responses=DEFAULT_ERROR_RESPONSES)
    app.include_router(workflows.router, responses=DEFAULT_ERROR_RESPONSES)
    app.include_router(review_tasks.router, responses=DEFAULT_ERROR_RESPONSES)
    app.include_router(provenance.router, responses=DEFAULT_ERROR_RESPONSES)

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "environment": settings.app_env,
        }

    @app.get(
        "/ready",
        tags=["system"],
        response_model=ReadinessResponse,
        responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": ReadinessResponse}},
    )
    def ready(
        readiness_checker: Annotated[
            Callable[[], DatabaseReadinessResult], Depends(get_readiness_checker)
        ],
    ) -> ReadinessResponse | JSONResponse:
        result = readiness_checker()
        if result.database_connected and result.schema_current:
            return ReadinessResponse(
                status="ready",
                database="ok",
                alembic_current=list(result.alembic_current),
                alembic_heads=list(result.alembic_expected_heads),
                schema_current=True,
            )
        payload = ReadinessResponse(
            status="not_ready",
            database="unavailable" if not result.database_connected else "schema_drift",
            alembic_current=list(result.alembic_current),
            alembic_heads=list(result.alembic_expected_heads),
            schema_current=False,
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=payload.model_dump(mode="json"),
        )

    return app


app = create_app()
