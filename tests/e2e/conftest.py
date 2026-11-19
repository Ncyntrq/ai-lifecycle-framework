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
    get_test_engine,
    validate_test_target,
)


@pytest.fixture(scope="session", autouse=True)
def dedicated_test_target() -> None:
    """Ensure tests run strictly against authorized dedicated test database."""
    try:
        validate_test_target(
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
