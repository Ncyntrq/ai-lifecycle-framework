from pathlib import Path

import pytest

from ai_lifecycle.plugin_management.errors import (
    InvalidPluginArtifactReferenceError,
)
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader


def test_parse_controlled_plugin_reference() -> None:
    loader = LocalPythonPluginLoader()

    reference = loader.parse_reference("python://ai_lifecycle_plugins.primary_demo:plugin")

    assert reference.module_name == "ai_lifecycle_plugins.primary_demo"
    assert reference.attribute_name == "plugin"


@pytest.mark.parametrize(
    "artifact_ref",
    [
        "os://ai_lifecycle_plugins.primary_demo:plugin",
        "python://os:path",
        "python://subprocess:Popen",
        "python://ai_lifecycle_plugins.primary_demo",
        "python://ai_lifecycle_plugins.primary_demo:",
        "python://:plugin",
        "python://ai_lifecycle_plugins:plugin",
        "python://ai_lifecycle_plugins.bad-name:plugin",
        "python://ai_lifecycle_plugins.primary_demo:bad-name",
    ],
)
def test_rejects_uncontrolled_or_malformed_reference(
    artifact_ref: str,
) -> None:
    loader = LocalPythonPluginLoader()

    with pytest.raises(InvalidPluginArtifactReferenceError):
        loader.parse_reference(artifact_ref)


def test_parse_allows_option_a2_submodule_and_loader_rejects_spoofed_sys_modules(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import importlib.machinery
    import sys
    import types

    from ai_lifecycle.plugin_management.errors import PluginArtifactLoadError

    loader = LocalPythonPluginLoader()
    ref = loader.parse_reference("python://ai_lifecycle_plugins.primary_cv.plugin:plugin")
    assert ref.module_name == "ai_lifecycle_plugins.primary_cv.plugin"
    assert ref.attribute_name == "plugin"

    # 1. Spoofed sys.modules entry without a SourceFileLoader spec is rejected.
    fake_mod = types.ModuleType("ai_lifecycle_plugins.fake_demo")
    fake_mod.__file__ = str(tmp_path / "outside.py")
    fake_mod.plugin = object()  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins.fake_demo", fake_mod)
    with pytest.raises(PluginArtifactLoadError, match="SourceFileLoader"):
        loader.load("python://ai_lifecycle_plugins.fake_demo:plugin")

    # 2. Spoofed sys.modules entry with SourceFileLoader outside package root is rejected.
    outside_file = tmp_path / "outside.py"
    outside_file.write_text("plugin = object()\n", encoding="utf-8")
    fake_mod2 = types.ModuleType("ai_lifecycle_plugins.fake_demo")
    fake_mod2.__file__ = str(outside_file)
    fake_mod2.__spec__ = importlib.machinery.ModuleSpec(
        "ai_lifecycle_plugins.fake_demo",
        importlib.machinery.SourceFileLoader("ai_lifecycle_plugins.fake_demo", str(outside_file)),
        origin=str(outside_file),
    )
    fake_mod2.plugin = object()  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins.fake_demo", fake_mod2)
    with pytest.raises(PluginArtifactLoadError, match="verified plugin namespace root"):
        loader.load("python://ai_lifecycle_plugins.fake_demo:plugin")


def test_loader_rejects_cross_plugin_top_level_and_submodule_sys_modules_spoofing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import importlib
    import importlib.machinery
    import sys
    import types

    from ai_lifecycle.plugin_management.errors import PluginArtifactLoadError

    loader = LocalPythonPluginLoader()
    repo_root = Path(__file__).resolve().parents[2]
    plugins_dir = repo_root / "src" / "ai_lifecycle_plugins"
    fake_demo_dir = plugins_dir / "fake_demo"
    fake_demo_init = fake_demo_dir / "__init__.py"
    primary_cv_dir = plugins_dir / "primary_cv"
    primary_cv_init = primary_cv_dir / "__init__.py"

    # Ensure namespace package is loaded in sys.modules.
    importlib.import_module("ai_lifecycle_plugins")

    # 1. Cross-plugin top-level spoof: ai_lifecycle_plugins.primary_cv -> fake_demo/__init__.py
    spoof_top = types.ModuleType("ai_lifecycle_plugins.primary_cv")
    spoof_top.__file__ = str(fake_demo_init)
    spoof_top.__path__ = [str(fake_demo_dir)]
    spoof_top_spec = importlib.machinery.ModuleSpec(
        "ai_lifecycle_plugins.primary_cv",
        importlib.machinery.SourceFileLoader(
            "ai_lifecycle_plugins.primary_cv", str(fake_demo_init)
        ),
        origin=str(fake_demo_init),
        is_package=True,
    )
    spoof_top_spec.submodule_search_locations = [str(fake_demo_dir)]
    spoof_top.__spec__ = spoof_top_spec
    spoof_top.plugin = "SPOOFED_FAKE_DEMO_PLUGIN"  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins.primary_cv", spoof_top)

    with pytest.raises(PluginArtifactLoadError, match="verified plugin namespace root"):
        loader.load("python://ai_lifecycle_plugins.primary_cv:plugin")

    # 2. Top-level spec with authentic __file__ but mismatched submodule_search_locations.
    spoof_locs = types.ModuleType("ai_lifecycle_plugins.primary_cv")
    spoof_locs.__file__ = str(primary_cv_init)
    spoof_locs.__path__ = [str(fake_demo_dir)]
    spoof_locs_spec = importlib.machinery.ModuleSpec(
        "ai_lifecycle_plugins.primary_cv",
        importlib.machinery.SourceFileLoader(
            "ai_lifecycle_plugins.primary_cv", str(primary_cv_init)
        ),
        origin=str(primary_cv_init),
        is_package=True,
    )
    spoof_locs_spec.submodule_search_locations = [str(fake_demo_dir)]
    spoof_locs.__spec__ = spoof_locs_spec
    spoof_locs.plugin = "SPOOFED_LOCS"  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins.primary_cv", spoof_locs)

    with pytest.raises(PluginArtifactLoadError, match="does not match verified plugin namespace"):
        loader.load("python://ai_lifecycle_plugins.primary_cv:plugin")

    # 3. Top-level spec with mismatched __spec__.origin -> fake_demo/__init__.py
    spoof_origin = types.ModuleType("ai_lifecycle_plugins.primary_cv")
    spoof_origin.__file__ = str(primary_cv_init)
    spoof_origin.__path__ = [str(primary_cv_dir)]
    spoof_origin_spec = importlib.machinery.ModuleSpec(
        "ai_lifecycle_plugins.primary_cv",
        importlib.machinery.SourceFileLoader(
            "ai_lifecycle_plugins.primary_cv", str(primary_cv_init)
        ),
        origin=str(fake_demo_init),
        is_package=True,
    )
    spoof_origin_spec.submodule_search_locations = [str(primary_cv_dir)]
    spoof_origin.__spec__ = spoof_origin_spec
    spoof_origin.plugin = "SPOOFED_ORIGIN"  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins.primary_cv", spoof_origin)

    with pytest.raises(PluginArtifactLoadError, match="__spec__.origin"):
        loader.load("python://ai_lifecycle_plugins.primary_cv:plugin")

    # 4. Cross-plugin submodule spoof: authentic primary_cv, primary_cv.sub -> sibling plugin.
    authentic_top = types.ModuleType("ai_lifecycle_plugins.primary_cv")
    authentic_top.__file__ = str(primary_cv_init)
    authentic_top.__path__ = [str(primary_cv_dir)]
    authentic_top_spec = importlib.machinery.ModuleSpec(
        "ai_lifecycle_plugins.primary_cv",
        importlib.machinery.SourceFileLoader(
            "ai_lifecycle_plugins.primary_cv", str(primary_cv_init)
        ),
        origin=str(primary_cv_init),
        is_package=True,
    )
    authentic_top_spec.submodule_search_locations = [str(primary_cv_dir)]
    authentic_top.__spec__ = authentic_top_spec
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins.primary_cv", authentic_top)

    for spoof_sub_target in (fake_demo_init, plugins_dir / "secondary_detection" / "plugin.py"):
        spoof_sub = types.ModuleType("ai_lifecycle_plugins.primary_cv.sub")
        spoof_sub.__file__ = str(spoof_sub_target)
        spoof_sub.__spec__ = importlib.machinery.ModuleSpec(
            "ai_lifecycle_plugins.primary_cv.sub",
            importlib.machinery.SourceFileLoader(
                "ai_lifecycle_plugins.primary_cv.sub", str(spoof_sub_target)
            ),
            origin=str(spoof_sub_target),
        )
        spoof_sub.plugin = "SPOOFED_SUBMODULE"  # type: ignore[attr-defined]
        monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins.primary_cv.sub", spoof_sub)

        with pytest.raises(PluginArtifactLoadError, match="verified plugin package root"):
            loader.load("python://ai_lifecycle_plugins.primary_cv.sub:plugin")

    # 5. Same-package mismatched submodule spoof: primary_cv.sub -> primary_cv/plugin.py
    wrong_same_pkg = primary_cv_dir / "plugin.py"
    spoof_same_pkg = types.ModuleType("ai_lifecycle_plugins.primary_cv.sub")
    spoof_same_pkg.__file__ = str(wrong_same_pkg)
    spoof_same_pkg.__spec__ = importlib.machinery.ModuleSpec(
        "ai_lifecycle_plugins.primary_cv.sub",
        importlib.machinery.SourceFileLoader(
            "ai_lifecycle_plugins.primary_cv.sub", str(wrong_same_pkg)
        ),
        origin=str(wrong_same_pkg),
    )
    spoof_same_pkg.plugin = "SPOOFED_SAME_PKG"  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins.primary_cv.sub", spoof_same_pkg)

    with pytest.raises(PluginArtifactLoadError, match="expected path inside verified plugin"):
        loader.load("python://ai_lifecycle_plugins.primary_cv.sub:plugin")

    # 6. Legitimate submodule reference loads cleanly.
    loaded_sub = loader.load("python://ai_lifecycle_plugins.primary_cv.plugin:PrimaryCVPlugin")
    assert loaded_sub is not None


def test_loader_accepts_single_file_plugin_and_rejects_cross_file_spoof(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import importlib.machinery
    import sys
    import types

    from ai_lifecycle.plugin_management.errors import PluginArtifactLoadError

    ns_dir = tmp_path / "ai_lifecycle_plugins"
    ns_dir.mkdir(parents=True)
    alpha_py = ns_dir / "alpha_single.py"
    beta_py = ns_dir / "beta_single.py"
    alpha_py.write_text("plugin = 'ALPHA'\n", encoding="utf-8")
    beta_py.write_text("plugin = 'BETA'\n", encoding="utf-8")

    fake_ns = types.ModuleType("ai_lifecycle_plugins")
    fake_ns.__path__ = [str(ns_dir)]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins", fake_ns)
    monkeypatch.setattr(sys, "path", [str(tmp_path)])
    monkeypatch.delitem(sys.modules, "ai_lifecycle_plugins.alpha_single", raising=False)

    loader = LocalPythonPluginLoader()
    try:
        assert loader.load("python://ai_lifecycle_plugins.alpha_single:plugin") == "ALPHA"

        spoof = types.ModuleType("ai_lifecycle_plugins.alpha_single")
        spoof.__file__ = str(beta_py)
        spoof.__spec__ = importlib.machinery.ModuleSpec(
            "ai_lifecycle_plugins.alpha_single",
            importlib.machinery.SourceFileLoader("ai_lifecycle_plugins.alpha_single", str(beta_py)),
            origin=str(beta_py),
        )
        spoof.plugin = "SPOOFED_BETA"  # type: ignore[attr-defined]
        monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins.alpha_single", spoof)

        with pytest.raises(PluginArtifactLoadError, match="verified plugin namespace root"):
            loader.load("python://ai_lifecycle_plugins.alpha_single:plugin")
    finally:
        sys.modules.pop("ai_lifecycle_plugins.alpha_single", None)
