from collections.abc import Callable, Iterator
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from alembic.config import Config as AlembicConfig
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from ai_lifecycle.infrastructure.config import get_settings

type DatabaseSession = Session


@dataclass(frozen=True, slots=True)
class DatabaseReadinessResult:
    """Sanitized read-only database connectivity and Alembic head parity result."""

    database_connected: bool
    alembic_current: tuple[str, ...]
    alembic_expected_heads: tuple[str, ...]
    schema_current: bool
    error: str | None = None


class Base(DeclarativeBase):
    pass


def create_database_engine(database_url: str) -> Engine:
    return create_engine(
        database_url,
        pool_pre_ping=True,
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(
        bind=engine,
        class_=Session,
        expire_on_commit=False,
    )


@lru_cache
def get_engine() -> Engine:
    settings = get_settings()

    if settings.database_url is None:
        raise RuntimeError("DATABASE_URL is required for database access")

    return create_database_engine(settings.database_url)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return create_session_factory(get_engine())


def clear_database_caches() -> None:
    """Clear cached SQLAlchemy engine and session factory singletons."""
    get_session_factory.cache_clear()
    get_engine.cache_clear()


def get_session() -> Iterator[Session]:
    session_factory = get_session_factory()

    with session_factory() as session:
        yield session


def get_expected_alembic_heads(alembic_ini_path: Path | None = None) -> tuple[str, ...]:
    """Read expected Alembic head revision(s) from alembic.ini without DB access."""
    if alembic_ini_path is not None:
        ini_path = alembic_ini_path
    else:
        repo_candidate = Path(__file__).resolve().parents[3] / "alembic.ini"
        ini_path = repo_candidate if repo_candidate.is_file() else Path("alembic.ini")

    if not ini_path.is_file():
        raise FileNotFoundError(f"Alembic configuration not found: {ini_path}")

    cfg = AlembicConfig(str(ini_path))
    script_loc = cfg.get_main_option("script_location")
    if script_loc is not None and not Path(script_loc).is_absolute():
        resolved_loc = ini_path.resolve().parent / script_loc
        if resolved_loc.is_dir():
            cfg.set_main_option("script_location", str(resolved_loc))

    script = ScriptDirectory.from_config(cfg)
    return tuple(sorted(str(head) for head in script.get_heads()))


def check_database_readiness(
    alembic_ini_path: Path | None = None,
    *,
    session_factory: Callable[[], Session] | None = None,
) -> DatabaseReadinessResult:
    """Verify read-only DB connectivity (SELECT 1 first) and exact Alembic head parity."""
    try:
        expected_heads = get_expected_alembic_heads(alembic_ini_path)
    except Exception:
        return DatabaseReadinessResult(
            database_connected=False,
            alembic_current=(),
            alembic_expected_heads=(),
            schema_current=False,
            error="Alembic migration metadata unavailable",
        )

    try:
        factory = session_factory if session_factory is not None else get_session_factory()
        session = factory()
    except Exception:
        return DatabaseReadinessResult(
            database_connected=False,
            alembic_current=(),
            alembic_expected_heads=expected_heads,
            schema_current=False,
            error="Database connectivity check failed",
        )

    try:
        # Step A: Prove read-only DB connectivity FIRST (avoids PostgreSQL InFailedSqlTransaction).
        try:
            session.execute(text("SET TRANSACTION READ ONLY"))
            session.execute(text("SELECT 1")).scalar()
        except Exception:
            return DatabaseReadinessResult(
                database_connected=False,
                alembic_current=(),
                alembic_expected_heads=expected_heads,
                schema_current=False,
                error="Database connectivity check failed",
            )

        # Step B: Query alembic_version SECOND; missing table keeps database_connected=True.
        try:
            rows = session.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
        except Exception:
            return DatabaseReadinessResult(
                database_connected=True,
                alembic_current=(),
                alembic_expected_heads=expected_heads,
                schema_current=False,
                error="Alembic version table unavailable or unreadable",
            )

        # Step C: Exact head parity.
        current = tuple(sorted(str(value) for value in rows if value is not None))
        schema_current = bool(expected_heads) and current == expected_heads
        return DatabaseReadinessResult(
            database_connected=True,
            alembic_current=current,
            alembic_expected_heads=expected_heads,
            schema_current=schema_current,
            error=None
            if schema_current
            else "Database schema revision does not match expected Alembic head",
        )
    finally:
        try:
            session.rollback()
        except Exception:
            pass
        try:
            session.close()
        except Exception:
            pass
