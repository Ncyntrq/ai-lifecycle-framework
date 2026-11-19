"""AST import-boundary verification for WP-02 Phase VII (Training) and Phase VIII (Evaluation)."""

import ast
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
CORE_ROOT = REPOSITORY_ROOT / "src" / "ai_lifecycle"


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(
        path.read_text(encoding="utf-8"),
        filename=str(path),
    )

    modules: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)

        if isinstance(node, ast.ImportFrom) and node.module is not None:
            modules.append(node.module)
            modules.extend(
                f"{node.module}.{alias.name}" for alias in node.names if alias.name != "*"
            )

    return modules


def python_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*.py") if "__pycache__" not in path.parts)


def test_model_lifecycle_never_imports_workflow_or_foreign_persistence() -> None:
    violations: list[str] = []

    for path in python_files(CORE_ROOT / "model_lifecycle"):
        for module in imported_modules(path):
            if module == "ai_lifecycle.workflow" or module.startswith("ai_lifecycle.workflow."):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")
                continue
            parts = module.split(".")
            if (
                len(parts) >= 3
                and parts[0] == "ai_lifecycle"
                and parts[1] != "model_lifecycle"
                and parts[2] in {"models", "repository"}
            ):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, (
        "model_lifecycle must never import workflow or foreign persistence:\n"
        + "\n".join(violations)
    )


def test_evaluation_never_imports_workflow_or_foreign_persistence() -> None:
    violations: list[str] = []

    for path in python_files(CORE_ROOT / "evaluation"):
        for module in imported_modules(path):
            if module == "ai_lifecycle.workflow" or module.startswith("ai_lifecycle.workflow."):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")
                continue
            parts = module.split(".")
            if (
                len(parts) >= 3
                and parts[0] == "ai_lifecycle"
                and parts[1] != "evaluation"
                and parts[2] in {"models", "repository"}
            ):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, (
        "evaluation must never import workflow or foreign persistence:\n" + "\n".join(violations)
    )


def test_workflow_coordinators_never_import_foreign_models_or_repositories() -> None:
    coordinator_paths = (
        CORE_ROOT / "workflow" / "training.py",
        CORE_ROOT / "workflow" / "training_contracts.py",
        CORE_ROOT / "workflow" / "evaluation.py",
        CORE_ROOT / "workflow" / "evaluation_contracts.py",
    )
    missing = [
        str(path.relative_to(REPOSITORY_ROOT)) for path in coordinator_paths if not path.is_file()
    ]
    assert not missing, "Expected WP-02 workflow coordinator files:\n" + "\n".join(missing)

    violations: list[str] = []
    for path in python_files(CORE_ROOT / "workflow"):
        for module in imported_modules(path):
            parts = module.split(".")
            if (
                len(parts) >= 3
                and parts[0] == "ai_lifecycle"
                and parts[1] != "workflow"
                and parts[2] in {"models", "repository"}
            ):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, (
        "workflow modules must never import foreign .models or .repository:\n"
        + "\n".join(violations)
    )


def test_core_never_imports_ai_lifecycle_plugins() -> None:
    violations: list[str] = []

    for path in python_files(CORE_ROOT):
        for module in imported_modules(path):
            if module == "ai_lifecycle_plugins" or module.startswith("ai_lifecycle_plugins."):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, "Core must never import ai_lifecycle_plugins:\n" + "\n".join(violations)


def test_wp02_pure_contracts_do_not_import_sqlalchemy_or_runtime_services() -> None:
    contract_paths = (
        CORE_ROOT / "model_lifecycle" / "contracts.py",
        CORE_ROOT / "evaluation" / "contracts.py",
    )
    missing = [
        str(path.relative_to(REPOSITORY_ROOT)) for path in contract_paths if not path.is_file()
    ]
    assert not missing, "Expected WP-02 contract modules:\n" + "\n".join(missing)

    violations = [
        f"{path.relative_to(REPOSITORY_ROOT)} -> {module}"
        for path in contract_paths
        for module in imported_modules(path)
        if module.startswith("sqlalchemy")
        or any(part in module.split(".") for part in ("service", "repository", "resolver"))
        or module.startswith("ai_lifecycle.infrastructure.")
    ]
    assert not violations, "Pure contracts must not import ORM or runtime services:\n" + "\n".join(
        violations
    )
