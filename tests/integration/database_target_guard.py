"""Test-only database admission; no application default or implicit target permission."""

import ipaddress
import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, NoReturn

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import URL, make_url

from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.infrastructure.database import get_engine as application_engine

TEST_DATABASE = "ai_lifecycle_m2_test"
MIGRATION_DATABASE = "ai_lifecycle_m2_migration_test"
TARGET_VARIABLE = "AI_LIFECYCLE_TEST_DATABASE_TARGET"


class UnsafeTestDatabaseTarget(RuntimeError):
    """A sanitized failure raised before an unauthorized test connection."""


@dataclass(frozen=True)
class TestDatabaseTarget:
    url: URL = field(repr=False)
    address: ipaddress.IPv4Address | ipaddress.IPv6Address
    migration: bool


def _reject(code: str) -> NoReturn:
    raise UnsafeTestDatabaseTarget("Database-test safety: " + code) from None


def _url(value: str | URL) -> URL:
    try:
        return make_url(value)
    except Exception:
        _reject("malformed database configuration")


def validate_test_target(
    environment: Mapping[str, str] | None = None, *, migration: bool = False
) -> TestDatabaseTarget:
    """Validate explicit process-local intent before settings, engine or connection access."""
    env = os.environ if environment is None else environment
    target = env.get(TARGET_VARIABLE, "")
    if not target:
        _reject("explicit dedicated test target required")
    database = MIGRATION_DATABASE if migration else TEST_DATABASE
    if target != "localhost:55432/" + database:
        _reject("unsupported or mismatched dedicated test target")
    if env.get("APP_ENV") != "test":
        _reject("explicit test environment required")
    raw_url = env.get("DATABASE_URL", "")
    if not raw_url:
        _reject("explicit database configuration required")
    url = _url(raw_url)
    try:
        identity = (url.drivername, url.host, url.port, url.database)
    except Exception:
        _reject("malformed database identity")
    if identity != ("postgresql+pg8000", "localhost", 55432, database) or url.query:
        _reject("selected database does not match the dedicated test target")
    try:
        address = ipaddress.ip_address(env.get("AI_LIFECYCLE_M2_SERVER_ADDRESS", ""))
    except ValueError:
        _reject("explicit expected server address required")
    if migration and (
        env.get("AI_LIFECYCLE_M2_MIGRATION_OPT_IN") != MIGRATION_DATABASE
        or env.get("AI_LIFECYCLE_M2_CREATED_THIS_RUN") != MIGRATION_DATABASE
    ):
        _reject("existing disposable migration proofs required")
    return TestDatabaseTarget(url, address, migration)


def configured_test_target(*, migration: bool = False) -> TestDatabaseTarget:
    target = validate_test_target(migration=migration)
    try:
        settings = get_settings()
        matches = settings.app_env == "test" and _url(settings.database_url or "") == target.url
    except Exception:
        _reject("application settings could not be safely reconciled")
    if not matches:
        _reject("cached application settings differ from the approved test configuration")
    return target


def _verify_engine(engine: Engine, target: TestDatabaseTarget) -> None:
    """Probe only an admitted target, read-only, before returning any write-capable engine."""
    if engine.url != target.url:
        _reject("engine differs from the approved test configuration")
    try:
        with engine.connect() as connection, connection.begin():
            connection.exec_driver_sql("SET TRANSACTION READ ONLY")
            identity = connection.execute(
                text("SELECT current_database(), host(inet_server_addr()), inet_server_port()")
            ).one()
            if (
                identity[0] != target.url.database
                or ipaddress.ip_address(identity[1]) != target.address
                or identity[2] != 5432
            ):
                _reject("actual test server identity mismatch")
            if not target.migration and connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalars().all() != ["b62f4e9a730c"]:
                _reject("test migration revision mismatch")
    except UnsafeTestDatabaseTarget:
        raise
    except Exception:
        _reject("read-only test server verification failed")


def get_test_engine() -> Engine:
    """Guard cached application-engine users, including observers and worker threads."""
    target = configured_test_target()
    engine = application_engine()
    _verify_engine(engine, target)
    return engine


def create_test_engine(*, migration: bool = False, **kwargs: Any) -> Engine:
    """Guard independent engines; retain each fixture's pool and connection options."""
    target = configured_test_target(migration=migration)
    engine = create_engine(target.url, **kwargs)
    try:
        _verify_engine(engine, target)
    except Exception:
        engine.dispose()
        raise
    return engine
