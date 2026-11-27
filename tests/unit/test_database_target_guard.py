"""Offline safety evidence only: no integration body, driver or network is admitted."""

import ast
import importlib.util
import io
import os
import sys
from collections.abc import Iterator
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from types import ModuleType, SimpleNamespace
from typing import Literal
from unittest.mock import Mock

import pytest
from sqlalchemy.engine import URL, make_url

ROOT = Path(__file__).resolve().parents[2]
INTEGRATION = ROOT / "tests" / "integration"
E2E = ROOT / "tests" / "e2e"


def load_module(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


guard = load_module("database_target_guard", INTEGRATION / "database_target_guard.py")


def valid_environment(*, migration: bool = False) -> dict[str, str]:
    database = guard.MIGRATION_DATABASE if migration else guard.TEST_DATABASE
    result = {
        guard.TARGET_VARIABLE: "localhost:55432/" + database,
        "DATABASE_URL": "postgresql+pg8000://localhost:55432/" + database,
        "APP_ENV": "test",
        "AI_LIFECYCLE_M2_SERVER_ADDRESS": "127.0.0.1",
    }
    if migration:
        result.update(
            AI_LIFECYCLE_M2_MIGRATION_OPT_IN=database,
            AI_LIFECYCLE_M2_CREATED_THIS_RUN=database,
        )
    return result


@pytest.fixture(autouse=True)
def isolated_environment(monkeypatch: pytest.MonkeyPatch) -> Iterator[Mock]:
    for key in (
        guard.TARGET_VARIABLE,
        "DATABASE_URL",
        "APP_ENV",
        "AI_LIFECYCLE_M2_SERVER_ADDRESS",
        "AI_LIFECYCLE_M2_MIGRATION_OPT_IN",
        "AI_LIFECYCLE_M2_CREATED_THIS_RUN",
    ):
        monkeypatch.delenv(key, raising=False)
    for key, value in valid_environment().items():
        monkeypatch.setenv(key, value)
    forbidden = Mock(side_effect=AssertionError("Unexpected real engine or settings access"))
    monkeypatch.setattr(guard, "get_settings", forbidden)
    monkeypatch.setattr(guard, "application_engine", forbidden)
    monkeypatch.setattr(guard, "create_engine", forbidden)
    yield forbidden
    assert forbidden.call_count == 0


@pytest.mark.parametrize(
    ("key", "value"),
    [
        (guard.TARGET_VARIABLE, None),
        (guard.TARGET_VARIABLE, ""),
        (guard.TARGET_VARIABLE, "not-an-endpoint"),
        (guard.TARGET_VARIABLE, "localhost:55432/ai_lifecycle"),
        (guard.TARGET_VARIABLE, "localhost:55432/unapproved_test"),
        (guard.TARGET_VARIABLE, " localhost:55432/" + guard.TEST_DATABASE),
        ("DATABASE_URL", None),
        ("DATABASE_URL", ""),
        ("DATABASE_URL", "malformed"),
        ("DATABASE_URL", "postgresql+pg8000://localhost:bad/" + guard.TEST_DATABASE),
        ("DATABASE_URL", "postgresql+pg8000://localhost:55432/ai_lifecycle"),
        ("DATABASE_URL", "postgresql+pg8000://localhost:55432/another_database"),
        ("DATABASE_URL", "postgresql+pg8000://127.0.0.1:55432/" + guard.TEST_DATABASE),
        ("DATABASE_URL", "postgresql+pg8000://localhost:5432/" + guard.TEST_DATABASE),
        ("DATABASE_URL", "postgresql+pg8000://localhost:55432/" + guard.TEST_DATABASE + "?x=y"),
        ("DATABASE_URL", "sqlite://"),
        ("APP_ENV", None),
        ("APP_ENV", "development"),
        ("AI_LIFECYCLE_M2_SERVER_ADDRESS", None),
        ("AI_LIFECYCLE_M2_SERVER_ADDRESS", "not-an-address"),
    ],
    ids=[
        "missing-intent",
        "blank-intent",
        "malformed-intent",
        "development-intent",
        "unapproved-intent",
        "ambiguous-intent",
        "missing-url",
        "blank-url",
        "malformed-url",
        "malformed-port",
        "development-url",
        "mismatched-url",
        "different-host",
        "different-port",
        "query-override",
        "different-driver",
        "missing-environment",
        "development-environment",
        "missing-server",
        "invalid-server",
    ],
)
def test_rejects_unsafe_configuration_before_engine_access(key: str, value: str | None) -> None:
    env = valid_environment()
    if value is None:
        env.pop(key)
    else:
        env[key] = value
    with pytest.raises(guard.UnsafeTestDatabaseTarget):
        guard.validate_test_target(env)


@pytest.mark.parametrize("migration", [False, True], ids=["persistence", "disposable-migration"])
def test_explicit_approved_configuration_passes_without_connection(migration: bool) -> None:
    target = guard.validate_test_target(valid_environment(migration=migration), migration=migration)
    assert target.url.database == (guard.MIGRATION_DATABASE if migration else guard.TEST_DATABASE)
    assert str(target.address) == "127.0.0.1"


@pytest.mark.parametrize(
    "missing",
    ["AI_LIFECYCLE_M2_MIGRATION_OPT_IN", "AI_LIFECYCLE_M2_CREATED_THIS_RUN"],
)
def test_disposable_target_still_requires_both_existing_proofs(missing: str) -> None:
    env = valid_environment(migration=True)
    env.pop(missing)
    with pytest.raises(guard.UnsafeTestDatabaseTarget):
        guard.validate_test_target(env, migration=True)


@pytest.mark.parametrize(
    ("directory", "filename", "entry"),
    [
        (INTEGRATION, "conftest.py", "db_session"),
        (INTEGRATION, "test_domain_validation.py", "validation_case"),
        (INTEGRATION, "test_workflow_service.py", "get_engine"),
        (INTEGRATION, "test_plugin_registry_service.py", "session"),
        (INTEGRATION, "test_plugin_resolver.py", "session"),
        (INTEGRATION, "test_quality_gate_policy_service.py", "get_engine"),
        (INTEGRATION, "test_preprocessing_service.py", "m2_engine"),
        (
            INTEGRATION,
            "test_preprocessing_migrations.py",
            "test_disposable_migration_parity_preservation_roundtrip",
        ),
        (
            INTEGRATION,
            "test_wp02_migrations.py",
            "test_wp02_disposable_migration_parity_preservation_roundtrip",
        ),
        (INTEGRATION, "test_model_lifecycle_and_training.py", "get_engine"),
        (INTEGRATION, "test_evaluation_and_quality_gate.py", "get_engine"),
        (INTEGRATION, "test_source_preprocessing.py", "enabled_case"),
        (INTEGRATION, "test_human_review.py", "get_engine"),
        (INTEGRATION, "test_audit_and_provenance_integration.py", "get_engine"),
        (
            INTEGRATION,
            "test_wp03_migrations.py",
            "test_wp03_disposable_migration_parity_preservation_roundtrip",
        ),
        (
            INTEGRATION,
            "test_wp05_clean_migration_qualification.py",
            "test_wp05_clean_migration_and_historical_preservation_qualification",
        ),
        (E2E, "conftest.py", "db_session"),
        (E2E, "test_api_and_cli_e2e.py", "clean_database_before_and_after"),
        (E2E, "test_p0_lifecycle_scenarios.py", "clean_database_before_and_after"),
    ],
    ids=[
        "shared",
        "validation",
        "workflow-worker",
        "registry",
        "resolver",
        "policy-observer",
        "M2",
        "migration",
        "wp02-migration",
        "wp02-training",
        "wp02-evaluation",
        "source-preprocessing",
        "human-review",
        "audit-provenance",
        "wp03-migration",
        "wp05-clean-migration",
        "e2e-conftest",
        "e2e-api-cli",
        "e2e-lifecycle",
    ],
)
def test_independent_gateway_cannot_bypass_missing_target(
    monkeypatch: pytest.MonkeyPatch, directory: Path, filename: str, entry: str
) -> None:
    monkeypatch.delenv(guard.TARGET_VARIABLE)
    module = load_module(
        "_offline_" + directory.name + "_" + Path(filename).stem, directory / filename
    )
    function = getattr(module, entry)
    function = getattr(function, "__wrapped__", function)
    with pytest.raises(guard.UnsafeTestDatabaseTarget):
        result = function()
        if hasattr(result, "__next__"):
            next(result)


class FakeConnection:
    def __init__(self, engine: "FakeEngine") -> None:
        self.engine = engine

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, *args: object) -> Literal[False]:
        return False

    def begin(self) -> "FakeConnection":
        return self

    def exec_driver_sql(self, sql: str) -> None:
        self.engine.statements.append(sql)
        assert sql == "SET TRANSACTION READ ONLY"

    def execute(self, sql: object) -> SimpleNamespace:
        statement = str(sql)
        self.engine.statements.append(statement)
        if "current_database" in statement:
            return SimpleNamespace(one=lambda: self.engine.identity)
        assert statement == "SELECT version_num FROM alembic_version"
        return SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: self.engine.revisions))


class FakeEngine:
    def __init__(self, url: URL) -> None:
        self.url = url
        self.identity = (url.database, "127.0.0.1", 5432)
        self.revisions = ["d83e5a17c402"]
        self.statements: list[str] = []
        self.connections = 0
        self.disposed = False

    def connect(self) -> FakeConnection:
        self.connections += 1
        return FakeConnection(self)

    def dispose(self) -> None:
        self.disposed = True


def reconcile_settings(monkeypatch: pytest.MonkeyPatch) -> URL:
    url = make_url(os.environ["DATABASE_URL"])
    monkeypatch.setattr(
        guard, "get_settings", lambda: SimpleNamespace(database_url=url, app_env="test")
    )
    return url


@pytest.mark.parametrize("factory", ["cached", "independent"])
def test_admitted_engine_is_verified_read_only_before_return(
    monkeypatch: pytest.MonkeyPatch, factory: str
) -> None:
    url = reconcile_settings(monkeypatch)
    engine = FakeEngine(url)
    monkeypatch.setattr(guard, "application_engine", lambda: engine)
    monkeypatch.setattr(guard, "create_engine", lambda *a, **k: engine)
    result = guard.get_test_engine() if factory == "cached" else guard.create_test_engine()
    assert result is engine and engine.connections == 1
    assert engine.statements[0] == "SET TRANSACTION READ ONLY"
    assert len(engine.statements) == 3


def test_cached_settings_mismatch_rejected_before_factory(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        guard,
        "get_settings",
        lambda: SimpleNamespace(database_url="sqlite://", app_env="test"),
    )
    with pytest.raises(guard.UnsafeTestDatabaseTarget):
        guard.create_test_engine()


@pytest.mark.parametrize(
    "mismatch", ["database", "address", "internal-port", "revision", "engine-url"]
)
def test_actual_server_or_engine_mismatch_never_returns_engine(
    monkeypatch: pytest.MonkeyPatch, mismatch: str
) -> None:
    url = reconcile_settings(monkeypatch)
    engine = FakeEngine(url)
    if mismatch == "database":
        engine.identity = ("different_database", "127.0.0.1", 5432)
    elif mismatch == "address":
        engine.identity = (url.database, "127.0.0.2", 5432)
    elif mismatch == "internal-port":
        engine.identity = (url.database, "127.0.0.1", 55432)
    elif mismatch == "revision":
        engine.revisions = ["unexpected"]
    else:
        engine.url = make_url("sqlite://")
    monkeypatch.setattr(guard, "create_engine", lambda *a, **k: engine)
    with pytest.raises(guard.UnsafeTestDatabaseTarget):
        guard.create_test_engine()
    assert engine.disposed
    if mismatch == "engine-url":
        assert engine.connections == 0


def test_disposable_engine_preserves_independent_revision_proof(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for key, value in valid_environment(migration=True).items():
        monkeypatch.setenv(key, value)
    url = reconcile_settings(monkeypatch)
    engine = FakeEngine(url)
    engine.revisions = []
    monkeypatch.setattr(guard, "create_engine", lambda *a, **k: engine)
    assert guard.create_test_engine(migration=True) is engine
    assert len(engine.statements) == 2  # Existing DisposableProof checks each changing revision.


def test_rejection_does_not_expose_authentication_material(monkeypatch: pytest.MonkeyPatch) -> None:
    marker = "OFFLINE_AUTH_MARKER"
    monkeypatch.setenv(
        "DATABASE_URL", "postgresql+pg8000://user:" + marker + "@localhost:55432/wrong"
    )
    with pytest.raises(guard.UnsafeTestDatabaseTarget) as error:
        guard.get_test_engine()
    assert marker not in str(error.value)


def test_all_integration_engine_imports_use_guarded_gateways() -> None:
    violations: list[str] = []
    for folder in (INTEGRATION, E2E):
        for path in sorted(folder.glob("*.py")):
            if path.name == "database_target_guard.py":
                continue
            root = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(root):
                if isinstance(node, ast.ImportFrom):
                    if node.module in {"sqlalchemy", "sqlalchemy.engine"} and any(
                        name.name == "create_engine" for name in node.names
                    ):
                        violations.append(f"{folder.name}/{path.name}:create_engine")
                    if node.module == "ai_lifecycle.infrastructure.database" and any(
                        name.name in {"get_engine", "get_session_factory"} for name in node.names
                    ):
                        violations.append(f"{folder.name}/{path.name}:database")
    assert not violations


def test_direct_pytest_admission_rejects_before_fixture_or_body(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv(guard.TARGET_VARIABLE)
    selected: list[tuple[Path, str, str | None]] = [
        (INTEGRATION, "test_dataset_service.py", "test_register_dataset_and_query_exact_dataset"),
        (
            INTEGRATION,
            "test_domain_validation.py",
            "test_result_unique_fk_and_deletion_restriction",
        ),
        (
            INTEGRATION,
            "test_workflow_service.py",
            "test_caller_controls_start_outcome_commit_and_rollback",
        ),
        (INTEGRATION, "test_plugin_registry_service.py", None),
        (INTEGRATION, "test_plugin_resolver.py", None),
        (INTEGRATION, "test_quality_gate_policy_service.py", None),
        (
            INTEGRATION,
            "test_preprocessing_service.py",
            "test_creation_pins_flush_only_and_caller_rollback",
        ),
        (INTEGRATION, "test_preprocessing_migrations.py", None),
        (INTEGRATION, "test_wp02_migrations.py", None),
        (
            INTEGRATION,
            "test_model_lifecycle_and_training.py",
            "test_failed_training_creates_zero_model_versions_and_fails_workflow",
        ),
        (
            INTEGRATION,
            "test_evaluation_and_quality_gate.py",
            "test_valid_quality_gate_fail_commits_result_and_transitions_to_gate_failed",
        ),
        (INTEGRATION, "test_source_preprocessing.py", None),
        (INTEGRATION, "test_human_review.py", None),
        (INTEGRATION, "test_audit_and_provenance_integration.py", None),
        (INTEGRATION, "test_wp03_migrations.py", None),
        (INTEGRATION, "test_wp05_clean_migration_qualification.py", None),
        (E2E, "test_api_and_cli_e2e.py", None),
        (E2E, "test_p0_lifecycle_scenarios.py", None),
    ]
    # Assert 100% coverage of all integration + E2E test_*.py files!
    discovered = {
        (folder, path.name) for folder in (INTEGRATION, E2E) for path in folder.glob("test_*.py")
    }
    covered = {(folder, filename) for folder, filename, _ in selected}
    assert covered == discovered

    nodes = []
    for folder, filename, name in selected:
        if name is None:
            root = ast.parse((folder / filename).read_text(encoding="utf-8"))
            name = next(
                n.name
                for n in root.body
                if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")
            )
        nodes.append(str(folder / filename) + "::" + name)
    output = io.StringIO()
    with redirect_stdout(output), redirect_stderr(output):
        result = pytest.main(
            [
                *nodes,
                "-q",
                "--capture=sys",
                "--tb=short",
                "-p",
                "no:cacheprovider",
                "-p",
                "no:tmpdir",
            ]
        )
    assert result == pytest.ExitCode.TESTS_FAILED
    assert "explicit dedicated test target required" in output.getvalue()
    assert "passed" not in output.getvalue()
