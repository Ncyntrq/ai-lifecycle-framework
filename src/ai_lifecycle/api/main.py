"""FastAPI main application entrypoint for AI Lifecycle Framework.

Includes all domain routers and registers centralized error handlers.
Preserves the architecture rule:
API layer NEVER imports .models or .repository.
"""

from __future__ import annotations

from fastapi import FastAPI

from ai_lifecycle.api.error_handlers import register_error_handlers
from ai_lifecycle.api.routers import (
    dataset_versions,
    datasets,
    plugins,
    provenance,
    quality_gate_policies,
    review_tasks,
    workflows,
)
from ai_lifecycle.infrastructure.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="P0 AI Lifecycle Framework API",
    )

    # Register centralized exception handlers
    register_error_handlers(app)

    # Include thin API routers
    app.include_router(datasets.router)
    app.include_router(dataset_versions.router)
    app.include_router(plugins.router)
    app.include_router(quality_gate_policies.router)
    app.include_router(workflows.router)
    app.include_router(review_tasks.router)
    app.include_router(provenance.router)

    @app.get("/health", tags=["system"])
    def health() -> dict[str, str]:
        return {
            "status": "ok",
            "environment": settings.app_env,
        }

    return app


app = create_app()
