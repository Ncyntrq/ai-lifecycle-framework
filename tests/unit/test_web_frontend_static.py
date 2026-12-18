"""Static verification of the multi-file Web App frontend and Docker deployment stack."""

from __future__ import annotations

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
WEB_DIR = REPO_ROOT / "web"


def test_web_frontend_files_structure_and_security() -> None:
    index_html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    styles_css = (WEB_DIR / "styles.css").read_text(encoding="utf-8")
    api_js = (WEB_DIR / "api.js").read_text(encoding="utf-8")
    app_js = (WEB_DIR / "app.js").read_text(encoding="utf-8")

    # Icon-only dark/light toggle present
    assert 'id="toggle-theme-btn"' in index_html
    assert "btn-icon-only" in index_html
    assert "data-theme" in styles_css
    assert "localStorage" in app_js

    # Zero external CDN references and zero client-spoofed gateway headers
    for content in (index_html, styles_css, api_js, app_js):
        assert not re.search(r"https?://", content)
        assert "X-Actor-Id" not in content
        assert "X-Actor-Roles" not in content

    # Core P1 API integration present
    assert 'const API_PREFIX = "/api"' in api_js
    assert 'credentials: "same-origin"' in api_js
    for endpoint in (
        "/auth/login",
        "/auth/logout",
        "/auth/me",
        "/plugins/available",
        "/plugins/inspect",
        "/versions/upload",
        "/run-async",
        "/job",
    ):
        assert endpoint in api_js

    # Role-based UI gating present
    for role in ("ADMIN", "ML_ENGINEER", "REVIEWER"):
        assert role in index_html
        assert role in app_js


def test_docker_and_nginx_deployment_configs() -> None:
    dockerfile = (REPO_ROOT / "Dockerfile").read_text(encoding="utf-8")
    nginx_conf = (REPO_ROOT / "deploy" / "nginx.conf").read_text(encoding="utf-8")
    compose_yml = (REPO_ROOT / "docker-compose.webapp.yml").read_text(encoding="utf-8")
    start_ps1 = (REPO_ROOT / "scripts" / "start_webapp.ps1").read_text(encoding="utf-8")

    assert "FROM python:3.12-slim" in dockerfile
    assert "ai_lifecycle.api.main:app" in dockerfile

    assert "proxy_pass http://api:8000/" in nginx_conf
    assert 'proxy_set_header X-Actor-Id ""' in nginx_conf
    assert 'proxy_set_header X-Actor-Roles ""' in nginx_conf
    assert "client_max_body_size 60m" in nginx_conf

    assert "AUTH_MODE: jwt" in compose_yml
    assert "ai_lifecycle.worker" in compose_yml
    assert "alembic upgrade head" in compose_yml
    assert "proxy:" in compose_yml

    assert "bootstrap-admin" in start_ps1
    assert "docker-compose.webapp.yml" in start_ps1
