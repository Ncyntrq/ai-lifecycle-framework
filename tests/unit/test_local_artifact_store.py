import hashlib
import io
import os
import uuid
from pathlib import Path
from typing import Any

import pytest

from ai_lifecycle.domain_contract import ArtifactDescriptor
from ai_lifecycle.infrastructure import (
    ALLOWED_AREAS,
    ArtifactCollisionError,
    ArtifactConfinementError,
    ArtifactIntegrityError,
    ArtifactNotFoundError,
    ArtifactReferenceError,
    ArtifactStore,
    LocalArtifactStore,
)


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

    # Deterministic check: simulated symlink/junction detection on path components.
    monkeypatch.setattr(Path, "is_junction", lambda self: self.name == "evil")
    with pytest.raises(ArtifactConfinementError):
        store.put(b"data", "models/evil/weights.bin")

    monkeypatch.undo()

    # Real OS symlink check when permitted by the host OS.
    store.put(b"clean", "models/safe/clean.bin")
    link_path = store.root / "models" / "linked.bin"
    try:
        link_path.symlink_to(secret)
    except OSError:
        pytest.skip("Host does not permit creating filesystem symlinks without elevation")
    with pytest.raises(ArtifactConfinementError):
        store.get("local://models/linked.bin")
