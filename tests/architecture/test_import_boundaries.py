import ast
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
CORE_ROOT = REPOSITORY_ROOT / "src" / "ai_lifecycle"
PLUGIN_ROOT = REPOSITORY_ROOT / "src" / "ai_lifecycle_plugins"


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(
        path.read_text(encoding="utf-8"),
        filename=str(path),
    )

    modules: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)

        if isinstance(node, ast.ImportFrom):
            if node.module is not None:
                modules.append(node.module)
                modules.extend(
                    f"{node.module}.{alias.name}" for alias in node.names if alias.name != "*"
                )

    return modules


def python_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*.py") if "__pycache__" not in path.parts)


def test_core_does_not_import_concrete_plugins() -> None:
    violations: list[str] = []

    for path in python_files(CORE_ROOT):
        for module in imported_modules(path):
            if module == "ai_lifecycle_plugins" or module.startswith("ai_lifecycle_plugins."):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, "Core must not import concrete plugin modules:\n" + "\n".join(violations)


def test_plugins_do_not_import_core_internals() -> None:
    violations: list[str] = []

    for path in python_files(PLUGIN_ROOT):
        for module in imported_modules(path):
            if not module.startswith("ai_lifecycle"):
                continue

            if module == "ai_lifecycle.domain_contract" or module.startswith(
                "ai_lifecycle.domain_contract."
            ):
                continue

            violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, (
        "Concrete plugins may depend on Domain Contract, "
        "but not Core internals:\n" + "\n".join(violations)
    )


def test_evaluation_does_not_import_other_modules_repositories() -> None:
    violations: list[str] = []
    for path in python_files(CORE_ROOT / "evaluation"):
        for module in imported_modules(path):
            if (
                module.startswith("ai_lifecycle.")
                and module.endswith(".repository")
                and module != "ai_lifecycle.evaluation.repository"
            ):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")
    assert not violations, "Evaluation must use public module services:\n" + "\n".join(violations)


def test_workflow_does_not_import_other_modules_persistence() -> None:
    violations: list[str] = []
    for path in python_files(CORE_ROOT / "workflow"):
        for module in imported_modules(path):
            parts = module.split(".")
            if (
                len(parts) >= 3
                and parts[0] == "ai_lifecycle"
                and parts[1] in {"dataset", "plugin_management", "evaluation"}
                and parts[2] in {"models", "repository"}
            ):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")
    assert not violations, "Workflow must use public module APIs:\n" + "\n".join(violations)


def test_validation_adapts_public_queries_and_domain_contract() -> None:
    modules = imported_modules(CORE_ROOT / "workflow" / "validation.py")
    assert "ai_lifecycle.dataset.service.DatasetQueryService" in modules
    assert "ai_lifecycle.plugin_management.service.PluginRegistryQueryService" in modules
    assert "ai_lifecycle.plugin_management.verify_capability_snapshot" in modules
    assert "ai_lifecycle.domain_contract.ValidationCapability" in modules
    assert "ai_lifecycle.domain_contract.ValidationInput" in modules
    assert "ai_lifecycle.domain_contract.ValidationOutput" in modules


def test_dataset_does_not_depend_on_workflow() -> None:
    violations = [
        f"{path.relative_to(REPOSITORY_ROOT)} -> {module}"
        for path in python_files(CORE_ROOT / "dataset")
        for module in imported_modules(path)
        if module == "ai_lifecycle.workflow" or module.startswith("ai_lifecycle.workflow.")
    ]
    assert not violations, "Dataset must not orchestrate Workflow:\n" + "\n".join(violations)


def test_preparation_contracts_do_not_import_runtime_services() -> None:
    paths = (
        CORE_ROOT / "dataset" / "preprocessing_contracts.py",
        CORE_ROOT / "workflow" / "preprocessing_contracts.py",
        CORE_ROOT / "plugin_management" / "verification_contracts.py",
    )
    violations = [
        f"{path.relative_to(REPOSITORY_ROOT)} -> {module}"
        for path in paths
        for module in imported_modules(path)
        if module.startswith("sqlalchemy")
        or any(part in module.split(".") for part in ("service", "repository", "resolver"))
        or module.startswith("ai_lifecycle.infrastructure.")
    ]
    assert not violations, "Pure contracts must not invoke runtime services:\n" + "\n".join(
        violations
    )
