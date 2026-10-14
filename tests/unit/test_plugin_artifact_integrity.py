from pathlib import Path

from ai_lifecycle.plugin_management.artifact_integrity import (
    compute_path_sha256,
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
