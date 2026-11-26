"""Unit tests for MIG-03 migrations/env.py offline mode, logging preservation, and alembic.ini."""

from __future__ import annotations

import configparser
import importlib.util
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import alembic.config
import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
ENV_PY_PATH = REPO_ROOT / "migrations" / "env.py"
ALEMBIC_INI_PATH = REPO_ROOT / "alembic.ini"


def _load_env_module(
    monkeypatch: pytest.MonkeyPatch,
    *,
    offline_mode: bool,
    config_file_name: str | None = "alembic.ini",
) -> tuple[Any, dict[str, Any], list[dict[str, Any]]]:
    import alembic.context as alembic_context

    from ai_lifecycle.infrastructure.config import get_settings

    get_settings.cache_clear()

    configured: dict[str, Any] = {}
    file_config_calls: list[dict[str, Any]] = []

    class _Tx:
        def __enter__(self) -> None:
            return None

        def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
            return None

    def fake_configure(**kwargs: Any) -> None:
        configured.update(kwargs)

    def fake_file_config(fname: str, **kwargs: Any) -> None:
        file_config_calls.append({"fname": fname, **kwargs})

    monkeypatch.setattr(
        alembic_context,
        "config",
        SimpleNamespace(config_file_name=config_file_name, config_ini_section="alembic"),
        raising=False,
    )
    monkeypatch.setattr(alembic_context, "is_offline_mode", lambda: offline_mode, raising=False)
    monkeypatch.setattr(alembic_context, "configure", fake_configure, raising=False)
    monkeypatch.setattr(alembic_context, "begin_transaction", lambda: _Tx(), raising=False)
    monkeypatch.setattr(alembic_context, "run_migrations", lambda: None, raising=False)
    monkeypatch.setattr("logging.config.fileConfig", fake_file_config)

    spec = importlib.util.spec_from_file_location("_test_migrations_env", ENV_PY_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, configured, file_config_calls


def test_mig03_alembic_ini_has_no_active_placeholder_url() -> None:
    parser = configparser.ConfigParser()
    parser.read(ALEMBIC_INI_PATH, encoding="utf-8")
    assert "sqlalchemy.url" not in parser["alembic"]
    cfg = alembic.config.Config(str(ALEMBIC_INI_PATH))
    assert cfg.get_main_option("sqlalchemy.url") is None


def test_mig03_offline_mode_uses_postgresql_dialect_without_database_url_and_preserves_loggers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    _, configured, file_config_calls = _load_env_module(monkeypatch, offline_mode=True)

    assert len(file_config_calls) == 1
    assert file_config_calls[0]["disable_existing_loggers"] is False
    assert configured["dialect_name"] == "postgresql"
    assert "url" not in configured
    assert configured["literal_binds"] is True


def test_mig03_offline_mode_honors_database_url_when_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from ai_lifecycle.infrastructure.config import get_settings

    monkeypatch.setenv("DATABASE_URL", "postgresql+pg8000://user:pass@localhost:5432/testdb")
    try:
        _, configured, _ = _load_env_module(monkeypatch, offline_mode=True)
    finally:
        monkeypatch.delenv("DATABASE_URL", raising=False)
        get_settings.cache_clear()

    assert configured["url"] == "postgresql+pg8000://user:pass@localhost:5432/testdb"
    assert "dialect_name" not in configured


def test_mig03_online_mode_still_fails_closed_without_database_url(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        _load_env_module(monkeypatch, offline_mode=False)
