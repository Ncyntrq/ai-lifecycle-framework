"""Capture durable review evidence only under separate review-recording authority."""

from __future__ import annotations

import argparse
import base64
import json
import os
import subprocess
import tempfile
from collections.abc import Callable, Mapping
from datetime import UTC, datetime
from pathlib import Path

import check_agent_state as checker


def publish_exclusive(temporary: Path, destination: Path) -> None:
    """Atomic same-directory publication without overwrite on either platform."""
    if os.name == "nt":
        # Windows rename fails if the destination exists (unlike POSIX rename).
        os.rename(temporary, destination)
    else:
        os.link(temporary, destination)


def build_archive(
    root: Path,
    record: str,
    record_bytes: bytes,
    payloads: Mapping[str, bytes | None],
    *,
    method: str,
    source: str,
) -> bytes:
    """Build from one complete byte mapping; recovery never writes subject files."""
    review = checker.parse_review(root, record, record_bytes.decode("utf-8"))
    if set(payloads) != {s.path for s in review.subjects}:
        raise checker.InvalidEvidence("builder requires the entire subject mapping")
    items = []
    for subject in review.subjects:
        payload = payloads[subject.path]
        if payload is not None and not isinstance(payload, bytes):
            raise checker.InvalidEvidence("subject payload must be raw bytes or deletion")
        if not checker.matches(subject, payload):
            raise checker.InvalidEvidence(f"builder payload mismatch: {subject.path}")
        item = checker.subject_metadata(subject)
        if payload is not None:
            item["content_base64"] = base64.b64encode(payload).decode("ascii")
        items.append(item)
    artifact = {
        "schema_version": 1,
        "record": {
            "path": record,
            "sha256": checker.digest(record_bytes),
            "size": len(record_bytes),
        },
        "base_revision": review.base_revision,
        "provenance": {
            "method": method,
            "observed_at": datetime.now(UTC).isoformat(),
            "source": source,
        },
        "subjects": items,
    }
    raw = (json.dumps(artifact, ensure_ascii=True, sort_keys=True, indent=2) + "\n").encode()
    checker.validate_archive(root, review, record_bytes, raw)
    return raw


def publish_archive(
    root: Path,
    record: str,
    record_bytes: bytes,
    raw: bytes,
    recheck: Callable[[], None],
) -> tuple[str, bool]:
    """Publish a complete file atomically and exclusively; never replace evidence."""
    review = checker.parse_review(root, record, record_bytes.decode("utf-8"))
    checker.validate_archive(root, review, record_bytes, raw)
    git = checker.Git(root)
    git.base(review.base_revision)
    location = checker.archive_location(root, record)

    def stable() -> None:
        if (
            checker.ordinary_bytes(checker.safe_path(root, record), checker.MAX_ARCHIVE_BYTES)
            != record_bytes
        ):
            raise checker.InvalidEvidence("record changed during capture")
        git.base(review.base_revision)
        recheck()

    def existing() -> bool:
        try:
            current = checker.ordinary_bytes(
                checker.safe_path(root, location), checker.MAX_ARCHIVE_BYTES
            )
        except FileNotFoundError:
            return False
        checker.validate_archive(root, review, record_bytes, current)
        # Repeated capture has a new observation time. All evidence must be identical;
        # preserve the original valid provenance and bytes, without refreshing them.
        old = json.loads(current)
        new = json.loads(raw)
        if any(old["provenance"][key] != new["provenance"][key] for key in ("method", "source")):
            raise checker.InvalidEvidence("conflicting archive provenance")
        stable()
        return True

    stable()
    if existing():
        return location, False
    destination = checker.safe_path(root, location)
    destination.parent.mkdir(parents=True, exist_ok=True)
    checker.safe_path(root, location)
    fd, temporary = tempfile.mkstemp(prefix=".snapshot-", suffix=".tmp", dir=destination.parent)
    temporary_path = Path(temporary)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        stable()
        checker.safe_path(root, location)
        checker.safe_path(root, temporary_path.relative_to(root).as_posix())
        try:
            publish_exclusive(temporary_path, destination)
        except FileExistsError:
            if existing():
                return location, False
            raise checker.InvalidEvidence(
                "archive disappeared during conflicting publication"
            ) from None
        readback = checker.ordinary_bytes(
            checker.safe_path(root, location), checker.MAX_ARCHIVE_BYTES
        )
        if readback != raw:
            raise checker.InvalidEvidence("archive read-back mismatch")
        checker.validate_archive(root, review, record_bytes, readback)
        stable()
        return location, True
    finally:
        # Only this invocation's checked temporary file can be removed.
        checker.safe_path(root, temporary_path.relative_to(root).as_posix()).unlink(missing_ok=True)


def capture(root: Path, record: str) -> tuple[str, bool]:
    root = root.resolve()
    git = checker.Git(root)
    actual = Path(git.run("rev-parse", "--show-toplevel").stdout.decode().strip()).resolve()
    if actual != root:
        raise checker.InvalidEvidence("capture root differs from Git repository top-level")
    record_bytes = checker.ordinary_bytes(
        checker.safe_path(root, record), checker.MAX_ARCHIVE_BYTES
    )
    review = checker.parse_review(root, record, record_bytes.decode("utf-8"))
    if review.snapshot_path is None:
        raise checker.InvalidEvidence("new recording capture requires review binding v2")
    base = git.base(review.base_revision)
    # Validate existing artifacts even if the live files have changed since capture.
    destination = checker.safe_path(root, review.snapshot_path)
    if destination.exists():
        checker.retained_archive(root, review)
        if (
            checker.ordinary_bytes(checker.safe_path(root, record), checker.MAX_ARCHIVE_BYTES)
            != record_bytes
        ):
            raise checker.InvalidEvidence("record changed during capture")
        return review.snapshot_path, False
    kind, commit = checker.resolve_subject_snapshot(root, review, git, base)

    def read_payloads() -> dict[str, bytes | None]:
        return {
            s.path: checker.live_bytes(root, s.path) if kind == "live" else git.blob(commit, s.path)
            for s in review.subjects
        }

    payloads = read_payloads()
    raw = build_archive(
        root,
        record,
        record_bytes,
        payloads,
        method="capture",
        source=(
            f"Capture from {commit or 'live files'}; recording authority: human report in {record}"
        ),
    )

    def recheck() -> None:
        if read_payloads() != payloads:
            raise checker.InvalidEvidence("subjects changed during capture")

    return publish_archive(root, record, record_bytes, raw, recheck)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", required=True, help="canonical repository-relative v2 record")
    args = parser.parse_args(argv)
    try:
        location, created = capture(Path(__file__).resolve().parents[1], args.record)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(f"FAIL: {exc}")
        return 1
    print(f"PASS: {'captured' if created else 'already retained'} {location}; not review approval")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
