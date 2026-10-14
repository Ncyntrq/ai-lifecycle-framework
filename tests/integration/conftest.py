import os
from collections.abc import Iterator

import pytest
from sqlalchemy.orm import Session

from database_target_guard import (
    MIGRATION_DATABASE,
    UnsafeTestDatabaseTarget,
    get_test_engine,
    validate_test_target,
)


@pytest.fixture(scope="session", autouse=True)
def dedicated_test_target() -> None:
    """Direct pytest admission; the engine gateways also check every engine access."""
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
