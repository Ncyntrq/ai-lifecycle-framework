import ast
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
CORE_ROOT = REPOSITORY_ROOT / "src" / "ai_lifecycle"


def _imported_modules(path: Path) -> list[str]:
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


def test_local_artifact_store_does_not_import_persistence_or_workflow() -> None:
    modules = _imported_modules(CORE_ROOT / "infrastructure" / "local_artifact_store.py")
    forbidden_prefixes = (
        "sqlalchemy",
        "ai_lifecycle.infrastructure.database",
        "ai_lifecycle.infrastructure.config",
        "ai_lifecycle.workflow",
        "ai_lifecycle.dataset.models",
        "ai_lifecycle.dataset.repository",
        "ai_lifecycle.dataset.service",
    )
    violations = [
        module
        for module in modules
        if any(module == prefix or module.startswith(prefix + ".") for prefix in forbidden_prefixes)
    ]
    assert not violations, f"LocalArtifactStore imported forbidden modules: {violations}"


def test_preprocessing_coordinator_uses_public_module_interfaces_only() -> None:
    modules = _imported_modules(CORE_ROOT / "workflow" / "preprocessing.py")
    assert "ai_lifecycle.dataset.service.DatasetCommandService" in modules
    assert "ai_lifecycle.dataset.service.DatasetQueryService" in modules
    assert "ai_lifecycle.plugin_management.service.PluginRegistryQueryService" in modules
    assert "ai_lifecycle.plugin_management.verify_capability_snapshot" in modules
    assert "ai_lifecycle.infrastructure.LocalArtifactStore" in modules

    forbidden_prefixes = (
        "ai_lifecycle.dataset.models",
        "ai_lifecycle.dataset.repository",
        "ai_lifecycle.plugin_management.models",
        "ai_lifecycle.plugin_management.repository",
        "ai_lifecycle.plugin_management.registration_validation",
        "ai_lifecycle.plugin_management.loader",
        "ai_lifecycle.plugin_management.artifact_integrity",
        "ai_lifecycle.evaluation.models",
        "ai_lifecycle.evaluation.repository",
    )
    violations = [
        module
        for module in modules
        if any(module == prefix or module.startswith(prefix + ".") for prefix in forbidden_prefixes)
    ]
    assert not violations, (
        f"SourcePreprocessingCoordinator imported forbidden internal modules: {violations}"
    )
