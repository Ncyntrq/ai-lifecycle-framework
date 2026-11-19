"""AST import-boundary checks for WP-03 Phase IX (Human Review) and Phase X (Provenance)."""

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


def test_human_review_never_imports_workflow_or_foreign_persistence() -> None:
    violations: list[str] = []

    for path in python_files(CORE_ROOT / "human_review"):
        for module in imported_modules(path):
            if module == "ai_lifecycle.workflow" or module.startswith("ai_lifecycle.workflow."):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")
                continue
            parts = module.split(".")
            if (
                len(parts) >= 3
                and parts[0] == "ai_lifecycle"
                and parts[1] != "human_review"
                and parts[2] in {"models", "repository"}
            ):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, (
        "human_review must never import workflow or foreign persistence:\n" + "\n".join(violations)
    )


def test_audit_provenance_never_imports_foreign_models_or_repositories() -> None:
    provenance_paths = (
        CORE_ROOT / "audit_provenance" / "service.py",
        CORE_ROOT / "audit_provenance" / "provenance.py",
    )
    missing = [
        str(path.relative_to(REPOSITORY_ROOT)) for path in provenance_paths if not path.is_file()
    ]
    assert not missing, "Expected WP-03 audit_provenance service modules:\n" + "\n".join(missing)

    violations: list[str] = []

    for path in python_files(CORE_ROOT / "audit_provenance"):
        for module in imported_modules(path):
            parts = module.split(".")
            if (
                len(parts) >= 3
                and parts[0] == "ai_lifecycle"
                and parts[1] != "audit_provenance"
                and parts[2] in {"models", "repository"}
            ):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, (
        "audit_provenance must never import foreign .models or .repository:\n"
        + "\n".join(violations)
    )


def test_workflow_review_never_imports_foreign_models_or_repositories() -> None:
    coordinator_paths = (
        CORE_ROOT / "workflow" / "review.py",
        CORE_ROOT / "workflow" / "review_contracts.py",
    )
    missing = [
        str(path.relative_to(REPOSITORY_ROOT)) for path in coordinator_paths if not path.is_file()
    ]
    assert not missing, "Expected WP-03 workflow review coordinator files:\n" + "\n".join(missing)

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


def test_wp03_pure_contracts_do_not_import_sqlalchemy_or_runtime_services() -> None:
    contract_paths = (
        CORE_ROOT / "human_review" / "contracts.py",
        CORE_ROOT / "workflow" / "review_contracts.py",
    )
    missing = [
        str(path.relative_to(REPOSITORY_ROOT)) for path in contract_paths if not path.is_file()
    ]
    assert not missing, "Expected WP-03 pure contract modules:\n" + "\n".join(missing)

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
