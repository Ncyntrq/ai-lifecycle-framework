import ast
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = REPOSITORY_ROOT / "src"
CORE_ROOT = SRC_ROOT / "ai_lifecycle"
PLUGIN_ROOT = SRC_ROOT / "ai_lifecycle_plugins"
ALLOWED_DOMAIN_CONTRACT_TOP_LEVEL: frozenset[str] = frozenset(
    sys.stdlib_module_names | {"__future__", "pydantic"}
)


def _package_parts(path: Path) -> tuple[str, ...]:
    return path.resolve().relative_to(SRC_ROOT.resolve()).parent.parts


def _resolve_import_from(node: ast.ImportFrom, pkg_parts: tuple[str, ...]) -> list[str]:
    if node.level == 0:
        if node.module is None:
            return []
        resolved = [node.module]
        resolved.extend(f"{node.module}.{alias.name}" for alias in node.names if alias.name != "*")
        return resolved

    up = node.level - 1
    if up > len(pkg_parts):
        target = node.module or ",".join(alias.name for alias in node.names) or "*"
        return [f"<relative-escape>:{'.' * node.level}{target}"]

    base_parts = pkg_parts[: len(pkg_parts) - up]
    if node.module is not None:
        mod = ".".join((*base_parts, node.module)) if base_parts else node.module
        resolved = [mod]
        resolved.extend(f"{mod}.{alias.name}" for alias in node.names if alias.name != "*")
        return resolved

    resolved = []
    for alias in node.names:
        if alias.name == "*":
            resolved.append(".".join(base_parts) if base_parts else "<relative-escape>:*")
        else:
            resolved.append(".".join((*base_parts, alias.name)) if base_parts else alias.name)
    return resolved


def imported_modules_from_source(source: str, path: Path) -> list[str]:
    tree = ast.parse(source, filename=str(path))
    pkg_parts = _package_parts(path)
    modules: list[str] = []

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.extend(_resolve_import_from(node, pkg_parts))

    return modules


def imported_modules(path: Path) -> list[str]:
    return imported_modules_from_source(path.read_text(encoding="utf-8"), path)


def python_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*.py") if "__pycache__" not in path.parts)


def test_core_does_not_import_concrete_plugins() -> None:
    violations: list[str] = []

    for path in python_files(CORE_ROOT):
        for module in imported_modules(path):
            if module == "ai_lifecycle_plugins" or module.startswith("ai_lifecycle_plugins."):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, "Core must not import concrete plugin modules:\n" + "\n".join(violations)


def _is_plugin_core_internal_violation(module: str) -> bool:
    if module.startswith("<relative-escape>"):
        return True
    if not (module == "ai_lifecycle" or module.startswith("ai_lifecycle.")):
        return False
    return not (
        module == "ai_lifecycle.domain_contract"
        or module.startswith("ai_lifecycle.domain_contract.")
    )


def test_plugins_do_not_import_core_internals() -> None:
    violations: list[str] = []

    for path in python_files(PLUGIN_ROOT):
        for module in imported_modules(path):
            if _is_plugin_core_internal_violation(module):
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


def _is_allowed_domain_contract_import(module: str) -> bool:
    if module == "ai_lifecycle.domain_contract" or module.startswith(
        "ai_lifecycle.domain_contract."
    ):
        return True
    root_pkg = module.split(".")[0]
    return root_pkg in ALLOWED_DOMAIN_CONTRACT_TOP_LEVEL


def test_domain_contract_imports_only_stdlib_and_pydantic() -> None:
    """AR-05: domain_contract/ must remain pure (stdlib, pydantic, and internal contract only)."""
    violations: list[str] = []
    for path in python_files(CORE_ROOT / "domain_contract"):
        for module in imported_modules(path):
            if not _is_allowed_domain_contract_import(module):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, (
        "domain_contract/ may only import Python stdlib, pydantic, and internal "
        "domain_contract modules:\n" + "\n".join(violations)
    )


def test_relative_import_escape_guards_reject_parent_escapes() -> None:
    """W2E-R01-02: relative imports must be resolved so parent escapes cannot bypass AST guards."""
    dc_path = CORE_ROOT / "domain_contract" / "schemas.py"
    for allowed_src in (
        "from .schemas import ContractModel\n",
        "from . import schemas\n",
    ):
        resolved = imported_modules_from_source(allowed_src, dc_path)
        assert resolved and all(_is_allowed_domain_contract_import(m) for m in resolved)

    for forbidden_dc_src in (
        "from ..dataset import models\n",
        "from .. import dataset\n",
        "from .... import os\n",
    ):
        resolved = imported_modules_from_source(forbidden_dc_src, dc_path)
        assert resolved and any(not _is_allowed_domain_contract_import(m) for m in resolved)

    plugin_path = PLUGIN_ROOT / "primary_cv" / "plugin.py"
    for allowed_plugin_src in (
        "from .schemas import X\n",
        "from . import helpers\n",
    ):
        resolved = imported_modules_from_source(allowed_plugin_src, plugin_path)
        assert resolved and not any(_is_plugin_core_internal_violation(m) for m in resolved)

    for forbidden_plugin_src in (
        "from ...ai_lifecycle.workflow import service\n",
        "from ... import ai_lifecycle\n",
        "from .... import os\n",
    ):
        resolved = imported_modules_from_source(forbidden_plugin_src, plugin_path)
        assert resolved and any(_is_plugin_core_internal_violation(m) for m in resolved)
