"""Offline LocalArtifactStore implementing Q1/D1 sealing and P0 ArtifactStore."""

from __future__ import annotations

import hashlib
import os
import re
import stat
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, Protocol, runtime_checkable
from uuid import UUID, uuid4

from pydantic import JsonValue, TypeAdapter, ValidationError

from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.dataset.preprocessing_contracts import PublishedPreparedDataDescriptor
from ai_lifecycle.domain_contract import ArtifactDescriptor
from ai_lifecycle.infrastructure.artifact_store import (
    _ArtifactReferenceInvalid,
    _require_artifact_reference,
)

ALLOWED_AREAS: frozenset[str] = frozenset(
    {"datasets", "prepared", "models", "evaluations", "plugins"}
)

_SHA256_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")
_CHUNK_SIZE = 64 * 1024
_WINDOWS_DEVICES: frozenset[str] = frozenset(
    {
        "con",
        "prn",
        "aux",
        "nul",
        *(f"com{index}" for index in range(1, 10)),
        *(f"lpt{index}" for index in range(1, 10)),
    }
)
_JSON_OBJECT_ADAPTER = TypeAdapter(dict[str, JsonValue])
_O_BINARY = getattr(os, "O_BINARY", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)


class ArtifactStoreError(Exception):
    """Base error for LocalArtifactStore operations."""


class ArtifactReferenceError(ArtifactStoreError, ValueError):
    """Invalid, non-canonical, or foreign artifact reference or logical key."""


class ArtifactConfinementError(ArtifactStoreError):
    """Path traversal, symlink/junction escape, or non-directory ancestor detected."""


class ArtifactCollisionError(ArtifactStoreError):
    """Exclusive target or destination artifact already exists."""


class ArtifactIntegrityError(ArtifactStoreError):
    """Missing, non-regular, unstable, or hash-mismatched artifact bytes."""


class ArtifactNotFoundError(ArtifactStoreError, FileNotFoundError):
    """Requested artifact does not exist in the local store."""


class ArtifactStorageIOError(ArtifactStoreError):
    """Filesystem I/O failure during sealing, synchronization, or publication."""


@dataclass(frozen=True, slots=True)
class AssignedPreprocessingTarget:
    """Core-assigned staging target handed to PreprocessingCapability."""

    workflow_id: UUID
    operation_id: UUID
    candidate_id: UUID
    artifact_ref: str
    local_path: Path

    def to_execution_context_target(self) -> dict[str, str]:
        return {
            "artifact_ref": self.artifact_ref,
            "local_path": str(self.local_path),
        }


@runtime_checkable
class ArtifactStore(Protocol):
    """Conceptual P0 ArtifactStore interface (Implementation Plan §14)."""

    def put(
        self,
        source: Path | bytes | BinaryIO,
        logical_key: str,
        *,
        metadata: Mapping[str, Any] | None = None,
    ) -> ArtifactDescriptor: ...

    def get(self, artifact_ref: str) -> Path: ...

    def exists(self, artifact_ref: str) -> bool: ...

    def verify(self, artifact_ref: str, expected_hash: str) -> bool: ...


def _is_link_or_junction(path: Path) -> bool:
    try:
        return path.is_symlink() or path.is_junction()
    except OSError:
        return False


def _stat_identity(info: os.stat_result) -> tuple[int, int, int, int, int]:
    return (info.st_mode, info.st_size, info.st_mtime_ns, info.st_ino, info.st_dev)


def _validate_sha256_spelling(value: object, *, error_cls: type[ArtifactStoreError]) -> str:
    if not isinstance(value, str) or _SHA256_PATTERN.fullmatch(value) is None:
        raise error_cls("Expected canonical lowercase sha256:<64 hex> digest")
    return value


def _detach_strict_metadata(
    value: object, *, error_cls: type[ArtifactStoreError]
) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise error_cls("Artifact metadata must be a JSON object mapping")
    try:
        detached = json_object_value(value)
        _JSON_OBJECT_ADAPTER.validate_python(detached, strict=True)
    except (ValidationError, ValueError, TypeError) as exc:
        raise error_cls("Artifact metadata must be finite strict JSON") from exc
    if not isinstance(detached, dict):
        raise error_cls("Artifact metadata must be a JSON object")
    return detached


def _validate_logical_key(logical_key: object) -> tuple[str, ...]:
    if not isinstance(logical_key, str) or not logical_key or not logical_key.isascii():
        raise ArtifactReferenceError("Expected a non-empty ASCII logical artifact key")
    if logical_key.startswith("/") or logical_key.endswith("/"):
        raise ArtifactReferenceError("Logical artifact key must not start or end with '/'")
    if any(ch in logical_key for ch in '\\:?#"<>|*') or any(ord(ch) < 32 for ch in logical_key):
        raise ArtifactReferenceError("Logical artifact key contains forbidden characters")

    parts = logical_key.split("/")
    if len(parts) < 2 or parts[0] not in ALLOWED_AREAS:
        raise ArtifactReferenceError("Logical artifact key must start with an allowed P0 area")
    for part in parts:
        if part in {"", ".", ".."} or part.endswith((".", " ")):
            raise ArtifactReferenceError("Logical artifact key contains an invalid path segment")
        if part.split(".", 1)[0].casefold() in _WINDOWS_DEVICES:
            raise ArtifactReferenceError("Logical artifact key contains a reserved device name")

    leaf = parts[-1]
    if leaf.startswith(".seal.") or leaf.endswith(".part"):
        raise ArtifactReferenceError("Logical artifact key cannot target staging or seal files")
    return tuple(parts)


def _parse_local_uri(artifact_ref: object) -> tuple[str, ...]:
    if not isinstance(artifact_ref, str) or not artifact_ref.startswith("local://"):
        raise ArtifactReferenceError("Expected a canonical local:// artifact reference")
    return _validate_logical_key(artifact_ref.removeprefix("local://"))


def _read_and_hash_fd(fd: int) -> tuple[str, int]:
    digest = hashlib.sha256()
    total = 0
    while True:
        chunk = os.read(fd, _CHUNK_SIZE)
        if not chunk:
            break
        digest.update(chunk)
        total += len(chunk)
    return f"sha256:{digest.hexdigest()}", total


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    written = 0
    while written < len(view):
        count = os.write(fd, view[written:])
        if count <= 0:
            raise ArtifactStorageIOError("Zero-byte write while sealing artifact")
        written += count


def _sync_directory(directory: Path) -> None:
    o_rdonly = getattr(os, "O_RDONLY", 0)
    try:
        dir_fd = os.open(directory, o_rdonly)
    except OSError:
        return
    try:
        os.fsync(dir_fd)
    except OSError:
        pass
    finally:
        os.close(dir_fd)


class LocalArtifactStore:
    """Filesystem-backed ArtifactStore under ARTIFACT_ROOT with SHA-256 sealing."""

    def __init__(self, root: Path) -> None:
        if not isinstance(root, Path) or not str(root).strip():
            raise ArtifactReferenceError("Artifact root must be a non-empty Path")
        if ".." in root.parts:
            raise ArtifactConfinementError("Artifact root must not contain '..' segments")
        self._configured_root = root

    @property
    def root(self) -> Path:
        return self._configured_root

    def _ensure_safe_root(self) -> Path:
        base = (
            self._configured_root
            if self._configured_root.is_absolute()
            else Path.cwd() / self._configured_root
        )
        if ".." in base.parts:
            raise ArtifactConfinementError("Artifact root must not traverse parent directories")

        current = Path(base.anchor) if base.anchor else Path("/")
        segments = base.parts[1:] if base.anchor else base.parts
        for segment in segments:
            current = current / segment
            if _is_link_or_junction(current):
                raise ArtifactConfinementError(
                    "Artifact root path must not contain symlinks or junctions"
                )

        try:
            base.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to prepare artifact root directory") from exc

        if _is_link_or_junction(base) or not base.is_dir():
            raise ArtifactConfinementError("Artifact root must be an ordinary directory")
        return base.resolve()

    def _resolve_confined_path(
        self,
        parts: tuple[str, ...],
        *,
        create_parents: bool = False,
        exclusive_parent: bool = False,
    ) -> Path:
        resolved_root = self._ensure_safe_root()
        current = resolved_root
        parent_parts = parts[:-1]

        for index, segment in enumerate(parent_parts):
            current = current / segment
            if _is_link_or_junction(current):
                raise ArtifactConfinementError(
                    "Artifact directory path must not traverse symlinks or junctions"
                )

            is_last_parent = index == len(parent_parts) - 1
            if create_parents:
                if exclusive_parent and is_last_parent:
                    try:
                        os.mkdir(current, 0o700)
                    except FileExistsError as exc:
                        raise ArtifactCollisionError(
                            "Exclusive artifact parent directory already exists"
                        ) from exc
                    except OSError as exc:
                        raise ArtifactStorageIOError(
                            "Failed to create exclusive artifact directory"
                        ) from exc
                    _sync_directory(current.parent)
                else:
                    try:
                        current.mkdir(exist_ok=True)
                    except FileExistsError as exc:
                        raise ArtifactConfinementError(
                            "Artifact directory segment collides with non-directory"
                        ) from exc
                    except OSError as exc:
                        raise ArtifactStorageIOError(
                            "Failed to create artifact directory segment"
                        ) from exc

                if _is_link_or_junction(current) or not current.is_dir():
                    raise ArtifactConfinementError(
                        "Artifact parent path must remain an ordinary directory"
                    )
            elif current.exists() and not current.is_dir():
                raise ArtifactConfinementError("Artifact parent path is not an ordinary directory")

        leaf = current / parts[-1]
        if _is_link_or_junction(leaf):
            raise ArtifactConfinementError("Artifact file path must not be a symlink or junction")
        resolved_leaf = leaf.resolve(strict=False)
        if not resolved_leaf.is_relative_to(resolved_root):
            raise ArtifactConfinementError("Artifact path escapes configured root")
        return leaf

    def _seal_and_publish(
        self,
        reader: Callable[[Callable[[bytes], None]], None],
        final_path: Path,
        *,
        expected_hash: str | None = None,
    ) -> str:
        if expected_hash is not None:
            _validate_sha256_spelling(expected_hash, error_cls=ArtifactIntegrityError)

        if _is_link_or_junction(final_path.parent) or _is_link_or_junction(final_path):
            raise ArtifactConfinementError(
                "Artifact destination cannot traverse links or junctions"
            )
        if final_path.exists():
            raise ArtifactCollisionError("Destination artifact already exists")

        seal_path = final_path.parent / f".seal.{uuid4().hex}.bin"
        seal_fd: int | None = None
        digest = hashlib.sha256()
        byte_count = 0

        try:
            seal_fd = os.open(
                seal_path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_BINARY,
                0o600,
            )

            def write_chunk(chunk: bytes) -> None:
                nonlocal byte_count
                if not chunk:
                    return
                assert seal_fd is not None
                _write_all(seal_fd, chunk)
                digest.update(chunk)
                byte_count += len(chunk)

            reader(write_chunk)
            os.fsync(seal_fd)
            os.close(seal_fd)
            seal_fd = None

            computed_hash = f"sha256:{digest.hexdigest()}"
            if expected_hash is not None and computed_hash != expected_hash:
                raise ArtifactIntegrityError(
                    "Claimed SHA-256 digest does not match actual artifact bytes"
                )

            if _is_link_or_junction(final_path.parent) or _is_link_or_junction(final_path):
                raise ArtifactConfinementError(
                    "Artifact destination cannot traverse links or junctions"
                )
            if final_path.exists():
                raise ArtifactCollisionError("Destination artifact already exists")

            if os.name == "nt":
                os.rename(seal_path, final_path)
            else:
                os.link(seal_path, final_path)
                os.unlink(seal_path)
                _sync_directory(final_path.parent)
        except ArtifactStoreError:
            self._cleanup_seal_file(seal_path, seal_fd)
            raise
        except FileExistsError as exc:
            self._cleanup_seal_file(seal_path, seal_fd)
            raise ArtifactCollisionError("Destination artifact already exists") from exc
        except OSError as exc:
            self._cleanup_seal_file(seal_path, seal_fd)
            raise ArtifactStorageIOError(
                "Filesystem error while sealing or publishing artifact"
            ) from exc

        self._verify_published_file(final_path, computed_hash, byte_count)
        return computed_hash

    @staticmethod
    def _cleanup_seal_file(seal_path: Path, seal_fd: int | None) -> None:
        if seal_fd is not None:
            try:
                os.close(seal_fd)
            except OSError:
                pass
        try:
            if seal_path.exists() and not _is_link_or_junction(seal_path):
                seal_path.unlink()
        except OSError:
            pass

    @staticmethod
    def _verify_published_file(final_path: Path, expected_hash: str, expected_size: int) -> None:
        if _is_link_or_junction(final_path):
            raise ArtifactConfinementError("Published artifact cannot be a symlink or junction")
        try:
            fd = os.open(final_path, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW)
        except OSError as exc:
            raise ArtifactIntegrityError("Published artifact could not be reopened") from exc
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise ArtifactIntegrityError("Published artifact is not a regular file")
            actual_hash, actual_size = _read_and_hash_fd(fd)
        except OSError as exc:
            raise ArtifactIntegrityError("Failed reading back published artifact") from exc
        finally:
            os.close(fd)

        if actual_size != expected_size or actual_hash != expected_hash:
            raise ArtifactIntegrityError("Published artifact readback verification failed")

    def _stream_file(
        self,
        source_path: Path,
        write_chunk: Callable[[bytes], None],
        *,
        missing_error: type[ArtifactStoreError],
    ) -> None:
        if _is_link_or_junction(source_path):
            raise ArtifactConfinementError("Source file must not be a symlink or junction")
        try:
            pre_lstat = source_path.lstat()
        except FileNotFoundError as exc:
            raise missing_error("Source file does not exist") from exc
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to inspect source file") from exc

        if not stat.S_ISREG(pre_lstat.st_mode):
            raise ArtifactIntegrityError("Source path is not an ordinary regular file")

        try:
            fd = os.open(source_path, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW)
        except FileNotFoundError as exc:
            raise missing_error("Source file disappeared before open") from exc
        except OSError as exc:
            raise ArtifactIntegrityError("Source file could not be opened safely") from exc

        try:
            open_stat = os.fstat(fd)
            if not stat.S_ISREG(open_stat.st_mode) or _stat_identity(open_stat) != _stat_identity(
                pre_lstat
            ):
                raise ArtifactIntegrityError("Source file changed before reading")

            while True:
                chunk = os.read(fd, _CHUNK_SIZE)
                if not chunk:
                    break
                write_chunk(chunk)

            post_fstat = os.fstat(fd)
            post_lstat = source_path.lstat()
            if _stat_identity(post_fstat) != _stat_identity(open_stat) or _stat_identity(
                post_lstat
            ) != _stat_identity(open_stat):
                raise ArtifactIntegrityError("Source file mutated while reading")
        except ArtifactStoreError:
            raise
        except OSError as exc:
            raise ArtifactStorageIOError("Failed reading source file") from exc
        finally:
            os.close(fd)

    def put(
        self,
        source: Path | bytes | BinaryIO,
        logical_key: str,
        *,
        metadata: Mapping[str, Any] | None = None,
    ) -> ArtifactDescriptor:
        parts = _validate_logical_key(logical_key)
        detached_metadata = (
            {}
            if metadata is None
            else _detach_strict_metadata(metadata, error_cls=ArtifactReferenceError)
        )
        final_path = self._resolve_confined_path(parts, create_parents=True)
        if final_path.exists():
            raise ArtifactCollisionError("Target artifact already exists")

        if isinstance(source, bytes):

            def read_bytes(write_chunk: Callable[[bytes], None]) -> None:
                write_chunk(source)

            reader = read_bytes
        elif isinstance(source, Path):

            def read_path(write_chunk: Callable[[bytes], None]) -> None:
                self._stream_file(source, write_chunk, missing_error=ArtifactNotFoundError)

            reader = read_path
        elif hasattr(source, "read"):

            def read_stream(write_chunk: Callable[[bytes], None]) -> None:
                while True:
                    chunk = source.read(_CHUNK_SIZE)
                    if not chunk:
                        break
                    if not isinstance(chunk, bytes):
                        raise ArtifactReferenceError("Binary stream must yield bytes chunks")
                    write_chunk(chunk)

            reader = read_stream
        else:
            raise ArtifactReferenceError("Unsupported artifact source type")

        computed_hash = self._seal_and_publish(reader, final_path)
        return ArtifactDescriptor(
            artifact_ref=f"local://{logical_key}",
            artifact_hash=computed_hash,
            metadata=detached_metadata,
        )

    def get(self, artifact_ref: str) -> Path:
        parts = _parse_local_uri(artifact_ref)
        path = self._resolve_confined_path(parts, create_parents=False)
        if _is_link_or_junction(path):
            raise ArtifactConfinementError("Artifact path cannot be a symlink or junction")
        try:
            info = path.lstat()
        except FileNotFoundError as exc:
            raise ArtifactNotFoundError("Artifact does not exist") from exc
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to stat artifact path") from exc
        if not stat.S_ISREG(info.st_mode):
            raise ArtifactIntegrityError("Artifact path is not a regular file")
        return path

    def exists(self, artifact_ref: str) -> bool:
        parts = _parse_local_uri(artifact_ref)
        path = self._resolve_confined_path(parts, create_parents=False)
        if _is_link_or_junction(path):
            raise ArtifactConfinementError("Artifact path cannot be a symlink or junction")
        try:
            info = path.lstat()
        except FileNotFoundError:
            return False
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to stat artifact path") from exc
        return stat.S_ISREG(info.st_mode)

    def verify(self, artifact_ref: str, expected_hash: str) -> bool:
        canonical_expected = _validate_sha256_spelling(
            expected_hash, error_cls=ArtifactReferenceError
        )
        path = self.get(artifact_ref)
        try:
            fd = os.open(path, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW)
        except FileNotFoundError as exc:
            raise ArtifactNotFoundError("Artifact does not exist") from exc
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to open artifact for verification") from exc
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise ArtifactIntegrityError("Artifact path is not a regular file")
            actual_hash, _ = _read_and_hash_fd(fd)
        except OSError as exc:
            raise ArtifactStorageIOError("Failed reading artifact for verification") from exc
        finally:
            os.close(fd)
        return actual_hash == canonical_expected

    def allocate_preprocessing_staging(
        self,
        workflow_id: UUID,
        operation_id: UUID,
        *,
        candidate_id: UUID | None = None,
    ) -> AssignedPreprocessingTarget:
        if type(workflow_id) is not UUID or type(operation_id) is not UUID:
            raise ArtifactReferenceError("Workflow and operation IDs must be UUID instances")
        cid = uuid4() if candidate_id is None else candidate_id
        if type(cid) is not UUID:
            raise ArtifactReferenceError("Candidate ID must be a UUID instance")

        artifact_ref = f"local://staging/{workflow_id}/{operation_id}/{cid}/output.bin"
        try:
            _require_artifact_reference(
                artifact_ref,
                expected_reference=artifact_ref,
                workflow_id=workflow_id,
                operation_id=operation_id,
                artifact_id=cid,
            )
        except _ArtifactReferenceInvalid as exc:
            raise ArtifactReferenceError("Generated staging reference is invalid") from exc

        local_path = self._resolve_confined_path(
            ("staging", str(workflow_id), str(operation_id), str(cid), "output.bin"),
            create_parents=True,
            exclusive_parent=True,
        )
        return AssignedPreprocessingTarget(
            workflow_id=workflow_id,
            operation_id=operation_id,
            candidate_id=cid,
            artifact_ref=artifact_ref,
            local_path=local_path,
        )

    def publish_prepared_artifact(
        self,
        target: AssignedPreprocessingTarget,
        returned_descriptor: ArtifactDescriptor,
        *,
        publication_id: UUID | None = None,
    ) -> PublishedPreparedDataDescriptor:
        if not isinstance(target, AssignedPreprocessingTarget):
            raise ArtifactReferenceError("Expected AssignedPreprocessingTarget")
        if not isinstance(returned_descriptor, ArtifactDescriptor):
            raise ArtifactReferenceError("Expected ArtifactDescriptor")
        if (
            type(target.workflow_id) is not UUID
            or type(target.operation_id) is not UUID
            or type(target.candidate_id) is not UUID
        ):
            raise ArtifactReferenceError("Assigned target contains non-UUID identities")

        expected_staging = (
            f"local://staging/{target.workflow_id}/"
            f"{target.operation_id}/{target.candidate_id}/output.bin"
        )
        try:
            _require_artifact_reference(
                target.artifact_ref,
                expected_reference=expected_staging,
                workflow_id=target.workflow_id,
                operation_id=target.operation_id,
                artifact_id=target.candidate_id,
            )
            _require_artifact_reference(
                returned_descriptor.artifact_ref,
                expected_reference=target.artifact_ref,
                workflow_id=target.workflow_id,
                operation_id=target.operation_id,
                artifact_id=target.candidate_id,
            )
        except _ArtifactReferenceInvalid as exc:
            raise ArtifactReferenceError(
                "Returned staging reference does not match assigned preprocessing target"
            ) from exc

        if returned_descriptor.artifact_hash is not None:
            _validate_sha256_spelling(
                returned_descriptor.artifact_hash, error_cls=ArtifactIntegrityError
            )
        detached_metadata = _detach_strict_metadata(
            returned_descriptor.metadata, error_cls=ArtifactIntegrityError
        )

        candidate_path = self._resolve_confined_path(
            (
                "staging",
                str(target.workflow_id),
                str(target.operation_id),
                str(target.candidate_id),
                "output.bin",
            ),
            create_parents=False,
        )
        if candidate_path.resolve(strict=False) != target.local_path.resolve(strict=False):
            raise ArtifactConfinementError("Assigned local path differs from confined root path")

        pid = uuid4() if publication_id is None else publication_id
        if type(pid) is not UUID:
            raise ArtifactReferenceError("Publication ID must be a UUID instance")
        prepared_ref = (
            f"local://prepared/{target.workflow_id}/{target.operation_id}/{pid}/artifact.bin"
        )
        try:
            _require_artifact_reference(
                prepared_ref,
                expected_reference=prepared_ref,
                workflow_id=target.workflow_id,
                operation_id=target.operation_id,
                artifact_id=pid,
            )
        except _ArtifactReferenceInvalid as exc:
            raise ArtifactReferenceError("Generated prepared reference is invalid") from exc

        # Validate candidate presence and regular file status before allocating publication dir.
        if _is_link_or_junction(candidate_path):
            raise ArtifactConfinementError("Candidate file cannot be a symlink or junction")
        try:
            pre_info = candidate_path.lstat()
        except FileNotFoundError as exc:
            raise ArtifactIntegrityError("Preprocessing candidate output file is missing") from exc
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to inspect preprocessing candidate file") from exc
        if not stat.S_ISREG(pre_info.st_mode):
            raise ArtifactIntegrityError("Preprocessing candidate output is not a regular file")

        publication_path = self._resolve_confined_path(
            (
                "prepared",
                str(target.workflow_id),
                str(target.operation_id),
                str(pid),
                "artifact.bin",
            ),
            create_parents=True,
            exclusive_parent=True,
        )

        def read_candidate(write_chunk: Callable[[bytes], None]) -> None:
            self._stream_file(candidate_path, write_chunk, missing_error=ArtifactIntegrityError)

        computed_hash = self._seal_and_publish(
            read_candidate,
            publication_path,
            expected_hash=returned_descriptor.artifact_hash,
        )
        return PublishedPreparedDataDescriptor(
            artifact_ref=prepared_ref,
            artifact_hash=computed_hash,
            metadata=detached_metadata,
        )
