from fastapi import FastAPI
from fastapi.routing import APIRoute

from ai_lifecycle.api.main import create_app


def test_create_app() -> None:
    app = create_app()

    assert isinstance(app, FastAPI)
    assert app.title == "AI Lifecycle Framework"
    assert any(isinstance(route, APIRoute) and route.path == "/health" for route in app.routes)
