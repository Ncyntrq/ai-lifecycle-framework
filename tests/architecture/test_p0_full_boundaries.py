"""Full Architecture AST Boundaries verification for P0 Early Code Freeze.

Verifies:
1. Core (src/ai_lifecycle/) never imports plugins (ai_lifecycle_plugins).
2. Core has zero concrete domain_type or concrete plugin ID branching
   (across ast.Compare, ast.MatchValue, and ast.Dict keys using dynamic discovery).
3. Plugins (src/ai_lifecycle_plugins/) import ONLY Python stdlib + domain_contract.
4. API (src/ai_lifecycle/api/) and CLI (src/ai_lifecycle/cli/) never import
   .models or .repository from any Core module.
5. API routers (src/ai_lifecycle/api/routers/) and CLI (src/ai_lifecycle/cli/)
   never import sqlalchemy.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = REPOSITORY_ROOT / "src"
CORE_ROOT = SRC_ROOT / "ai_lifecycle"
PLUGIN_ROOT = SRC_ROOT / "ai_lifecycle_plugins"
API_ROOT = CORE_ROOT / "api"
CLI_ROOT = CORE_ROOT / "cli"

DEMO_PLUGIN_DIRS: frozenset[str] = frozenset(
    {
        "fake_demo",
        "validation_only_demo",
        "preprocessing_demo",
    }
)

BASELINE_CONCRETE_PLUGIN_STRINGS: frozenset[str] = frozenset(
    {
        "primary-cv",
        "primary-cv-classifier",
        "primary-cv-plugin",
        "secondary-detection",
        "secondary-bbox-detector",
    }
)

BASELINE_CONCRETE_DOMAIN_STRINGS: frozenset[str] = frozenset(
    {
        "image_classification",
        "computer_vision_classification",
        "object_detection_2d",
    }
)

ALLOWED_PLUGIN_TOP_LEVEL: frozenset[str] = frozenset(
    sys.stdlib_module_names | {"__future__", "ai_lifecycle_plugins"}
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


def _discover_plugin_identifiers() -> tuple[set[str], set[str], set[str]]:
    """Discover plugin_id and non-demo domain_type constants via AST (zero runtime import)."""
    discovered_plugin_ids: set[str] = set()
    discovered_domain_types: set[str] = set()
    real_plugin_packages: set[str] = set()

    for pkg_dir in sorted(PLUGIN_ROOT.iterdir()):
        if not pkg_dir.is_dir() or pkg_dir.name == "__pycache__":
            continue
        is_demo = pkg_dir.name in DEMO_PLUGIN_DIRS
        if not is_demo:
            real_plugin_packages.add(pkg_dir.name)
        for path in python_files(pkg_dir):
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            for node in ast.walk(tree):
                if isinstance(node, ast.keyword) and isinstance(node.value, ast.Constant):
                    if isinstance(node.value.value, str):
                        if node.arg == "plugin_id":
                            discovered_plugin_ids.add(node.value.value)
                        elif node.arg == "domain_type" and not is_demo:
                            discovered_domain_types.add(node.value.value)
                elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
                    if isinstance(node.value.value, str):
                        for target in node.targets:
                            if isinstance(target, ast.Name):
                                if target.id in ("_PLUGIN_ID", "PLUGIN_ID"):
                                    discovered_plugin_ids.add(node.value.value)
                                elif target.id in ("_DOMAIN_TYPE", "DOMAIN_TYPE") and not is_demo:
                                    discovered_domain_types.add(node.value.value)

    return discovered_plugin_ids, discovered_domain_types, real_plugin_packages


def test_core_never_imports_plugins() -> None:
    """AR-02: Core must never import concrete plugins."""
    violations: list[str] = []
    for path in python_files(CORE_ROOT):
        # cli/seed.py references plugin entrypoint strings (e.g. python://...) but must not import
        for module in imported_modules(path):
            if module == "ai_lifecycle_plugins" or module.startswith("ai_lifecycle_plugins."):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")
    assert not violations, "Core must not import plugins:\n" + "\n".join(violations)


def test_core_has_zero_domain_or_concrete_plugin_branching() -> None:
    """AR-03, AR-05: Core must contain zero concrete plugin/domain branching."""
    discovered_ids, discovered_domains, real_packages = _discover_plugin_identifiers()
    assert real_packages >= {
        "primary_cv",
        "primary_cv_v1_0_1",
        "secondary_detection",
        "secondary_detection_v1_0_1",
        "secondary_detection_v1_0_2",
    }
    assert "test" not in discovered_domains
    forbidden_strings = (
        BASELINE_CONCRETE_PLUGIN_STRINGS
        | BASELINE_CONCRETE_DOMAIN_STRINGS
        | discovered_ids
        | discovered_domains
    )

    violations: list[str] = []

    for path in python_files(CORE_ROOT):
        # Exclude CLI seed which sets up demo definitions
        if path.resolve() == (CLI_ROOT / "seed.py").resolve():
            continue

        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Compare):
                for expr in (node.left, *node.comparators):
                    if (
                        isinstance(expr, ast.Constant)
                        and isinstance(expr.value, str)
                        and expr.value in forbidden_strings
                    ):
                        violations.append(
                            f"{path.relative_to(REPOSITORY_ROOT)}:L{node.lineno} "
                            f"compares against '{expr.value}'"
                        )
            elif isinstance(node, ast.MatchValue):
                if (
                    isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)
                    and node.value.value in forbidden_strings
                ):
                    violations.append(
                        f"{path.relative_to(REPOSITORY_ROOT)}:L{node.lineno} "
                        f"matches against '{node.value.value}'"
                    )
            elif isinstance(node, ast.Dict):
                for key in node.keys:
                    if (
                        isinstance(key, ast.Constant)
                        and isinstance(key.value, str)
                        and key.value in forbidden_strings
                    ):
                        violations.append(
                            f"{path.relative_to(REPOSITORY_ROOT)}:L{node.lineno} "
                            f"dispatches dict key '{key.value}'"
                        )

    assert not violations, (
        "Core must not branch on concrete plugin IDs or domain types:\n" + "\n".join(violations)
    )


def _is_allowed_plugin_import(module: str) -> bool:
    if module == "ai_lifecycle.domain_contract" or module.startswith(
        "ai_lifecycle.domain_contract."
    ):
        return True
    root_pkg = module.split(".")[0]
    return root_pkg in ALLOWED_PLUGIN_TOP_LEVEL


def test_plugins_import_only_stdlib_and_domain_contract() -> None:
    """AR-02: Plugins must import only Python stdlib and ai_lifecycle.domain_contract."""
    violations: list[str] = []
    for path in python_files(PLUGIN_ROOT):
        for module in imported_modules(path):
            if not _is_allowed_plugin_import(module):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, "Plugins must only import stdlib and domain_contract:\n" + "\n".join(
        violations
    )


def test_plugin_relative_import_escape_guards_reject_parent_escapes() -> None:
    """W2E-R01-02: parent-escaping relative imports must be caught by plugin AST guard."""
    plugin_path = PLUGIN_ROOT / "primary_cv" / "plugin.py"
    for allowed_src in (
        "from .schemas import X\n",
        "from . import helpers\n",
    ):
        resolved = imported_modules_from_source(allowed_src, plugin_path)
        assert resolved and all(_is_allowed_plugin_import(m) for m in resolved)

    for forbidden_src in (
        "from ...ai_lifecycle.workflow import service\n",
        "from ... import ai_lifecycle\n",
        "from .... import os\n",
    ):
        resolved = imported_modules_from_source(forbidden_src, plugin_path)
        assert resolved and any(not _is_allowed_plugin_import(m) for m in resolved)


def test_api_and_cli_never_import_models_or_repository() -> None:
    """AR-04: API and CLI layers must never import .models or .repository."""
    violations: list[str] = []
    for root in (API_ROOT, CLI_ROOT):
        for path in python_files(root):
            for module in imported_modules(path):
                parts = module.split(".")
                if any(p in ("models", "repository") for p in parts):
                    violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, (
        "API and CLI layers must never import .models or .repository:\n" + "\n".join(violations)
    )


def test_api_routers_and_cli_never_import_sqlalchemy() -> None:
    """AR-04 / API-01 / CLI-02: API routers and CLI must never import sqlalchemy directly."""
    violations: list[str] = []
    for root in (API_ROOT / "routers", CLI_ROOT):
        for path in python_files(root):
            for module in imported_modules(path):
                if module == "sqlalchemy" or module.startswith("sqlalchemy."):
                    violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")

    assert not violations, (
        "API routers and CLI must never import sqlalchemy directly:\n" + "\n".join(violations)
    )
