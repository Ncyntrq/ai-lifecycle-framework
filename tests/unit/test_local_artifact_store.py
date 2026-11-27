import hashlib
import io
import os
import shutil
import stat
import uuid
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from ai_lifecycle.domain_contract import ArtifactDescriptor
from ai_lifecycle.infrastructure import (
    ALLOWED_AREAS,
    ArtifactCollisionError,
    ArtifactConfinementError,
    ArtifactIntegrityError,
    ArtifactNotFoundError,
    ArtifactReferenceError,
    ArtifactStorageIOError,
    ArtifactStore,
    AssignedEvaluationStaging,
    LocalArtifactStore,
)
from ai_lifecycle.infrastructure import local_artifact_store as store_module


def sha256_ref(data: bytes) -> str:
    return f"sha256:{hashlib.sha256(data).hexdigest()}"


def test_local_artifact_store_satisfies_protocol(tmp_path: Path) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    assert isinstance(store, ArtifactStore)


@pytest.mark.parametrize("area", sorted(ALLOWED_AREAS))
def test_put_get_exists_verify_with_bytes_across_all_areas(tmp_path: Path, area: str) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    payload = f"artifact-payload-{area}".encode()
    nested = {"list": [1, 2]}
    descriptor = store.put(payload, f"{area}/run-1/item.bin", metadata={"nested": nested})

    assert descriptor.artifact_ref == f"local://{area}/run-1/item.bin"
    assert descriptor.artifact_hash == sha256_ref(payload)
    assert descriptor.metadata == {"nested": {"list": [1, 2]}}

    # Mutating caller input must not mutate stored descriptor metadata.
    nested["list"].append(3)
    assert descriptor.metadata == {"nested": {"list": [1, 2]}}

    assert store.exists(descriptor.artifact_ref) is True
    stored_path = store.get(descriptor.artifact_ref)
    assert stored_path.read_bytes() == payload
    assert store.verify(descriptor.artifact_ref, descriptor.artifact_hash) is True

    # Tamper detection: changing file bytes makes verify() return False.
    stored_path.write_bytes(b"tampered")
    assert store.verify(descriptor.artifact_ref, descriptor.artifact_hash) is False


def test_put_supports_path_and_binary_stream_and_rejects_overwrite(tmp_path: Path) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    source_file = tmp_path / "model.pt"
    source_bytes = b"weights-v1"
    source_file.write_bytes(source_bytes)

    from_path = store.put(source_file, "models/v1/weights.pt")
    assert from_path.artifact_hash == sha256_ref(source_bytes)
    assert store.verify(from_path.artifact_ref, sha256_ref(source_bytes)) is True

    with pytest.raises(ArtifactCollisionError):
        store.put(b"overwrite", "models/v1/weights.pt")

    stream = io.BytesIO(b"eval-report")
    from_stream = store.put(stream, "evaluations/run-1/report.json")
    assert from_stream.artifact_hash == sha256_ref(b"eval-report")


def test_put_get_exists_verify_reject_missing_and_invalid_references(tmp_path: Path) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    missing_ref = "local://datasets/ds1/missing.bin"
    assert store.exists(missing_ref) is False
    with pytest.raises(ArtifactNotFoundError):
        store.get(missing_ref)
    with pytest.raises(ArtifactNotFoundError):
        store.verify(missing_ref, "sha256:" + "0" * 64)

    for bad_key in (
        "",
        "/models/a/b",
        "models/a/b/",
        "staging/w/o/c/output.bin",
        "unknown/a/b",
        "models/a/../b",
        "models/a/./b",
        "models/a/con.txt",
        "models/a/.seal.123.bin",
        "models/a/file.part",
        "models/a/b?x=1",
        "models/a/b#frag",
        "models/a\\b",
        "models/a/b.",
        "models/a/b ",
        "models",
    ):
        with pytest.raises(ArtifactReferenceError):
            store.put(b"x", bad_key)
        with pytest.raises(ArtifactReferenceError):
            store.exists(f"local://{bad_key}")

    with pytest.raises(ArtifactReferenceError):
        store.verify("local://models/a/b", "not-a-sha256")
    with pytest.raises(ArtifactReferenceError):
        store.put(b"x", "models/a/nonfinite", metadata={"bad": float("nan")})


def test_preprocessing_staging_and_publication_happy_path_with_and_without_claimed_hash(
    tmp_path: Path,
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    workflow_id = uuid.uuid4()
    operation_id = uuid.uuid4()

    target1 = store.allocate_preprocessing_staging(workflow_id, operation_id)
    assert target1.workflow_id == workflow_id
    assert target1.operation_id == operation_id
    assert target1.artifact_ref == (
        f"local://staging/{workflow_id}/{operation_id}/{target1.candidate_id}/output.bin"
    )
    assert target1.to_execution_context_target() == {
        "artifact_ref": target1.artifact_ref,
        "local_path": str(target1.local_path),
    }

    payload1 = b"prepared-data-1"
    target1.local_path.write_bytes(payload1)
    caller_meta: dict[str, Any] = {"nested": ["a"]}
    published1 = store.publish_prepared_artifact(
        target1,
        ArtifactDescriptor(
            artifact_ref=target1.artifact_ref,
            artifact_hash=sha256_ref(payload1),
            metadata=caller_meta,
        ),
    )
    caller_meta["nested"].append("mutated")
    assert published1.artifact_hash == sha256_ref(payload1)
    assert published1.metadata == {"nested": ("a",)}
    assert store.exists(published1.artifact_ref) is True
    assert store.verify(published1.artifact_ref, published1.artifact_hash) is True
    # No leftover .seal.*.bin in publication directory.
    assert [p.name for p in store.get(published1.artifact_ref).parent.iterdir()] == ["artifact.bin"]

    # Optional claimed hash absent (None): Core still computes actual SHA-256.
    target2 = store.allocate_preprocessing_staging(workflow_id, operation_id)
    payload2 = b"prepared-data-2"
    target2.local_path.write_bytes(payload2)
    published2 = store.publish_prepared_artifact(
        target2,
        ArtifactDescriptor(artifact_ref=target2.artifact_ref, artifact_hash=None),
    )
    assert published2.artifact_hash == sha256_ref(payload2)
    assert store.verify(published2.artifact_ref, published2.artifact_hash) is True


def test_publish_prepared_artifact_rejects_invalid_foreign_missing_and_mismatched_inputs(
    tmp_path: Path,
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    workflow_id = uuid.uuid4()
    operation_id = uuid.uuid4()
    candidate_id = uuid.uuid4()
    target = store.allocate_preprocessing_staging(
        workflow_id, operation_id, candidate_id=candidate_id
    )

    # Duplicate candidate allocation fails exclusively.
    with pytest.raises(ArtifactCollisionError):
        store.allocate_preprocessing_staging(workflow_id, operation_id, candidate_id=candidate_id)

    # Missing output.bin (only .part present) fails integrity check.
    target.local_path.with_name("output.bin.part").write_bytes(b"partial")
    with pytest.raises(ArtifactIntegrityError):
        store.publish_prepared_artifact(
            target, ArtifactDescriptor(artifact_ref=target.artifact_ref)
        )

    # Directory in place of output.bin fails integrity check.
    target.local_path.mkdir()
    with pytest.raises(ArtifactIntegrityError):
        store.publish_prepared_artifact(
            target, ArtifactDescriptor(artifact_ref=target.artifact_ref)
        )
    target.local_path.rmdir()

    # Valid regular file for remaining rejection checks.
    payload = b"real-candidate-bytes"
    target.local_path.write_bytes(payload)

    # Foreign / non-canonical / wrong-scheme descriptors fail reference check.
    other_id = uuid.uuid4()
    for bad_ref in (
        "fake://prepared-data",
        "file:///tmp/output.bin",
        f"local://staging/{other_id}/{operation_id}/{candidate_id}/output.bin",
        f"local://prepared/{workflow_id}/{operation_id}/{candidate_id}/artifact.bin",
        target.artifact_ref.upper(),
    ):
        with pytest.raises(ArtifactReferenceError):
            store.publish_prepared_artifact(target, ArtifactDescriptor(artifact_ref=bad_ref))

    # Mismatched or malformed claimed hash fails BEFORE creating publication output.
    with pytest.raises(ArtifactIntegrityError):
        store.publish_prepared_artifact(
            target,
            ArtifactDescriptor(
                artifact_ref=target.artifact_ref, artifact_hash="sha256:" + "0" * 64
            ),
        )
    with pytest.raises(ArtifactIntegrityError):
        store.publish_prepared_artifact(
            target,
            ArtifactDescriptor(artifact_ref=target.artifact_ref, artifact_hash="bad-hash"),
        )
    with pytest.raises(ArtifactIntegrityError):
        store.publish_prepared_artifact(
            target,
            ArtifactDescriptor(artifact_ref=target.artifact_ref, metadata={"x": float("inf")}),
        )

    # Duplicate publication_id fails with ArtifactCollisionError.
    fixed_pub = uuid.uuid4()
    store.publish_prepared_artifact(
        target, ArtifactDescriptor(artifact_ref=target.artifact_ref), publication_id=fixed_pub
    )
    with pytest.raises(ArtifactCollisionError):
        store.publish_prepared_artifact(
            target, ArtifactDescriptor(artifact_ref=target.artifact_ref), publication_id=fixed_pub
        )


def test_candidate_mutation_during_copy_fails_integrity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    target = store.allocate_preprocessing_staging(uuid.uuid4(), uuid.uuid4())
    target.local_path.write_bytes(b"initial-bytes")

    real_os_read = os.read

    def mutating_read(fd: int, length: int) -> bytes:
        data = real_os_read(fd, length)
        if data == b"initial-bytes":
            target.local_path.write_bytes(b"changed-mid-copy!!")
        return data

    monkeypatch.setattr(os, "read", mutating_read)
    with pytest.raises(ArtifactIntegrityError, match="mutated"):
        store.publish_prepared_artifact(
            target, ArtifactDescriptor(artifact_ref=target.artifact_ref)
        )


def test_confinement_rejects_symlinks_and_junctions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = LocalArtifactStore(tmp_path / "artifacts")
    escape_dir = tmp_path / "outside"
    escape_dir.mkdir()
    secret = escape_dir / "secret.bin"
    secret.write_bytes(b"secret")

    # Deterministic check: simulated NTFS junction detection via os.lstat (no Path.is_junction).
    _forbid_path_link_helpers(monkeypatch)
    evil_dir = store.root / "models" / "evil"
    real_lstat = os.lstat

    def fake_junction_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if Path(path) == evil_dir:
            return _fake_stat_result(
                mode=stat.S_IFDIR | 0o700,
                reparse_tag=getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
            )
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", fake_junction_lstat)
    with pytest.raises(ArtifactConfinementError):
        store.put(b"data", "models/evil/weights.bin")

    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)

    # Real OS symlink check when permitted by the host OS.
    store.put(b"clean", "models/safe/clean.bin")
    link_path = store.root / "models" / "linked.bin"
    try:
        link_path.symlink_to(secret)
    except OSError:
        pytest.skip("Host does not permit creating filesystem symlinks without elevation")
    with pytest.raises(ArtifactConfinementError):
        store.get("local://models/linked.bin")


def test_core14_read_only_no_mkdir_non_dir_ancestors_and_del_key_rejection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)

    # 1. Read paths never create missing ARTIFACT_ROOT.
    missing_root = tmp_path / "never_created_root"
    store = LocalArtifactStore(missing_root)
    assert store.exists("local://datasets/ds1/item.bin") is False
    assert not missing_root.exists()
    with pytest.raises(ArtifactNotFoundError):
        store.get("local://datasets/ds1/item.bin")
    assert not missing_root.exists()
    with pytest.raises(ArtifactNotFoundError):
        store.verify("local://datasets/ds1/item.bin", "sha256:" + "0" * 64)
    assert not missing_root.exists()

    # 2. DEL (0x7F) control char rejected in logical keys.
    with pytest.raises(ArtifactReferenceError, match="forbidden characters"):
        store.put(b"x", "models/a/bad\x7fkey.bin")
    with pytest.raises(ArtifactReferenceError, match="forbidden characters"):
        store.exists("local://models/a/bad\x7fkey.bin")

    # 3. Non-directory root or root ancestor fails closed with ArtifactConfinementError.
    blocker_file = tmp_path / "file_blocker"
    blocker_file.write_bytes(b"not-a-dir")
    for bad_root in (blocker_file, blocker_file / "nested_root"):
        bad_store = LocalArtifactStore(bad_root)
        with pytest.raises(ArtifactConfinementError):
            bad_store.exists("local://models/a/b.bin")
        with pytest.raises(ArtifactConfinementError):
            bad_store.put(b"x", "models/a/b.bin")

    # 4. Regular file in place of intermediate logical-key directory fails with confinement error.
    real_root = tmp_path / "real_artifacts"
    real_store = LocalArtifactStore(real_root)
    real_store.put(b"leaf", "models/blocker")
    with pytest.raises(ArtifactConfinementError):
        real_store.exists("local://models/blocker/child.bin")
    with pytest.raises(ArtifactConfinementError):
        real_store.get("local://models/blocker/child.bin")
    with pytest.raises(ArtifactConfinementError):
        real_store.put(b"x", "models/blocker/child.bin")


def _fake_stat_result(*, mode: int = stat.S_IFDIR | 0o700, reparse_tag: int = 0) -> os.stat_result:
    return cast(
        os.stat_result,
        SimpleNamespace(
            st_mode=mode,
            st_size=0,
            st_mtime_ns=0,
            st_ino=1,
            st_dev=1,
            st_reparse_tag=reparse_tag,
        ),
    )


def _forbid_path_link_helpers(monkeypatch: pytest.MonkeyPatch) -> None:
    def _forbidden(self: Path) -> bool:
        raise AssertionError(
            "W2-A confinement must use os.lstat(), not Path.is_symlink/is_junction"
        )

    monkeypatch.setattr(Path, "is_symlink", _forbidden)
    monkeypatch.setattr(Path, "is_junction", _forbidden)


def test_allocate_evaluation_staging_happy_path_and_validation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    store = LocalArtifactStore(tmp_path / "artifacts")
    wf_id = uuid.uuid4()
    run_id = uuid.uuid4()
    cand_id = uuid.uuid4()

    staging = store.allocate_evaluation_staging(wf_id, run_id, candidate_id=cand_id)
    assert isinstance(staging, AssignedEvaluationStaging)
    assert staging.workflow_id == wf_id
    assert staging.evaluation_run_id == run_id
    assert staging.candidate_id == cand_id
    assert staging.staging_prefix == f"local://staging/{wf_id}/{run_id}/{cand_id}"
    assert staging.staging_dir.is_dir()
    assert staging.staging_dir.resolve(strict=True).is_relative_to(store.root.resolve(strict=True))

    with pytest.raises(ArtifactCollisionError):
        store.allocate_evaluation_staging(wf_id, run_id, candidate_id=cand_id)

    class UUIDSubclass(uuid.UUID):
        pass

    sub_uuid = UUIDSubclass(str(uuid.uuid4()))
    for bad_args in (
        (cast(Any, "not-a-uuid"), run_id, None),
        (wf_id, cast(Any, 123), None),
        (sub_uuid, run_id, None),
        (wf_id, sub_uuid, None),
        (wf_id, run_id, sub_uuid),
        (wf_id, run_id, cast(Any, "bad-cid")),
    ):
        with pytest.raises(ArtifactReferenceError):
            store.allocate_evaluation_staging(bad_args[0], bad_args[1], candidate_id=bad_args[2])


@pytest.mark.parametrize(
    ("mode", "reparse_tag"),
    [
        (stat.S_IFLNK | 0o777, 0),
        (stat.S_IFDIR | 0o700, getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C)),
        (stat.S_IFDIR | 0o700, getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003)),
    ],
)
@pytest.mark.parametrize("bad_segment", ["root", "staging", "wf", "run", "cand"])
def test_allocate_evaluation_staging_confinement_rejects_links_before_mkdir(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mode: int,
    reparse_tag: int,
    bad_segment: str,
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    root = tmp_path / "artifacts"
    store = LocalArtifactStore(root)
    wf_id = uuid.uuid4()
    run_id = uuid.uuid4()
    cand_id = uuid.uuid4()

    target_by_segment = {
        "root": root,
        "staging": root / "staging",
        "wf": root / "staging" / str(wf_id),
        "run": root / "staging" / str(wf_id) / str(run_id),
        "cand": root / "staging" / str(wf_id) / str(run_id) / str(cand_id),
    }
    bad_path = target_by_segment[bad_segment]
    if bad_segment != "root":
        bad_path.parent.mkdir(parents=True, exist_ok=True)
    real_lstat = os.lstat
    real_os_mkdir = os.mkdir
    attempted_mkdirs: list[Path] = []
    created_mkdirs: list[Path] = []

    def fake_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if Path(path) == bad_path:
            return _fake_stat_result(mode=mode, reparse_tag=reparse_tag)
        return real_lstat(path, *args, **kwargs)

    def spy_os_mkdir(path: Any, *args: Any, **kwargs: Any) -> None:
        attempted_mkdirs.append(Path(path))
        real_os_mkdir(path, *args, **kwargs)
        created_mkdirs.append(Path(path))

    monkeypatch.setattr(os, "lstat", fake_lstat)
    monkeypatch.setattr(os, "mkdir", spy_os_mkdir)

    with pytest.raises(ArtifactConfinementError):
        store.allocate_evaluation_staging(wf_id, run_id, candidate_id=cand_id)

    assert created_mkdirs == []
    assert [p for p in attempted_mkdirs if p == bad_path or p.is_relative_to(bad_path)] == []
    assert not (root / "staging" / str(wf_id) / str(run_id) / str(cand_id)).exists()


@pytest.mark.parametrize("injected_exc", [PermissionError("denied"), OSError("io error")])
def test_allocate_evaluation_staging_propagates_lstat_and_post_mkdir_sync_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    injected_exc: OSError,
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    root = tmp_path / "artifacts"
    store = LocalArtifactStore(root)
    wf_id = uuid.uuid4()
    run_id = uuid.uuid4()
    cand_id = uuid.uuid4()

    # 1. Direct os.lstat OSError/PermissionError must translate to ArtifactStorageIOError.
    real_lstat = os.lstat

    def failing_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if Path(path) == root / "staging":
            raise injected_exc
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", failing_lstat)
    with pytest.raises(ArtifactStorageIOError):
        store.allocate_evaluation_staging(wf_id, run_id, candidate_id=cand_id)
    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)

    # 2. Post-mkdir _sync_directory_required failure cleans up candidate_path and preserves parent.
    def failing_sync(directory: Path) -> None:
        raise injected_exc

    monkeypatch.setattr(store_module, "_sync_directory_required", failing_sync)
    with pytest.raises(ArtifactStorageIOError):
        store.allocate_evaluation_staging(wf_id, run_id, candidate_id=cand_id)

    run_staging_dir = root / "staging" / str(wf_id) / str(run_id)
    candidate_path = run_staging_dir / str(cand_id)
    assert run_staging_dir.is_dir()
    assert not candidate_path.exists()


def test_sync_directory_required_windows_and_posix_error_semantics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    target_dir = tmp_path / "sync_dir"
    target_dir.mkdir()

    # Explicit platform no-op on Windows.
    monkeypatch.setattr(store_module, "_is_windows_platform", lambda: True)
    store_module._sync_directory_required(target_dir)

    # Simulated POSIX happy path: open -> fsync -> close.
    monkeypatch.setattr(store_module, "_is_windows_platform", lambda: False)
    events: list[tuple[str, Any]] = []

    def fake_open(path: Any, flags: int) -> int:
        events.append(("open", Path(path)))
        return 77

    def fake_fsync(fd: int) -> None:
        events.append(("fsync", fd))

    def fake_close(fd: int) -> None:
        events.append(("close", fd))

    monkeypatch.setattr(os, "open", fake_open)
    monkeypatch.setattr(os, "fsync", fake_fsync)
    monkeypatch.setattr(os, "close", fake_close)
    store_module._sync_directory_required(target_dir)
    assert events == [("open", target_dir), ("fsync", 77), ("close", 77)]

    # Simulated POSIX fsync failure still closes fd and raises ArtifactStorageIOError.
    events.clear()

    def failing_fsync(fd: int) -> None:
        events.append(("fsync_fail", fd))
        raise OSError("EIO")

    monkeypatch.setattr(os, "fsync", failing_fsync)
    with pytest.raises(ArtifactStorageIOError, match="Failed required directory fsync"):
        store_module._sync_directory_required(target_dir)
    assert events == [("open", target_dir), ("fsync_fail", 77), ("close", 77)]

    # Simulated POSIX close failure while fsync already failed must NOT mask fsync error.
    events.clear()

    def failing_close(fd: int) -> None:
        events.append(("close_fail", fd))
        raise OSError("EBADF")

    monkeypatch.setattr(os, "close", failing_close)
    with pytest.raises(ArtifactStorageIOError, match="Failed required directory fsync"):
        store_module._sync_directory_required(target_dir)
    assert events == [("open", target_dir), ("fsync_fail", 77), ("close_fail", 77)]

    # Simulated POSIX close failure on normal path translates to ArtifactStorageIOError.
    events.clear()
    monkeypatch.setattr(os, "fsync", fake_fsync)
    with pytest.raises(
        ArtifactStorageIOError, match="Failed to close directory after required sync"
    ):
        store_module._sync_directory_required(target_dir)
    assert events == [("open", target_dir), ("fsync", 77), ("close_fail", 77)]
    monkeypatch.setattr(os, "close", fake_close)

    # Simulated POSIX open failure raises ArtifactStorageIOError.
    def failing_open(path: Any, flags: int) -> int:
        raise PermissionError("EACCES")

    monkeypatch.setattr(os, "open", failing_open)
    with pytest.raises(ArtifactStorageIOError):
        store_module._sync_directory_required(target_dir)


def test_publish_evaluation_artifacts_staging_only_two_instance_verify_and_ordering(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    root = tmp_path / "artifacts"
    store1 = LocalArtifactStore(root)
    store2 = LocalArtifactStore(root)
    wf_id = uuid.uuid4()
    run_id = uuid.uuid4()
    staging = store1.allocate_evaluation_staging(wf_id, run_id)

    # Empty batch returns () with zero writes under evaluations/.
    assert store1.publish_evaluation_artifacts(staging, ()) == ()
    assert not (root / "evaluations").exists()

    # Valid multi-artifact batch preserves order, canonical sha256, deep metadata detach,
    # and cross-instance durability.
    payload_a = b'{"step":1,"acc":0.95}'
    payload_b = b"confusion-matrix-binary-payload"
    (staging.staging_dir / "metrics.json").write_bytes(payload_a)
    (staging.staging_dir / "matrix.bin").write_bytes(payload_b)
    caller_meta: dict[str, Any] = {"tags": ["a"]}

    published = store1.publish_evaluation_artifacts(
        staging,
        (
            ArtifactDescriptor(
                artifact_ref=f"{staging.staging_prefix}/metrics.json",
                artifact_hash=sha256_ref(payload_a),
                metadata=caller_meta,
            ),
            ArtifactDescriptor(
                artifact_ref=f"{staging.staging_prefix}/matrix.bin",
                artifact_hash=None,
                metadata={"kind": "matrix"},
            ),
        ),
    )
    caller_meta["tags"].append("mutated")

    assert len(published) == 2
    assert published[0].artifact_ref.startswith(f"local://evaluations/{wf_id}/{run_id}/")
    assert published[0].artifact_ref.endswith("/metrics.json")
    assert published[0].artifact_hash == sha256_ref(payload_a)
    assert published[0].metadata == {"tags": ["a"]}
    assert published[1].artifact_ref.startswith(f"local://evaluations/{wf_id}/{run_id}/")
    assert published[1].artifact_ref.endswith("/matrix.bin")
    assert published[1].artifact_hash == sha256_ref(payload_b)
    assert published[1].metadata == {"kind": "matrix"}

    # Zero leftover .seal.*.bin files.
    seal_leftovers = list((root / "evaluations").rglob(".seal.*.bin"))
    assert seal_leftovers == []

    # Second store instance verifies cleanly, and detects tamper.
    monkeypatch.undo()
    for desc in published:
        assert desc.artifact_hash is not None
        assert store2.exists(desc.artifact_ref) is True
        assert store2.verify(desc.artifact_ref, desc.artifact_hash) is True
    store2.get(published[0].artifact_ref).write_bytes(b"tampered")
    assert published[0].artifact_hash is not None
    assert store2.verify(published[0].artifact_ref, published[0].artifact_hash) is False

    # Unconditional rejection of direct local://evaluations/... across BOTH store1 and store2.
    pre_put = store1.put(b"already-in-eval", f"evaluations/{wf_id}/{run_id}/pre/report.json")
    raw_dir = root / "evaluations" / str(wf_id) / str(run_id) / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / "raw.json").write_bytes(b"raw-eval")
    raw_ref = f"local://evaluations/{wf_id}/{run_id}/raw/raw.json"

    _forbid_path_link_helpers(monkeypatch)
    before_files = sorted(p.relative_to(root) for p in (root / "evaluations").rglob("*"))
    for target_store in (store1, store2):
        for rejected_ref in (
            pre_put.artifact_ref,
            raw_ref,
            "fake://eval-report",
            "file:///tmp/report.json",
            "local://models/other/model.bin",
            f" {staging.staging_prefix}/metrics.json",
            f"{staging.staging_prefix}/metrics.json ",
            f"{staging.staging_prefix}/",
            f"{staging.staging_prefix}/sub/metrics.json",
            f"{staging.staging_prefix}/sub\\metrics.json",
            f"{staging.staging_prefix}/..",
            f"{staging.staging_prefix}/.",
            f"{staging.staging_prefix}/CON.txt",
            f"{staging.staging_prefix}/report.",
            f"{staging.staging_prefix}/report ",
            f"{staging.staging_prefix}/.seal.123.bin",
            f"{staging.staging_prefix}/out.part",
            f"{staging.staging_prefix}/bad?x=1",
            f"{staging.staging_prefix}/bad\x01name",
        ):
            with pytest.raises(ArtifactReferenceError):
                target_store.publish_evaluation_artifacts(
                    staging, (ArtifactDescriptor(artifact_ref=rejected_ref),)
                )
    after_files = sorted(p.relative_to(root) for p in (root / "evaluations").rglob("*"))
    assert after_files == before_files

    # Non-regular directory, malformed hash, and non-finite metadata rejected in Phase 0.
    (staging.staging_dir / "subdir").mkdir()
    with pytest.raises(ArtifactIntegrityError):
        store1.publish_evaluation_artifacts(
            staging, (ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/subdir"),)
        )
    with pytest.raises(ArtifactIntegrityError):
        store1.publish_evaluation_artifacts(
            staging,
            (
                ArtifactDescriptor(
                    artifact_ref=f"{staging.staging_prefix}/metrics.json",
                    artifact_hash="not-a-sha",
                ),
            ),
        )
    with pytest.raises(ArtifactIntegrityError):
        store1.publish_evaluation_artifacts(
            staging,
            (
                ArtifactDescriptor(
                    artifact_ref=f"{staging.staging_prefix}/metrics.json",
                    metadata={"nan": float("nan")},
                ),
            ),
        )


def test_publish_evaluation_artifacts_missing_root_phase0_is_strictly_readonly(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    root = tmp_path / "artifacts"
    store = LocalArtifactStore(root)
    staging = store.allocate_evaluation_staging(uuid.uuid4(), uuid.uuid4())
    (staging.staging_dir / "report.json").write_bytes(b"{}")

    shutil.rmtree(root)
    assert not root.exists()

    with pytest.raises(ArtifactNotFoundError):
        store.publish_evaluation_artifacts(
            staging, (ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/report.json"),)
        )
    assert not root.exists()


def test_publish_evaluation_artifacts_phase0_phase1_atomicity_mutation_and_lstat_errors(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    root = tmp_path / "artifacts"
    store = LocalArtifactStore(root)
    wf_id = uuid.uuid4()
    run_id = uuid.uuid4()
    staging = store.allocate_evaluation_staging(wf_id, run_id)
    (staging.staging_dir / "ok.json").write_bytes(b"good-1")
    (staging.staging_dir / "bad.json").write_bytes(b"actual-2")

    # Phase 1 hash mismatch on item #2 leaves zero published files & zero .seal files.
    with pytest.raises(ArtifactIntegrityError, match="does not match"):
        store.publish_evaluation_artifacts(
            staging,
            (
                ArtifactDescriptor(
                    artifact_ref=f"{staging.staging_prefix}/ok.json",
                    artifact_hash=sha256_ref(b"good-1"),
                ),
                ArtifactDescriptor(
                    artifact_ref=f"{staging.staging_prefix}/bad.json",
                    artifact_hash="sha256:" + "0" * 64,
                ),
            ),
        )
    eval_root = root / "evaluations" / str(wf_id) / str(run_id)
    assert list(eval_root.rglob("*")) == []

    # Concurrent mutation during _stream_evaluation_file read fails and leaves zero published files.
    real_os_read = os.read

    def mutating_read(fd: int, length: int) -> bytes:
        data = real_os_read(fd, length)
        if data == b"actual-2":
            (staging.staging_dir / "bad.json").write_bytes(b"mutated-in-flight!!")
        return data

    monkeypatch.setattr(os, "read", mutating_read)
    with pytest.raises(ArtifactIntegrityError, match="mutated"):
        store.publish_evaluation_artifacts(
            staging,
            (
                ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/ok.json"),
                ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/bad.json"),
            ),
        )
    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)
    assert list(eval_root.rglob("*")) == []

    # Direct os.lstat symlink/junction on staged leaf in Phase 0 -> ArtifactConfinementError.
    real_lstat = os.lstat

    def leaf_junction_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if Path(path) == staging.staging_dir / "ok.json":
            return _fake_stat_result(
                mode=stat.S_IFREG | 0o600,
                reparse_tag=getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C),
            )
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", leaf_junction_lstat)
    with pytest.raises(ArtifactConfinementError):
        store.publish_evaluation_artifacts(
            staging, (ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/ok.json"),)
        )
    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)

    # Direct os.lstat PermissionError in Phase 0, Phase 1, and Phase 2 -> ArtifactStorageIOError.
    def phase0_perm_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if Path(path) == staging.staging_dir / "ok.json":
            raise PermissionError("phase0 lstat denied")
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", phase0_perm_lstat)
    with pytest.raises(ArtifactStorageIOError):
        store.publish_evaluation_artifacts(
            staging, (ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/ok.json"),)
        )
    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)

    # Direct os.lstat PermissionError during Phase 1 pre-seal check rolls back owned pub_dir.
    phase1_seen = False

    def phase1_perm_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        nonlocal phase1_seen
        p = Path(path)
        if not phase1_seen and p.name == "ok.json" and "evaluations" in p.parts:
            if not any(p.parent.glob(".seal.*.bin")):
                phase1_seen = True
                raise PermissionError("phase1 lstat denied")
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", phase1_perm_lstat)
    with pytest.raises(ArtifactStorageIOError):
        store.publish_evaluation_artifacts(
            staging, (ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/ok.json"),)
        )
    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)
    assert phase1_seen is True
    assert list(eval_root.rglob("*")) == []

    # Direct os.lstat PermissionError during Phase 2 check rolls back cleanly.
    phase2_seen = False

    def phase2_perm_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        nonlocal phase2_seen
        p = Path(path)
        if not phase2_seen and p.name == "ok.json" and "evaluations" in p.parts:
            # First time evaluations/.../ok.json is lstat'd is Phase 1 pre-check;
            # fail on the Phase 2 pre-publish lstat of final_path (after seal file exists).
            if any(p.parent.glob(".seal.*.bin")):
                phase2_seen = True
                raise PermissionError("phase2 lstat denied")
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", phase2_perm_lstat)
    with pytest.raises(ArtifactStorageIOError):
        store.publish_evaluation_artifacts(
            staging, (ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/ok.json"),)
        )
    monkeypatch.undo()
    assert phase2_seen is True
    assert list(eval_root.rglob("*")) == []


@pytest.mark.parametrize("injected_exc", [ArtifactStorageIOError("sync fail"), OSError("EIO")])
def test_publish_evaluation_artifacts_first_item_post_mkdir_sync_failure_preserves_run_eval_dir(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    injected_exc: Exception,
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    root = tmp_path / "artifacts"
    store = LocalArtifactStore(root)
    wf_id = uuid.uuid4()
    run_id = uuid.uuid4()
    staging = store.allocate_evaluation_staging(wf_id, run_id)
    (staging.staging_dir / "first.json").write_bytes(b"first-payload")

    # Pre-create an empty run_eval_dir before publish_evaluation_artifacts().
    run_eval_dir = root / "evaluations" / str(wf_id) / str(run_id)
    run_eval_dir.mkdir(parents=True, exist_ok=False)
    assert list(run_eval_dir.iterdir()) == []

    created_pub_dirs: list[Path] = []
    real_mkdir = os.mkdir

    def spy_mkdir(path: Any, mode: int = 0o777) -> None:
        real_mkdir(path, mode)
        created_pub_dirs.append(Path(path))

    def fail_first_sync(directory: Path) -> None:
        raise injected_exc

    monkeypatch.setattr(os, "mkdir", spy_mkdir)
    monkeypatch.setattr(store_module, "_sync_directory_required", fail_first_sync)

    with pytest.raises(ArtifactStorageIOError):
        store.publish_evaluation_artifacts(
            staging, (ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/first.json"),)
        )

    assert len(created_pub_dirs) == 1
    assert not created_pub_dirs[0].exists()
    assert run_eval_dir.is_dir()
    assert list(run_eval_dir.iterdir()) == []


def test_publish_evaluation_artifacts_o_excl_seal_collision_preserves_sentinel_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    root = tmp_path / "artifacts"
    store = LocalArtifactStore(root)
    wf_id = uuid.uuid4()
    run_id = uuid.uuid4()
    staging = store.allocate_evaluation_staging(wf_id, run_id)
    (staging.staging_dir / "one.json").write_bytes(b"one")
    (staging.staging_dir / "two.json").write_bytes(b"two")

    sentinel_bytes = b"PRE-EXISTING-SENTINEL-DO-NOT-DELETE"
    sentinel_paths: list[Path] = []
    seal_open_calls = 0
    real_os_open = os.open

    def colliding_os_open(path: Any, flags: int, mode: int = 0o777) -> int:
        nonlocal seal_open_calls
        p = Path(path)
        if p.name.startswith(".seal.") and (flags & os.O_EXCL):
            seal_open_calls += 1
            if seal_open_calls == 2:
                # Plant a pre-existing colliding sentinel file before O_EXCL executes.
                p.write_bytes(sentinel_bytes)
                sentinel_paths.append(p)
        return real_os_open(path, flags, mode)

    monkeypatch.setattr(os, "open", colliding_os_open)

    with pytest.raises(ArtifactCollisionError):
        store.publish_evaluation_artifacts(
            staging,
            (
                ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/one.json"),
                ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/two.json"),
            ),
        )

    assert len(sentinel_paths) == 1
    sentinel_path = sentinel_paths[0]
    assert sentinel_path.is_file()
    assert sentinel_path.read_bytes() == sentinel_bytes

    # Item 1's directory and seal must have been completely rolled back.
    run_eval_dir = root / "evaluations" / str(wf_id) / str(run_id)
    remaining_dirs = list(run_eval_dir.iterdir())
    assert remaining_dirs == [sentinel_path.parent]
    assert list(sentinel_path.parent.iterdir()) == [sentinel_path]


def test_publish_evaluation_artifacts_phase2_rollback_preserves_sibling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    root = tmp_path / "artifacts"
    store = LocalArtifactStore(root)
    wf_id = uuid.uuid4()
    run_id = uuid.uuid4()
    staging = store.allocate_evaluation_staging(wf_id, run_id)
    (staging.staging_dir / "a.json").write_bytes(b"payload-a")
    (staging.staging_dir / "b.json").write_bytes(b"payload-b")

    # Pre-existing sibling artifact under evaluations/<wf>/<run>/<prior_pub_id>/prior.json.
    prior_pub_id = uuid.uuid4()
    prior_dir = root / "evaluations" / str(wf_id) / str(run_id) / str(prior_pub_id)
    prior_dir.mkdir(parents=True, exist_ok=False)
    prior_file = prior_dir / "prior.json"
    prior_bytes = b'{"prior":"keep-me"}'
    prior_file.write_bytes(prior_bytes)
    run_eval_dir = prior_dir.parent

    # Subcase A: 2-item batch where item #2 fails readback verification right after rename/link.
    verify_calls = 0
    real_verify = LocalArtifactStore._verify_published_evaluation_file

    def fail_second_readback(final_path: Path, expected_hash: str, expected_size: int) -> None:
        nonlocal verify_calls
        verify_calls += 1
        if verify_calls == 2:
            raise ArtifactIntegrityError("simulated readback corruption on item 2")
        real_verify(final_path, expected_hash, expected_size)

    monkeypatch.setattr(
        LocalArtifactStore,
        "_verify_published_evaluation_file",
        staticmethod(fail_second_readback),
    )
    with pytest.raises(ArtifactIntegrityError, match="readback corruption"):
        store.publish_evaluation_artifacts(
            staging,
            (
                ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/a.json"),
                ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/b.json"),
            ),
        )
    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)

    assert list(run_eval_dir.iterdir()) == [prior_dir]
    assert prior_file.read_bytes() == prior_bytes

    # Subcase B: Simulated POSIX path where os.unlink fails right after os.link succeeds.
    monkeypatch.setattr(store_module, "_is_windows_platform", lambda: False)
    monkeypatch.setattr(store_module, "_sync_directory_required", lambda _d: None)
    real_unlink = os.unlink
    unlink_failed_once = False

    def fail_first_seal_unlink(path: Any, *args: Any, **kwargs: Any) -> None:
        nonlocal unlink_failed_once
        if not unlink_failed_once and Path(path).name.startswith(".seal."):
            unlink_failed_once = True
            raise OSError("simulated post-link unlink EIO")
        real_unlink(path, *args, **kwargs)

    monkeypatch.setattr(os, "unlink", fail_first_seal_unlink)
    with pytest.raises(ArtifactStorageIOError):
        store.publish_evaluation_artifacts(
            staging,
            (ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/a.json"),),
        )
    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)
    assert unlink_failed_once is True
    assert list(run_eval_dir.iterdir()) == [prior_dir]
    assert prior_file.read_bytes() == prior_bytes

    # Subcase C: Simulated POSIX path where post-link _sync_directory_required fails.
    monkeypatch.setattr(store_module, "_is_windows_platform", lambda: False)
    sync_calls = 0

    def fail_phase2_sync(directory: Path) -> None:
        nonlocal sync_calls
        sync_calls += 1
        # Calls 1 & 2 are Phase 1 post-mkdir syncs on run_eval_dir; call 3 is Phase 2 pub_dir sync.
        if directory != run_eval_dir:
            raise ArtifactStorageIOError("simulated phase2 dir fsync failure")

    monkeypatch.setattr(store_module, "_sync_directory_required", fail_phase2_sync)
    with pytest.raises(ArtifactStorageIOError, match="phase2 dir fsync failure"):
        store.publish_evaluation_artifacts(
            staging,
            (
                ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/a.json"),
                ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/b.json"),
            ),
        )
    monkeypatch.undo()
    assert sync_calls >= 3
    assert list(run_eval_dir.iterdir()) == [prior_dir]
    assert prior_file.read_bytes() == prior_bytes


def test_publish_evaluation_artifacts_hardening_and_edge_cases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _forbid_path_link_helpers(monkeypatch)
    root = tmp_path / "artifacts"
    store = LocalArtifactStore(root)
    wf_id = uuid.uuid4()
    run_id = uuid.uuid4()
    staging = store.allocate_evaluation_staging(wf_id, run_id)

    # 1. Reject str/bytes/bytearray passed directly as descriptors (empty or non-empty).
    for bad_descriptors in ("", "abc", b"", b"abc", bytearray()):
        with pytest.raises(
            ArtifactReferenceError, match="Expected a sequence of ArtifactDescriptor instances"
        ):
            store.publish_evaluation_artifacts(staging, cast(Any, bad_descriptors))
    assert not (root / "evaluations").exists()

    # 2. Regular-file ancestor of root raises ArtifactConfinementError in _verify_existing_root().
    regular_ancestor = tmp_path / "not_a_directory"
    regular_ancestor.write_bytes(b"file-not-dir")
    bad_root_store = LocalArtifactStore(regular_ancestor / "child_root")
    with pytest.raises(ArtifactConfinementError, match="collides with non-directory"):
        bad_root_store._verify_existing_root()
    forged_staging = AssignedEvaluationStaging(
        workflow_id=wf_id,
        evaluation_run_id=run_id,
        candidate_id=staging.candidate_id,
        staging_prefix=staging.staging_prefix,
        staging_dir=regular_ancestor
        / "child_root"
        / "staging"
        / str(wf_id)
        / str(run_id)
        / str(staging.candidate_id),
    )
    with pytest.raises(ArtifactConfinementError, match="collides with non-directory"):
        bad_root_store.publish_evaluation_artifacts(
            forged_staging,
            (ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/report.json"),),
        )

    # 3. Phase 1 os.close(seal_fd) error must NOT double-close seal_fd and rolls back cleanly.
    (staging.staging_dir / "close_err.json").write_bytes(b"close-error-payload")
    real_os_open = os.open
    real_os_close = os.close
    tracked_seal_fds: list[int] = []
    close_attempts_by_fd: dict[int, int] = {}

    def tracking_open(path: Any, flags: int, mode: int = 0o777) -> int:
        fd = real_os_open(path, flags, mode)
        if Path(path).name.startswith(".seal.") and (flags & os.O_EXCL):
            tracked_seal_fds.append(fd)
        return fd

    def failing_seal_close(fd: int) -> None:
        if fd in tracked_seal_fds:
            close_attempts_by_fd[fd] = close_attempts_by_fd.get(fd, 0) + 1
            real_os_close(fd)
            raise OSError("simulated delayed-write EIO on close")
        real_os_close(fd)

    monkeypatch.setattr(os, "open", tracking_open)
    monkeypatch.setattr(os, "close", failing_seal_close)
    with pytest.raises(ArtifactStorageIOError):
        store.publish_evaluation_artifacts(
            staging,
            (ArtifactDescriptor(artifact_ref=f"{staging.staging_prefix}/close_err.json"),),
        )
    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)
    assert len(tracked_seal_fds) == 1
    assert close_attempts_by_fd == {tracked_seal_fds[0]: 1}
    eval_root = root / "evaluations" / str(wf_id) / str(run_id)
    assert list(eval_root.rglob("*")) == []

    # 4. 0-byte empty file, multi-chunk (> 64 KiB) file, and duplicate staged descriptors in batch.
    empty_payload = b""
    multi_chunk_payload = bytes(i % 251 for i in range(131_077))
    dup_payload = b'{"dup":true}'
    (staging.staging_dir / "empty.bin").write_bytes(empty_payload)
    (staging.staging_dir / "large.bin").write_bytes(multi_chunk_payload)
    (staging.staging_dir / "dup.json").write_bytes(dup_payload)
    meta_first: dict[str, Any] = {"copy": [1]}
    meta_second: dict[str, Any] = {"copy": [2]}

    published = store.publish_evaluation_artifacts(
        staging,
        (
            ArtifactDescriptor(
                artifact_ref=f"{staging.staging_prefix}/empty.bin",
                artifact_hash=sha256_ref(empty_payload),
            ),
            ArtifactDescriptor(
                artifact_ref=f"{staging.staging_prefix}/large.bin",
                artifact_hash=sha256_ref(multi_chunk_payload),
            ),
            ArtifactDescriptor(
                artifact_ref=f"{staging.staging_prefix}/dup.json",
                artifact_hash=sha256_ref(dup_payload),
                metadata=meta_first,
            ),
            ArtifactDescriptor(
                artifact_ref=f"{staging.staging_prefix}/dup.json",
                artifact_hash=None,
                metadata=meta_second,
            ),
        ),
    )
    meta_first["copy"].append(99)
    meta_second["copy"].append(100)

    assert len(published) == 4
    assert published[0].artifact_hash == sha256_ref(empty_payload)
    assert published[1].artifact_hash == sha256_ref(multi_chunk_payload)
    assert published[2].artifact_hash == sha256_ref(dup_payload)
    assert published[3].artifact_hash == sha256_ref(dup_payload)
    assert published[2].artifact_ref != published[3].artifact_ref
    assert published[2].metadata == {"copy": [1]}
    assert published[3].metadata == {"copy": [2]}

    monkeypatch.undo()
    assert store.get(published[0].artifact_ref).read_bytes() == empty_payload
    assert store.get(published[1].artifact_ref).read_bytes() == multi_chunk_payload
    assert store.get(published[2].artifact_ref).read_bytes() == dup_payload
    assert store.get(published[3].artifact_ref).read_bytes() == dup_payload
    for desc in published:
        assert desc.artifact_hash is not None
        assert store.verify(desc.artifact_ref, desc.artifact_hash) is True


def test_w2e_verify_root_accessible_read_only_and_direct_lstat(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """W2-E1/W2-E2 CLI-02 + QA-08: strictly read-only root verification via direct os.lstat()."""
    _forbid_path_link_helpers(monkeypatch)

    # 1. Missing root -> ArtifactNotFoundError, and NEVER creates the directory!
    missing_root = tmp_path / "does_not_exist"
    missing_store = LocalArtifactStore(missing_root)
    with pytest.raises(ArtifactNotFoundError):
        missing_store.verify_root_accessible()
    assert not missing_root.exists()

    # 2. Regular file at root -> ArtifactConfinementError
    file_root = tmp_path / "regular_file"
    file_root.write_bytes(b"not a dir")
    with pytest.raises(ArtifactConfinementError):
        LocalArtifactStore(file_root).verify_root_accessible()

    # 3. Valid directory -> returns resolved path
    valid_root = tmp_path / "valid_artifacts"
    valid_root.mkdir()
    valid_store = LocalArtifactStore(valid_root)
    assert valid_store.verify_root_accessible() == valid_root.resolve(strict=True)

    # 4. Simulated symlink/junction at root via os.lstat -> ArtifactConfinementError
    real_lstat = os.lstat

    def symlink_lstat(path: Any, *args: Any, **kwargs: Any) -> os.stat_result:
        if Path(path) == valid_root:
            return os.stat_result((stat.S_IFLNK | 0o777, 0, 0, 1, 0, 0, 0, 0, 0, 0))
        return real_lstat(path, *args, **kwargs)

    monkeypatch.setattr(os, "lstat", symlink_lstat)
    with pytest.raises(ArtifactConfinementError, match="symlinks or junctions"):
        valid_store.verify_root_accessible()
    monkeypatch.setattr(os, "lstat", real_lstat)

    # 5. Unreadable directory (os.scandir OSError) -> ArtifactStorageIOError
    monkeypatch.setattr(os, "scandir", lambda _p: (_ for _ in ()).throw(PermissionError("denied")))
    with pytest.raises(ArtifactStorageIOError, match="not readable"):
        valid_store.verify_root_accessible()
    monkeypatch.undo()
    _forbid_path_link_helpers(monkeypatch)

    # 6. POSIX non-writable check via _is_windows_platform=False + os.access=False
    import ai_lifecycle.infrastructure.local_artifact_store as las_mod

    monkeypatch.setattr(las_mod, "_is_windows_platform", lambda: False)
    monkeypatch.setattr(os, "access", lambda _p, _m: False)
    with pytest.raises(ArtifactStorageIOError, match="not writable"):
        valid_store.verify_root_accessible()


def test_w2e_multithreaded_put_and_publish_prepared_collision(tmp_path: Path) -> None:
    """W2-E2 QA-08: 8-thread concurrent collision yields exactly 1 winner and 7 collisions."""
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    store = LocalArtifactStore(tmp_path / "mt_artifacts")
    workers = 8

    # 1. Concurrent store.put() on identical logical_key
    barrier_put = Barrier(workers)
    logical_key = f"models/{uuid.uuid4()}/model.bin"

    def put_worker(idx: int) -> tuple[str, Any]:
        payload = f"worker-{idx}-payload".encode()
        barrier_put.wait()
        try:
            desc = store.put(payload, logical_key)
            return ("ok", (desc, payload))
        except ArtifactCollisionError:
            return ("collision", None)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        put_results = list(pool.map(put_worker, range(workers)))

    winners = [val for kind, val in put_results if kind == "ok"]
    collisions = [kind for kind, _ in put_results if kind == "collision"]
    assert len(winners) == 1
    assert len(collisions) == workers - 1
    winner_desc, winner_bytes = winners[0]
    assert winner_desc.artifact_hash is not None
    assert store.get(winner_desc.artifact_ref).read_bytes() == winner_bytes
    assert store.verify(winner_desc.artifact_ref, winner_desc.artifact_hash) is True

    # 2. Concurrent store.publish_prepared_artifact() with same publication_id
    wf_id = uuid.uuid4()
    op_id = uuid.uuid4()
    shared_pub_id = uuid.uuid4()
    targets = []
    for idx in range(workers):
        target = store.allocate_preprocessing_staging(wf_id, op_id)
        data = f"prepared-{idx}".encode()
        target.local_path.write_bytes(data)
        targets.append((target, data))

    barrier_pub = Barrier(workers)

    def pub_worker(item: tuple[Any, bytes]) -> tuple[str, Any]:
        target, data = item
        barrier_pub.wait()
        try:
            pub = store.publish_prepared_artifact(
                target,
                ArtifactDescriptor(artifact_ref=target.artifact_ref),
                publication_id=shared_pub_id,
            )
            return ("ok", (pub, data))
        except ArtifactCollisionError:
            return ("collision", None)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        pub_results = list(pool.map(pub_worker, targets))

    pub_winners = [val for kind, val in pub_results if kind == "ok"]
    pub_collisions = [kind for kind, _ in pub_results if kind == "collision"]
    assert len(pub_winners) == 1
    assert len(pub_collisions) == workers - 1
    pub_desc, pub_bytes = pub_winners[0]
    assert store.get(pub_desc.artifact_ref).read_bytes() == pub_bytes
    assert store.verify(pub_desc.artifact_ref, pub_desc.artifact_hash) is True
