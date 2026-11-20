"""Offline journal and Witness checks for the installed Windows candidate."""

import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from time import monotonic
from uuid import uuid4

import pytest

if os.name != "nt":
    pytest.skip("Requires NTFS writer lock", allow_module_level=True)
pytest.importorskip("cryptography", reason="Windows GCS qualification requires cryptography")

from ai_lifecycle.common.artifact_reference import QualifiedCloudArtifactTarget  # noqa: E402
from ai_lifecycle.infrastructure import _artifact_store_gcs_windows as windows  # noqa: E402
from ai_lifecycle.infrastructure._artifact_store_gcs_windows import (  # noqa: E402
    _Arm,
    _arm_publication,
    _FenceRejected,
    _Witness,
)


@pytest.mark.parametrize(
    "failure", ["replay", "changed", "expired", "foreign-key", "bad-signature"]
)
def test_durable_arm_survives_refused_permission(tmp_path: Path, failure: str) -> None:
    spool = tmp_path / "spool"
    spool.mkdir()
    checkpoint = tmp_path / "checkpoint"
    binding = sha256(b"bound run").hexdigest()
    arm = _Arm(uuid4(), uuid4(), uuid4(), 1, 1, 123)
    authority = _Witness(checkpoint, binding, arm.journal, arm.epoch)
    with _arm_publication(spool, arm, binding) as publication:
        with pytest.raises(OSError):
            with _arm_publication(spool, arm, binding):
                pytest.fail("Second writer acquired the same lock")
        frame = publication.challenge().encode()
        signature = authority.spend(frame, arm)
        assert b'"state":"spent"' in checkpoint.read_bytes()
        with pytest.raises(_FenceRejected):
            authority.spend(frame, arm)
        journal = spool / "journal.json"
        key = authority.public_key
        pin = sha256(key).hexdigest()
        cutoff = monotonic() + 5
        if failure == "replay":
            publication.authorize(signature, key, pin, cutoff)
        elif failure == "changed":
            journal.write_bytes(arm.encode() + b"\n")
        elif failure == "expired":
            cutoff = monotonic() - 1
        elif failure == "foreign-key":
            pin = sha256(b"previous run").hexdigest()
        else:
            signature = bytes([signature[0] ^ 1]) + signature[1:]
        with pytest.raises(_FenceRejected):
            publication.authorize(signature, key, pin, cutoff)
        assert journal.read_bytes().startswith(arm.encode())
    with pytest.raises(_FenceRejected, match="requires reconciliation"):
        with _arm_publication(spool, arm, binding):
            pytest.fail("Armed attempt was replayed")


def test_witness_refuses_unexpected_journal_revision(tmp_path: Path) -> None:
    binding = sha256(b"bound run").hexdigest()
    arm = _Arm(uuid4(), uuid4(), uuid4(), 1, 2, 123)
    checkpoint = tmp_path / "checkpoint"
    witness = _Witness(checkpoint, binding, arm.journal, arm.epoch)
    initial = checkpoint.read_bytes()
    spool = tmp_path / "spool"
    spool.mkdir()
    with _arm_publication(spool, arm, binding) as publication:
        with pytest.raises(_FenceRejected, match="revision"):
            witness.spend(publication.challenge().encode(), arm)
    assert checkpoint.read_bytes() == initial


def test_only_bound_permission_survives_witness_process_exit(tmp_path: Path) -> None:
    python = os.getenv("M3010_BASE_PYTHON")
    if not python:
        pytest.skip("Requires the M3-010 qualification worker interpreter")
    site = Path(sys.prefix) / "Lib" / "site-packages"
    launcher = Path(__file__).with_name("_artifact_store_gcs_windows_worker.py").resolve()
    binding = sha256(b"witness-exit run").hexdigest()
    arm = _Arm(uuid4(), uuid4(), uuid4(), 1, 1, 123)
    checkpoint = tmp_path / "checkpoint"
    spool = tmp_path / "spool"
    spool.mkdir()
    bootstrap = (
        "import runpy,sys;"
        "sys.path.append(sys.argv.pop(1));"
        "runpy.run_path(sys.argv.pop(1),run_name='__main__')"
    )
    command = [
        python,
        "-I",
        "-B",
        "-c",
        bootstrap,
        str(site),
        str(launcher),
        str(checkpoint),
        binding,
        str(arm.journal),
        str(arm.operation),
        str(arm.attempt),
        "1",
        "123",
    ]
    with _arm_publication(spool, arm, binding) as publication:
        frame = publication.challenge().encode()
        cutoff = monotonic() + 8
        child = subprocess.run(
            command,
            input=frame + b"\n",
            capture_output=True,
            cwd=tmp_path,
            env={k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ},
            timeout=max(0, cutoff - monotonic()),
            check=True,
        )
        key_line, pin_line, signature_line = child.stdout.splitlines()
        key = bytes.fromhex(key_line.decode("ascii"))
        assert sha256(key).hexdigest() == pin_line.decode("ascii")
        assert b'"state":"spent"' in checkpoint.read_bytes()
        publication.authorize(
            bytes.fromhex(signature_line.decode("ascii")), key, pin_line.decode("ascii"), cutoff
        )
        with pytest.raises(_FenceRejected):
            publication.challenge()
        with pytest.raises(_FenceRejected):
            publication.authorize(
                bytes.fromhex(signature_line.decode("ascii")), key, pin_line.decode("ascii"), cutoff
            )
    with pytest.raises(_FenceRejected, match="requires reconciliation"):
        with _arm_publication(spool, arm, binding):
            pytest.fail("Terminal run allowed a new arm")


def test_failed_spent_commit_prevents_signature_and_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class SigningObserver:
        def sign(self, frame: bytes) -> bytes:
            signed_frames.append(frame)
            return b""

    def fail_commit(path: Path, contents: bytes) -> None:
        assert path == checkpoint and b'"state":"spent"' in contents
        raise OSError("Injected checkpoint failure")

    binding = sha256(b"bound run").hexdigest()
    arm = _Arm(uuid4(), uuid4(), uuid4(), 1, 1, 123)
    checkpoint = tmp_path / "checkpoint"
    witness = _Witness(checkpoint, binding, arm.journal, arm.epoch)
    signed_frames: list[bytes] = []
    spool = tmp_path / "spool"
    spool.mkdir()
    with _arm_publication(spool, arm, binding) as publication:
        frame = publication.challenge().encode()
        monkeypatch.setattr(witness, "_key", SigningObserver())
        monkeypatch.setattr(windows, "_commit", fail_commit)
        with pytest.raises(OSError, match="Injected checkpoint failure"):
            witness.spend(frame, arm)
        with pytest.raises(_FenceRejected):
            witness.spend(frame, arm)
        assert signed_frames == []


@pytest.mark.parametrize("damage", ["none", "hash", "retention", "generation", "journal"])
def test_in_lock_readback_does_not_rearm_or_release_on_damage(tmp_path: Path, damage: str) -> None:
    spool = tmp_path / "spool"
    spool.mkdir()
    arm = _Arm(uuid4(), uuid4(), uuid4(), 1, 1, 4)
    identity = windows._ReadbackIdentity(
        QualifiedCloudArtifactTarget("gs", "fixture-bucket"),
        uuid4(),
        uuid4(),
        arm,
        sha256(b"data").hexdigest(),
        5,
    )
    binding = identity.binding()
    witness = _Witness(tmp_path / "checkpoint", binding, arm.journal, arm.epoch)
    with _arm_publication(spool, arm, binding) as publication:
        signature = witness.spend(publication.challenge().encode(), arm)
        cutoff = monotonic() + 5
        publication.authorize(
            signature, witness.public_key, sha256(witness.public_key).hexdigest(), cutoff
        )
        (spool / "object.bin").write_bytes(b"xxxx" if damage == "hash" else b"data")
        (spool / "effect.json").write_bytes(
            windows._canonical(
                {
                    "pin": identity.pin("2" if damage == "generation" else "1").to_uri(),
                    "marker": arm.attempt.hex,
                    "size": 4,
                    "locked": True,
                    "retain_until": 104 if damage == "retention" else 105,
                }
            )
        )
        if damage == "journal":
            (spool / "journal.json").write_bytes(arm.encode() + b"\n")
        if damage == "none":
            assert publication.verify(
                identity, "1", windows._OfflineVersion(spool), cutoff, lambda: 100
            ) == identity.pin("1")
        else:
            with pytest.raises(_FenceRejected):
                publication.verify(
                    identity, "1", windows._OfflineVersion(spool), cutoff, lambda: 100
                )
        assert (spool / "journal.json").read_bytes().startswith(arm.encode())
    with pytest.raises(_FenceRejected, match="requires reconciliation"):
        with _arm_publication(spool, arm, binding):
            pytest.fail("Readback reopened the original attempt")


@pytest.mark.parametrize("invalid", [False, True])
def test_standalone_read_only_audit_preserves_the_arm(tmp_path: Path, invalid: bool) -> None:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import (  # type: ignore[import-not-found]
        Ed25519PrivateKey,
    )

    spool = tmp_path / "spool"
    spool.mkdir()
    arm = _Arm(uuid4(), uuid4(), uuid4(), 1, 1, 4)
    identity = windows._ReadbackIdentity(
        QualifiedCloudArtifactTarget("gs", "fixture-bucket"),
        uuid4(),
        uuid4(),
        arm,
        sha256(b"data").hexdigest(),
        5,
    )
    binding = identity.binding()
    checkpoint = tmp_path / "checkpoint"
    witness = _Witness(checkpoint, binding, arm.journal, arm.epoch)
    with _arm_publication(spool, arm, binding) as publication:
        witness.spend(publication.challenge().encode(), arm)
    (spool / "object.bin").write_bytes(b"data")
    (spool / "effect.json").write_bytes(
        windows._canonical(
            {
                "pin": identity.pin("1").to_uri(),
                "marker": arm.attempt.hex,
                "size": 4,
                "locked": True,
                "retain_until": 105,
            }
        )
    )
    if invalid:
        checkpoint.write_bytes(b'{"state":"ready"}')
    key = Ed25519PrivateKey.generate()
    public = key.public_key().public_bytes_raw()
    before = {path.name: path.read_bytes() for path in spool.iterdir()}

    def audit(frame: bytes) -> bytes:
        windows._audit_spent(checkpoint, identity, binding)
        signature: bytes = key.sign(frame)
        return signature

    def reconcile() -> object:
        return windows._reconcile_only(
            spool,
            identity,
            "1",
            binding,
            audit,
            public,
            sha256(public).hexdigest(),
            windows._OfflineVersion(spool),
            monotonic() + 5,
            lambda: 100,
        )

    if invalid:
        with pytest.raises(_FenceRejected):
            reconcile()
    else:
        assert reconcile() == identity.pin("1")
    assert {path.name: path.read_bytes() for path in spool.iterdir()} == before
