import os
import stat
import sys
import types
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from ai_lifecycle.plugin_management.artifact_integrity import (
    LocalPluginArtifactHasher,
    compute_path_sha256,
)
from ai_lifecycle.plugin_management.errors import (
    InvalidPluginArtifactReferenceError,
    PluginArtifactIntegrityError,
)


def write_file(root: Path, relative_path: str, content: bytes) -> None:
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def test_hash_is_deterministic_for_equivalent_artifact_trees(
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"

    write_file(first, "b.py", b"B")
    write_file(first, "nested/a.py", b"A")

    write_file(second, "nested/a.py", b"A")
    write_file(second, "b.py", b"B")

    first_hash = compute_path_sha256(first)
    second_hash = compute_path_sha256(second)

    assert first_hash == second_hash
    assert first_hash.startswith("sha256:")
    assert len(first_hash) == len("sha256:") + 64


def test_hash_changes_when_artifact_content_changes(
    tmp_path: Path,
) -> None:
    artifact = tmp_path / "plugin"

    write_file(artifact, "plugin.py", b"version-one")
    original_hash = compute_path_sha256(artifact)

    write_file(artifact, "plugin.py", b"version-two")
    changed_hash = compute_path_sha256(artifact)

    assert changed_hash != original_hash


def test_hash_changes_when_artifact_path_changes(
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"

    write_file(first, "a.py", b"same-content")
    write_file(second, "b.py", b"same-content")

    assert compute_path_sha256(first) != compute_path_sha256(second)


def test_hash_ignores_generated_python_cache_files(
    tmp_path: Path,
) -> None:
    artifact = tmp_path / "plugin"

    write_file(artifact, "__init__.py", b"plugin-source")
    original_hash = compute_path_sha256(artifact)

    write_file(
        artifact,
        "__pycache__/__init__.cpython-312.pyc",
        b"generated-cache",
    )
    write_file(
        artifact,
        "ignored.pyc",
        b"another-generated-cache",
    )

    assert compute_path_sha256(artifact) == original_hash


def _forbid_path_link_helpers(monkeypatch: pytest.MonkeyPatch) -> None:
    def _forbidden(self: Path) -> bool:
        raise AssertionError("CORE-03 must use os.lstat(), not Path.is_symlink/is_junction")

    monkeypatch.setattr(Path, "is_symlink", _forbidden)
    monkeypatch.setattr(Path, "is_junction", _forbidden)


def test_hash_reference_zero_code_execution_and_option_a2_submodule_sibling_tamper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    pkg_name = "core03_zero_exec_pkg"
    root = tmp_path / "plugins_root"
    pkg_dir = root / "ai_lifecycle_plugins" / pkg_name
    write_file(pkg_dir, "__init__.py", b"raise RuntimeError('__init__ executed')\n")
    write_file(pkg_dir, "sub.py", b"raise RuntimeError('sub executed')\n")
    write_file(pkg_dir, "sibling.py", b"X = 1\n")

    fake_ns = types.ModuleType("ai_lifecycle_plugins")
    fake_ns.__path__ = [str(root / "ai_lifecycle_plugins")]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins", fake_ns)
    monkeypatch.setattr(sys, "path", [str(root), *sys.path])

    hasher = LocalPluginArtifactHasher()
    top_ref = f"python://ai_lifecycle_plugins.{pkg_name}:plugin"
    sub_ref = f"python://ai_lifecycle_plugins.{pkg_name}.sub:plugin"

    top_hash = hasher.hash_reference(top_ref)
    sub_hash = hasher.hash_reference(sub_ref)
    assert top_hash == sub_hash == compute_path_sha256(pkg_dir)
    assert f"ai_lifecycle_plugins.{pkg_name}" not in sys.modules
    assert f"ai_lifecycle_plugins.{pkg_name}.sub" not in sys.modules

    # Sibling-file tamper changes hash for both top-level and submodule refs.
    write_file(pkg_dir, "sibling.py", b"X = 2\n")
    assert hasher.hash_reference(sub_ref) != sub_hash


def test_hash_reference_rejects_bare_namespace_empty_package_and_shadowing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    hasher = LocalPluginArtifactHasher()

    with pytest.raises(InvalidPluginArtifactReferenceError):
        hasher.hash_reference("python://ai_lifecycle_plugins:plugin")

    # Empty package directory rejected (ValueError in compute_path_sha256,
    # PluginArtifactIntegrityError in hash_reference).
    empty_dir = tmp_path / "empty_pkg"
    empty_dir.mkdir()
    with pytest.raises(ValueError, match="no hashable"):
        compute_path_sha256(empty_dir)

    empty_root = tmp_path / "empty_root"
    (empty_root / "ai_lifecycle_plugins" / "empty_only_pyc").mkdir(parents=True)
    write_file(empty_root / "ai_lifecycle_plugins" / "empty_only_pyc", "x.pyc", b"pyc")
    fake_empty_ns = types.ModuleType("ai_lifecycle_plugins")
    fake_empty_ns.__path__ = [str(empty_root / "ai_lifecycle_plugins")]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins", fake_empty_ns)
    monkeypatch.setattr(sys, "path", [str(empty_root)])
    with pytest.raises(PluginArtifactIntegrityError):
        hasher.hash_reference("python://ai_lifecycle_plugins.empty_only_pyc:plugin")

    # Regular package shadowed across two sys.path entries rejected deterministically
    # both unimported and when cached in sys.modules.
    pkg_name = "core03_shadowed_pkg"
    tree_a = tmp_path / "tree_a"
    tree_b = tmp_path / "tree_b"
    write_file(tree_a / "ai_lifecycle_plugins" / pkg_name, "__init__.py", b"V = 'a'\n")
    write_file(tree_b / "ai_lifecycle_plugins" / pkg_name, "__init__.py", b"V = 'b'\n")

    fake_ns = types.ModuleType("ai_lifecycle_plugins")
    fake_ns.__path__ = [str(tree_a / "ai_lifecycle_plugins")]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins", fake_ns)
    monkeypatch.setattr(sys, "path", [str(tree_a), str(tree_b)])

    ref = f"python://ai_lifecycle_plugins.{pkg_name}:plugin"
    with pytest.raises(PluginArtifactIntegrityError, match="ambiguously"):
        hasher.hash_reference(ref)

    cached = types.ModuleType(f"ai_lifecycle_plugins.{pkg_name}")
    cached.__file__ = str(tree_a / "ai_lifecycle_plugins" / pkg_name / "__init__.py")
    monkeypatch.setitem(sys.modules, f"ai_lifecycle_plugins.{pkg_name}", cached)
    with pytest.raises(PluginArtifactIntegrityError, match="ambiguously"):
        hasher.hash_reference(ref)

    # Single tree + spoofed cached sys.modules __file__ rejected.
    monkeypatch.setattr(sys, "path", [str(tree_a)])
    cached.__file__ = str(tree_b / "ai_lifecycle_plugins" / pkg_name / "__init__.py")
    with pytest.raises(PluginArtifactIntegrityError, match="does not match verified artifact root"):
        hasher.hash_reference(ref)


def test_hash_reference_unimported_regular_package_shadowing_and_active_root_rejection_zero_exec(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    hasher = LocalPluginArtifactHasher()
    sentinel = tmp_path / "executed.sentinel"
    bomb = (
        f"from pathlib import Path\n"
        f"Path({str(sentinel)!r}).write_text('EXECUTED', encoding='utf-8')\n"
        f"raise RuntimeError('plugin code must never execute during hashing')\n"
    ).encode()

    # 1. Unimported regular-package ai_lifecycle_plugins/__init__.py across two sys.path trees:
    #    must reject ambiguous shadowing with ZERO execution of ai_lifecycle_plugins/__init__.py
    #    and <pkg>/__init__.py.
    pkg_name = "core03_reg_pkg_shadow"
    tree_a = tmp_path / "reg_tree_a"
    tree_b = tmp_path / "reg_tree_b"
    write_file(tree_a / "ai_lifecycle_plugins", "__init__.py", bomb)
    write_file(tree_a / "ai_lifecycle_plugins" / pkg_name, "__init__.py", bomb)
    write_file(tree_b / "ai_lifecycle_plugins", "__init__.py", bomb)
    write_file(tree_b / "ai_lifecycle_plugins" / pkg_name, "__init__.py", bomb)

    monkeypatch.delitem(sys.modules, "ai_lifecycle_plugins", raising=False)
    monkeypatch.delitem(sys.modules, f"ai_lifecycle_plugins.{pkg_name}", raising=False)
    monkeypatch.setattr(sys, "path", [str(tree_a), str(tree_b)])

    ref = f"python://ai_lifecycle_plugins.{pkg_name}:plugin"
    with pytest.raises(PluginArtifactIntegrityError, match="ambiguously"):
        hasher.hash_reference(ref)
    assert not sentinel.exists()
    assert "ai_lifecycle_plugins" not in sys.modules
    assert f"ai_lifecycle_plugins.{pkg_name}" not in sys.modules

    # Single unimported regular-package tree succeeds with ZERO execution of either __init__.py.
    monkeypatch.setattr(sys, "path", [str(tree_a)])
    computed = hasher.hash_reference(ref)
    assert computed == compute_path_sha256(tree_a / "ai_lifecycle_plugins" / pkg_name)
    assert not sentinel.exists()
    assert "ai_lifecycle_plugins" not in sys.modules
    assert f"ai_lifecycle_plugins.{pkg_name}" not in sys.modules

    # 2. Active-root shadowing: tree_a/ai_lifecycle_plugins/__init__.py exists WITHOUT shadow_pkg,
    #    while tree_b/ai_lifecycle_plugins/shadow_pkg/__init__.py exists -> rejected as shadowed
    #    (artifact_integrity.py:297-301) with ZERO execution of any __init__.py.
    active_pkg = "core03_active_root_shadow"
    active_a = tmp_path / "active_a"
    active_b = tmp_path / "active_b"
    write_file(active_a / "ai_lifecycle_plugins", "__init__.py", bomb)
    write_file(active_b / "ai_lifecycle_plugins", "__init__.py", bomb)
    write_file(active_b / "ai_lifecycle_plugins" / active_pkg, "__init__.py", bomb)

    monkeypatch.delitem(sys.modules, "ai_lifecycle_plugins", raising=False)
    monkeypatch.delitem(sys.modules, f"ai_lifecycle_plugins.{active_pkg}", raising=False)
    monkeypatch.setattr(sys, "path", [str(active_a), str(active_b)])

    active_ref = f"python://ai_lifecycle_plugins.{active_pkg}:plugin"
    with pytest.raises(PluginArtifactIntegrityError, match="shadowed"):
        hasher.hash_reference(active_ref)
    assert not sentinel.exists()
    assert "ai_lifecycle_plugins" not in sys.modules
    assert f"ai_lifecycle_plugins.{active_pkg}" not in sys.modules


@pytest.mark.parametrize(
    ("mode", "reparse_tag"),
    [
        (stat.S_IFLNK | 0o777, 0),
        (stat.S_IFDIR | 0o700, getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)),
        (stat.S_IFDIR | 0o700, getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C)),
        (stat.S_IFIFO | 0o600, 0),
    ],
)
def test_compute_path_sha256_rejects_links_junctions_non_regular_and_lstat_permission_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mode: int,
    reparse_tag: int,
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    pkg = tmp_path / "pkg"
    target = pkg / "mod.py"
    write_file(pkg, "mod.py", b"OK = 1\n")

    real_lstat = os.lstat

    def fake_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if Path(path) == target:
            return cast(
                os.stat_result,
                SimpleNamespace(
                    st_mode=mode,
                    st_size=7,
                    st_mtime_ns=0,
                    st_ino=1,
                    st_dev=1,
                    st_reparse_tag=reparse_tag,
                ),
            )
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", fake_lstat)
    with pytest.raises(ValueError):
        compute_path_sha256(pkg)

    # hash_reference translates ValueError & os.lstat PermissionError into
    # PluginArtifactIntegrityError.
    ns_root = tmp_path / "ns_root"
    pkg2 = ns_root / "ai_lifecycle_plugins" / "link_pkg"
    target2 = pkg2 / "__init__.py"
    write_file(pkg2, "__init__.py", b"OK = 1\n")
    fake_ns = types.ModuleType("ai_lifecycle_plugins")
    fake_ns.__path__ = [str(ns_root / "ai_lifecycle_plugins")]
    monkeypatch.setitem(sys.modules, "ai_lifecycle_plugins", fake_ns)
    monkeypatch.setattr(sys, "path", [str(ns_root)])

    def fake_lstat_pkg2(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if Path(path) == target2:
            return cast(
                os.stat_result,
                SimpleNamespace(
                    st_mode=mode,
                    st_size=7,
                    st_mtime_ns=0,
                    st_ino=1,
                    st_dev=1,
                    st_reparse_tag=reparse_tag,
                ),
            )
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", fake_lstat_pkg2)
    with pytest.raises(PluginArtifactIntegrityError):
        LocalPluginArtifactHasher().hash_reference("python://ai_lifecycle_plugins.link_pkg:plugin")

    def perm_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if Path(path) in {target, target2}:
            raise PermissionError("denied")
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", perm_lstat)
    with pytest.raises(PermissionError, match="denied"):
        compute_path_sha256(pkg)
    with pytest.raises(PluginArtifactIntegrityError):
        LocalPluginArtifactHasher().hash_reference("python://ai_lifecycle_plugins.link_pkg:plugin")


@pytest.mark.parametrize(
    ("pkg_name", "expected_prefix"),
    [
        ("primary_cv", "sha256:43cd33c3"),
        ("primary_cv_v1_0_1", "sha256:7b997695"),
        ("secondary_detection", "sha256:818a8d90"),
        ("secondary_detection_v1_0_1", "sha256:1cc77b75"),
        ("secondary_detection_v1_0_2", "sha256:1ee42029"),
        ("fake_demo", "sha256:4da1328a"),
        ("preprocessing_demo", "sha256:915d2310"),
        ("validation_only_demo", "sha256:0fd2b905"),
    ],
)
def test_zero_drift_hashes_for_all_real_and_demo_plugins(
    pkg_name: str, expected_prefix: str
) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    pkg_dir = repo_root / "src" / "ai_lifecycle_plugins" / pkg_name
    ref = f"python://ai_lifecycle_plugins.{pkg_name}:plugin"
    hashed = LocalPluginArtifactHasher().hash_reference(ref)
    assert hashed == compute_path_sha256(pkg_dir)
    assert hashed.startswith(expected_prefix)
