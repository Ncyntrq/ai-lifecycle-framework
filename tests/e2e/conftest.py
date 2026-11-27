"""Pytest fixtures for E2E qualification scenarios on dedicated test DB."""

from __future__ import annotations

import os
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

INTEGRATION_DIR = str(Path(__file__).resolve().parents[1] / "integration")
if INTEGRATION_DIR not in sys.path:
    sys.path.insert(0, INTEGRATION_DIR)

from database_target_guard import (  # noqa: E402
    MIGRATION_DATABASE,
    UnsafeTestDatabaseTarget,
    configured_test_target,
    get_test_engine,
)

from ai_lifecycle.infrastructure.config import get_settings  # noqa: E402
from ai_lifecycle.infrastructure.database import clear_database_caches  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def dedicated_test_target() -> None:
    """Ensure tests run strictly against authorized dedicated test database."""
    get_settings.cache_clear()
    clear_database_caches()
    try:
        configured_test_target(
            migration=os.environ.get("AI_LIFECYCLE_M2_MIGRATION_OPT_IN") == MIGRATION_DATABASE
        )
    except UnsafeTestDatabaseTarget as error:
        pytest.fail(str(error), pytrace=False)


@pytest.fixture
def db_session() -> Iterator[Session]:
    with Session(
        bind=get_test_engine(),
        expire_on_commit=False,
    ) as session:
        try:
            yield session
        finally:
            session.rollback()
