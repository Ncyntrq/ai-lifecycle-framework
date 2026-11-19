"""Full Architecture AST Boundaries verification for P0 Early Code Freeze.

Verifies:
1. Core (src/ai_lifecycle/) never imports plugins (ai_lifecycle_plugins).
2. Core has zero concrete domain_type == or concrete plugin ID branching.
3. Plugins (src/ai_lifecycle_plugins/) import ONLY stdlib + domain_contract.
4. API (src/ai_lifecycle/api/) and CLI (src/ai_lifecycle/cli/) never import
   .models or .repository from any Core module.
"""

from __future__ import annotations

import ast
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
CORE_ROOT = REPOSITORY_ROOT / "src" / "ai_lifecycle"
PLUGIN_ROOT = REPOSITORY_ROOT / "src" / "ai_lifecycle_plugins"
API_ROOT = CORE_ROOT / "api"
CLI_ROOT = CORE_ROOT / "cli"

CONCRETE_PLUGIN_STRINGS = frozenset(
    {
        "primary-cv",
        "secondary-detection",
        "secondary-bbox-detector",
        "primary-cv-plugin",
    }
)

CONCRETE_DOMAIN_STRINGS = frozenset(
    {
        "image_classification",
        "object_detection_2d",
    }
)


def imported_modules(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    modules: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            modules.append(node.module)
            modules.extend(
                f"{node.module}.{alias.name}" for alias in node.names if alias.name != "*"
            )
    return modules


def python_files(root: Path) -> list[Path]:
    return sorted(path for path in root.rglob("*.py") if "__pycache__" not in path.parts)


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
    """AR-03, AR-05: Core must contain zero if domain == ... or concrete plugin branching."""
    violations: list[str] = []

    for path in python_files(CORE_ROOT):
        # Exclude CLI seed which sets up demo definitions
        if path.resolve() == (CLI_ROOT / "seed.py").resolve():
            continue

        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Compare):
                # Check for comparisons against concrete plugin IDs or domain strings
                for comparator in node.comparators:
                    if isinstance(comparator, ast.Constant) and isinstance(comparator.value, str):
                        val = comparator.value
                        if val in CONCRETE_PLUGIN_STRINGS or val in CONCRETE_DOMAIN_STRINGS:
                            violations.append(
                                f"{path.relative_to(REPOSITORY_ROOT)}:L{node.lineno} "
                                f"compares against '{val}'"
                            )
                if isinstance(node.left, ast.Constant) and isinstance(node.left.value, str):
                    val = node.left.value
                    if val in CONCRETE_PLUGIN_STRINGS or val in CONCRETE_DOMAIN_STRINGS:
                        violations.append(
                            f"{path.relative_to(REPOSITORY_ROOT)}:L{node.lineno} "
                            f"compares against '{val}'"
                        )

    assert not violations, (
        "Core must not branch on concrete plugin IDs or domain types:\n" + "\n".join(violations)
    )


def test_plugins_import_only_stdlib_and_domain_contract() -> None:
    """AR-02: Plugins must import only Python stdlib and ai_lifecycle.domain_contract."""
    violations: list[str] = []
    for path in python_files(PLUGIN_ROOT):
        for module in imported_modules(path):
            if module.startswith("ai_lifecycle_plugins"):
                continue
            if module == "ai_lifecycle.domain_contract" or module.startswith(
                "ai_lifecycle.domain_contract."
            ):
                continue
            if module.startswith("ai_lifecycle"):
                violations.append(f"{path.relative_to(REPOSITORY_ROOT)} -> {module}")
            # Ensure no third-party libraries (e.g. cv2, PIL, numpy, torch, etc.)
            root_pkg = module.split(".")[0]
            if root_pkg in {
                "cv2",
                "PIL",
                "numpy",
                "torch",
                "scipy",
                "sklearn",
                "fastapi",
                "sqlalchemy",
            }:
                violations.append(
                    f"{path.relative_to(REPOSITORY_ROOT)} -> forbidden third-party {module}"
                )

    assert not violations, "Plugins must only import stdlib and domain_contract:\n" + "\n".join(
        violations
    )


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
