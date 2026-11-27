"""Offline LocalArtifactStore implementing Q1/D1 sealing and P0 ArtifactStore."""

from __future__ import annotations

import errno
import hashlib
import os
import re
import stat
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, BinaryIO, Literal, Protocol, overload, runtime_checkable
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


@dataclass(frozen=True, slots=True)
class AssignedEvaluationStaging:
    """Core-assigned confined staging directory handed to EvaluationCapability."""

    workflow_id: UUID
    evaluation_run_id: UUID
    candidate_id: UUID
    staging_prefix: str
    staging_dir: Path


@dataclass(frozen=True, slots=True)
class _PreparedEvaluationSeal:
    index: int
    logical_key: str
    seal_path: Path
    final_path: Path
    computed_hash: str
    byte_count: int
    detached_meta: dict[str, Any]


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
    if any(ch in logical_key for ch in '\\:?#"<>|*') or any(
        ord(ch) < 32 or ord(ch) == 0x7F for ch in logical_key
    ):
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


def _is_link_or_junction_stat(info: os.stat_result) -> bool:
    if stat.S_ISLNK(info.st_mode):
        return True
    reparse_tag = getattr(info, "st_reparse_tag", 0)
    return reparse_tag in (
        getattr(stat, "IO_REPARSE_TAG_SYMLINK", 0xA000000C),
        getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", 0xA0000003),
    )


@overload
def _require_not_link_or_junction(
    path: Path,
    message: str,
    *,
    allow_missing: Literal[False],
    missing_error: type[ArtifactStoreError] = ArtifactNotFoundError,
) -> os.stat_result: ...


@overload
def _require_not_link_or_junction(
    path: Path,
    message: str,
    *,
    allow_missing: Literal[True],
    missing_error: type[ArtifactStoreError] = ArtifactNotFoundError,
) -> os.stat_result | None: ...


def _require_not_link_or_junction(
    path: Path,
    message: str,
    *,
    allow_missing: bool,
    missing_error: type[ArtifactStoreError] = ArtifactNotFoundError,
) -> os.stat_result | None:
    try:
        info = os.lstat(path)
    except FileNotFoundError as exc:
        if allow_missing:
            return None
        raise missing_error("Required artifact path does not exist") from exc
    except OSError as exc:
        raise ArtifactStorageIOError("Failed to inspect artifact path via lstat") from exc
    if _is_link_or_junction_stat(info):
        raise ArtifactConfinementError(message)
    return info


def _is_windows_platform() -> bool:
    return os.name == "nt"


def _sync_directory_required(directory: Path) -> None:
    if _is_windows_platform():
        # Windows CRT os.open(dir, os.O_RDONLY) unconditionally raises PermissionError (Errno 13).
        return
    o_rdonly = getattr(os, "O_RDONLY", 0)
    try:
        dir_fd = os.open(directory, o_rdonly)
    except OSError as exc:
        raise ArtifactStorageIOError("Failed to open directory for required sync") from exc
    fsync_failed = False
    try:
        os.fsync(dir_fd)
    except OSError as exc:
        fsync_failed = True
        raise ArtifactStorageIOError("Failed required directory fsync") from exc
    except BaseException:
        fsync_failed = True
        raise
    finally:
        try:
            os.close(dir_fd)
        except OSError as exc:
            if not fsync_failed:
                raise ArtifactStorageIOError(
                    "Failed to close directory after required sync"
                ) from exc


def _validate_evaluation_leaf(leaf: object) -> str:
    if not isinstance(leaf, str) or not leaf or not leaf.isascii():
        raise ArtifactReferenceError("Expected a non-empty ASCII evaluation artifact filename")
    if "/" in leaf or "\\" in leaf:
        raise ArtifactReferenceError("Evaluation artifact filename must be a single path segment")
    if any(ch in leaf for ch in '\\:?#"<>|*') or any(
        ord(ch) < 32 or ord(ch) == 0x7F for ch in leaf
    ):
        raise ArtifactReferenceError("Evaluation artifact filename contains forbidden characters")
    if leaf in {".", ".."} or leaf.endswith((".", " ")):
        raise ArtifactReferenceError("Evaluation artifact filename is invalid")
    if leaf.split(".", 1)[0].casefold() in _WINDOWS_DEVICES:
        raise ArtifactReferenceError("Evaluation artifact filename uses a reserved device name")
    if leaf.startswith(".seal.") or leaf.endswith(".part"):
        raise ArtifactReferenceError(
            "Evaluation artifact filename cannot target staging or seal files"
        )
    return leaf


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

    def _ensure_safe_root(self, *, create_root: bool = True) -> Path:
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
            seg_info = _require_not_link_or_junction(
                current,
                "Artifact root path must not contain symlinks or junctions",
                allow_missing=True,
            )
            if seg_info is not None and not stat.S_ISDIR(seg_info.st_mode):
                raise ArtifactConfinementError("Artifact root path collides with non-directory")

        if create_root:
            try:
                base.mkdir(parents=True, exist_ok=True)
            except FileExistsError as exc:
                raise ArtifactConfinementError("Artifact root collides with non-directory") from exc
            except OSError as exc:
                raise ArtifactStorageIOError("Failed to prepare artifact root directory") from exc

            base_info = _require_not_link_or_junction(
                base,
                "Artifact root path must not contain symlinks or junctions",
                allow_missing=False,
                missing_error=ArtifactStorageIOError,
            )
            if not stat.S_ISDIR(base_info.st_mode):
                raise ArtifactConfinementError("Artifact root must be an ordinary directory")
            try:
                return base.resolve(strict=True)
            except OSError as exc:
                raise ArtifactStorageIOError("Failed to resolve artifact root directory") from exc

        base_info = _require_not_link_or_junction(
            base,
            "Artifact root path must not contain symlinks or junctions",
            allow_missing=False,
            missing_error=ArtifactNotFoundError,
        )
        if not stat.S_ISDIR(base_info.st_mode):
            raise ArtifactConfinementError("Artifact root must be an ordinary directory")
        try:
            return base.resolve(strict=True)
        except FileNotFoundError as exc:
            raise ArtifactNotFoundError("Artifact root directory does not exist") from exc
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to resolve artifact root directory") from exc

    def _resolve_confined_path(
        self,
        parts: tuple[str, ...],
        *,
        create_parents: bool = False,
        exclusive_parent: bool = False,
    ) -> Path:
        resolved_root = self._ensure_safe_root(create_root=create_parents)
        current = resolved_root
        parent_parts = parts[:-1]

        for index, segment in enumerate(parent_parts):
            current = current / segment
            seg_info = _require_not_link_or_junction(
                current,
                "Artifact directory path must not traverse symlinks or junctions",
                allow_missing=True,
            )

            is_last_parent = index == len(parent_parts) - 1
            if create_parents:
                if seg_info is not None and not stat.S_ISDIR(seg_info.st_mode):
                    raise ArtifactConfinementError(
                        "Artifact directory segment collides with non-directory"
                    )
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

                post_info = _require_not_link_or_junction(
                    current,
                    "Artifact directory path must not traverse symlinks or junctions",
                    allow_missing=False,
                    missing_error=ArtifactStorageIOError,
                )
                if not stat.S_ISDIR(post_info.st_mode):
                    raise ArtifactConfinementError(
                        "Artifact parent path must remain an ordinary directory"
                    )
            else:
                if seg_info is None:
                    raise ArtifactNotFoundError("Artifact does not exist")
                if not stat.S_ISDIR(seg_info.st_mode):
                    raise ArtifactConfinementError(
                        "Artifact parent path is not an ordinary directory"
                    )

        leaf = current / parts[-1]
        _require_not_link_or_junction(
            leaf,
            "Artifact file path must not be a symlink or junction",
            allow_missing=True,
        )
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

        _require_not_link_or_junction(
            final_path.parent,
            "Artifact destination cannot traverse links or junctions",
            allow_missing=True,
        )
        _require_not_link_or_junction(
            final_path,
            "Artifact destination cannot traverse links or junctions",
            allow_missing=True,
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

            _require_not_link_or_junction(
                final_path.parent,
                "Artifact destination cannot traverse links or junctions",
                allow_missing=True,
            )
            _require_not_link_or_junction(
                final_path,
                "Artifact destination cannot traverse links or junctions",
                allow_missing=True,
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
            seal_info = os.lstat(seal_path)
            if not _is_link_or_junction_stat(seal_info):
                seal_path.unlink()
        except OSError:
            pass

    @staticmethod
    def _verify_published_file(final_path: Path, expected_hash: str, expected_size: int) -> None:
        _require_not_link_or_junction(
            final_path,
            "Published artifact cannot be a symlink or junction",
            allow_missing=True,
        )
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
        _require_not_link_or_junction(
            source_path,
            "Source file must not be a symlink or junction",
            allow_missing=True,
        )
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
        info = _require_not_link_or_junction(
            path,
            "Artifact path cannot be a symlink or junction",
            allow_missing=False,
            missing_error=ArtifactNotFoundError,
        )
        if not stat.S_ISREG(info.st_mode):
            raise ArtifactIntegrityError("Artifact path is not a regular file")
        return path

    def exists(self, artifact_ref: str) -> bool:
        parts = _parse_local_uri(artifact_ref)
        try:
            path = self._resolve_confined_path(parts, create_parents=False)
        except ArtifactNotFoundError:
            return False
        info = _require_not_link_or_junction(
            path,
            "Artifact path cannot be a symlink or junction",
            allow_missing=True,
        )
        return info is not None and stat.S_ISREG(info.st_mode)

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

    def verify_root_accessible(self) -> Path:
        """Verify ARTIFACT_ROOT exists, is a confined ordinary directory, and is readable."""
        resolved_root = self._verify_existing_root()
        try:
            with os.scandir(resolved_root) as entries:
                next(entries, None)
        except OSError as exc:
            raise ArtifactStorageIOError("Artifact root directory is not readable") from exc
        if not _is_windows_platform() and not os.access(resolved_root, os.W_OK):
            raise ArtifactStorageIOError("Artifact root directory is not writable")
        return resolved_root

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

    def _verify_existing_root(self) -> Path:
        base = (
            self._configured_root
            if self._configured_root.is_absolute()
            else Path.cwd() / self._configured_root
        )
        if ".." in base.parts:
            raise ArtifactConfinementError("Artifact root must not traverse parent directories")

        current = Path(base.anchor) if base.anchor else Path("/")
        segments = base.parts[1:] if base.anchor else base.parts
        base_info: os.stat_result | None = None
        for segment in segments:
            current = current / segment
            base_info = _require_not_link_or_junction(
                current,
                "Artifact root path must not contain symlinks or junctions",
                allow_missing=False,
                missing_error=ArtifactNotFoundError,
            )
            if not stat.S_ISDIR(base_info.st_mode):
                raise ArtifactConfinementError("Artifact root path collides with non-directory")
        if base_info is None:
            base_info = _require_not_link_or_junction(
                base,
                "Artifact root path must not contain symlinks or junctions",
                allow_missing=False,
                missing_error=ArtifactNotFoundError,
            )
        if not stat.S_ISDIR(base_info.st_mode):
            raise ArtifactConfinementError("Artifact root must be an ordinary directory")
        try:
            return base.resolve(strict=True)
        except FileNotFoundError as exc:
            raise ArtifactNotFoundError("Artifact root directory does not exist") from exc
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to resolve artifact root directory") from exc

    def _resolve_existing_confined_path(self, parts: tuple[str, ...]) -> tuple[Path, Path]:
        resolved_root = self._verify_existing_root()
        current = resolved_root
        parent_parts = parts[:-1]

        for segment in parent_parts:
            _require_not_link_or_junction(
                current,
                "Artifact directory path must not traverse symlinks or junctions",
                allow_missing=False,
                missing_error=ArtifactNotFoundError,
            )
            current = current / segment
            seg_info = _require_not_link_or_junction(
                current,
                "Artifact directory path must not traverse symlinks or junctions",
                allow_missing=False,
                missing_error=ArtifactNotFoundError,
            )
            if not stat.S_ISDIR(seg_info.st_mode):
                raise ArtifactConfinementError("Artifact parent path is not an ordinary directory")
            try:
                resolved_seg = current.resolve(strict=True)
            except FileNotFoundError as exc:
                raise ArtifactNotFoundError("Artifact directory path does not exist") from exc
            except OSError as exc:
                raise ArtifactStorageIOError("Failed to resolve artifact directory path") from exc
            if not resolved_seg.is_relative_to(resolved_root):
                raise ArtifactConfinementError("Artifact directory path escapes configured root")

        leaf = current / parts[-1]
        _require_not_link_or_junction(
            leaf,
            "Artifact file path must not be a symlink or junction",
            allow_missing=False,
            missing_error=ArtifactNotFoundError,
        )
        try:
            resolved_leaf = leaf.resolve(strict=False)
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to resolve artifact leaf path") from exc
        if not resolved_leaf.is_relative_to(resolved_root):
            raise ArtifactConfinementError("Artifact path escapes configured root")
        return resolved_root, leaf

    def _prepare_evaluation_root(self) -> Path:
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
            seg_info = _require_not_link_or_junction(
                current,
                "Artifact root path must not contain symlinks or junctions",
                allow_missing=True,
            )
            if seg_info is not None and not stat.S_ISDIR(seg_info.st_mode):
                raise ArtifactConfinementError("Artifact root path collides with non-directory")

        try:
            base.mkdir(parents=True, exist_ok=True)
        except FileExistsError as exc:
            raise ArtifactConfinementError("Artifact root collides with non-directory") from exc
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to prepare artifact root directory") from exc

        base_info = _require_not_link_or_junction(
            base,
            "Artifact root path must not contain symlinks or junctions",
            allow_missing=False,
            missing_error=ArtifactStorageIOError,
        )
        if not stat.S_ISDIR(base_info.st_mode):
            raise ArtifactConfinementError("Artifact root must be an ordinary directory")
        try:
            return base.resolve(strict=True)
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to resolve artifact root directory") from exc

    def _prepare_evaluation_dir_chain(
        self,
        resolved_root: Path,
        segments: tuple[str, ...],
    ) -> Path:
        current = resolved_root
        for segment in segments:
            current_info = _require_not_link_or_junction(
                current,
                "Artifact directory path must not traverse symlinks or junctions",
                allow_missing=False,
                missing_error=ArtifactStorageIOError,
            )
            if not stat.S_ISDIR(current_info.st_mode):
                raise ArtifactConfinementError("Artifact parent path is not an ordinary directory")
            try:
                resolved_current = current.resolve(strict=True)
            except OSError as exc:
                raise ArtifactStorageIOError("Failed to resolve artifact parent directory") from exc
            if not resolved_current.is_relative_to(resolved_root):
                raise ArtifactConfinementError("Artifact parent directory escaped configured root")

            next_path = current / segment
            next_pre = _require_not_link_or_junction(
                next_path,
                "Artifact directory path must not traverse symlinks or junctions",
                allow_missing=True,
            )
            if next_pre is not None and not stat.S_ISDIR(next_pre.st_mode):
                raise ArtifactConfinementError(
                    "Artifact directory segment collides with non-directory"
                )
            try:
                resolved_next_pre = next_path.resolve(strict=False)
            except OSError as exc:
                raise ArtifactStorageIOError(
                    "Failed to resolve artifact directory segment"
                ) from exc
            if not resolved_next_pre.is_relative_to(resolved_root):
                raise ArtifactConfinementError("Artifact directory segment escapes configured root")

            try:
                next_path.mkdir(exist_ok=True)
            except FileExistsError as exc:
                raise ArtifactConfinementError(
                    "Artifact directory segment collides with non-directory"
                ) from exc
            except OSError as exc:
                raise ArtifactStorageIOError("Failed to create artifact directory segment") from exc

            next_info = _require_not_link_or_junction(
                next_path,
                "Artifact directory path must not traverse symlinks or junctions",
                allow_missing=False,
                missing_error=ArtifactStorageIOError,
            )
            if not stat.S_ISDIR(next_info.st_mode):
                raise ArtifactConfinementError(
                    "Artifact parent path must remain an ordinary directory"
                )
            try:
                resolved_next = next_path.resolve(strict=True)
            except OSError as exc:
                raise ArtifactStorageIOError(
                    "Failed to resolve artifact directory segment"
                ) from exc
            if not resolved_next.is_relative_to(resolved_root):
                raise ArtifactConfinementError("Artifact directory segment escaped configured root")
            current = next_path
        return current

    @staticmethod
    def _best_effort_unlink_owned_file(path: Path, resolved_root: Path) -> None:
        try:
            info = os.lstat(path)
            if _is_link_or_junction_stat(info) or not stat.S_ISREG(info.st_mode):
                return
            if not path.resolve(strict=True).is_relative_to(resolved_root):
                return
            os.unlink(path)
        except OSError:
            pass

    @staticmethod
    def _best_effort_rmdir_owned_dir(path: Path, resolved_root: Path) -> None:
        try:
            info = os.lstat(path)
            if _is_link_or_junction_stat(info) or not stat.S_ISDIR(info.st_mode):
                return
            if not path.resolve(strict=True).is_relative_to(resolved_root):
                return
            os.rmdir(path)
        except OSError:
            pass

    def _stream_evaluation_file(
        self,
        source_path: Path,
        write_chunk: Callable[[bytes], None],
    ) -> None:
        pre_lstat = _require_not_link_or_junction(
            source_path,
            "Source file must not be a symlink or junction",
            allow_missing=False,
            missing_error=ArtifactIntegrityError,
        )
        if not stat.S_ISREG(pre_lstat.st_mode):
            raise ArtifactIntegrityError("Source path is not an ordinary regular file")

        try:
            fd = os.open(source_path, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW)
        except FileNotFoundError as exc:
            raise ArtifactIntegrityError("Source file disappeared before open") from exc
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                raise ArtifactConfinementError(
                    "Source file must not be a symlink or junction"
                ) from exc
            raise ArtifactStorageIOError("Source file could not be opened safely") from exc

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
            post_lstat = _require_not_link_or_junction(
                source_path,
                "Source file must not be a symlink or junction",
                allow_missing=False,
                missing_error=ArtifactIntegrityError,
            )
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

    @staticmethod
    def _verify_published_evaluation_file(
        final_path: Path,
        expected_hash: str,
        expected_size: int,
    ) -> None:
        pre_info = _require_not_link_or_junction(
            final_path,
            "Published artifact cannot be a symlink or junction",
            allow_missing=False,
            missing_error=ArtifactIntegrityError,
        )
        if not stat.S_ISREG(pre_info.st_mode):
            raise ArtifactIntegrityError("Published artifact is not a regular file")
        try:
            fd = os.open(final_path, os.O_RDONLY | _O_BINARY | _O_NOFOLLOW)
        except FileNotFoundError as exc:
            raise ArtifactIntegrityError("Published artifact could not be reopened") from exc
        except OSError as exc:
            if exc.errno == errno.ELOOP:
                raise ArtifactConfinementError(
                    "Published artifact cannot be a symlink or junction"
                ) from exc
            raise ArtifactStorageIOError("Published artifact could not be reopened") from exc
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise ArtifactIntegrityError("Published artifact is not a regular file")
            actual_hash, actual_size = _read_and_hash_fd(fd)
        except ArtifactStoreError:
            raise
        except OSError as exc:
            raise ArtifactStorageIOError("Failed reading back published artifact") from exc
        finally:
            os.close(fd)

        if actual_size != expected_size or actual_hash != expected_hash:
            raise ArtifactIntegrityError("Published artifact readback verification failed")

    def _seal_source_to_fd(self, source_path: Path, seal_fd: int) -> tuple[str, int]:
        digest = hashlib.sha256()
        byte_count = 0

        def write_chunk(chunk: bytes) -> None:
            nonlocal byte_count
            if not chunk:
                return
            _write_all(seal_fd, chunk)
            digest.update(chunk)
            byte_count += len(chunk)

        self._stream_evaluation_file(source_path, write_chunk)
        return f"sha256:{digest.hexdigest()}", byte_count

    def allocate_evaluation_staging(
        self,
        workflow_id: UUID,
        evaluation_run_id: UUID,
        *,
        candidate_id: UUID | None = None,
    ) -> AssignedEvaluationStaging:
        if type(workflow_id) is not UUID or type(evaluation_run_id) is not UUID:
            raise ArtifactReferenceError("Workflow and evaluation run IDs must be UUID instances")
        cid = uuid4() if candidate_id is None else candidate_id
        if type(cid) is not UUID:
            raise ArtifactReferenceError("Candidate ID must be a UUID instance")

        resolved_root = self._prepare_evaluation_root()
        run_staging_dir = self._prepare_evaluation_dir_chain(
            resolved_root, ("staging", str(workflow_id), str(evaluation_run_id))
        )
        candidate_path = run_staging_dir / str(cid)

        run_dir_info = _require_not_link_or_junction(
            run_staging_dir,
            "Staging parent path must not be a symlink or junction",
            allow_missing=False,
            missing_error=ArtifactStorageIOError,
        )
        if not stat.S_ISDIR(run_dir_info.st_mode):
            raise ArtifactConfinementError("Staging parent path is not an ordinary directory")
        try:
            resolved_run_staging = run_staging_dir.resolve(strict=True)
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to resolve staging parent directory") from exc
        if not resolved_run_staging.is_relative_to(resolved_root):
            raise ArtifactConfinementError("Staging parent directory escaped configured root")

        existing = _require_not_link_or_junction(
            candidate_path,
            "Staging candidate path must not be a symlink or junction",
            allow_missing=True,
        )
        if existing is not None:
            raise ArtifactCollisionError("Staging candidate directory already exists")
        try:
            resolved_cand_pre = candidate_path.resolve(strict=False)
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to resolve staging candidate path") from exc
        if not resolved_cand_pre.is_relative_to(resolved_root):
            raise ArtifactConfinementError("Staging candidate path escapes configured root")

        created_candidate = False
        try:
            try:
                os.mkdir(candidate_path, 0o700)
            except FileExistsError as exc:
                raise ArtifactCollisionError("Staging candidate directory already exists") from exc
            except OSError as exc:
                raise ArtifactStorageIOError(
                    "Failed to create exclusive staging directory"
                ) from exc
            created_candidate = True
            _sync_directory_required(run_staging_dir)
            cand_info = _require_not_link_or_junction(
                candidate_path,
                "Staging candidate path must not be a symlink or junction",
                allow_missing=False,
                missing_error=ArtifactStorageIOError,
            )
            resolved_cand = candidate_path.resolve(strict=True)
            if not stat.S_ISDIR(cand_info.st_mode) or not resolved_cand.is_relative_to(
                resolved_root
            ):
                raise ArtifactConfinementError("Staging candidate directory escaped root")
        except ArtifactStoreError:
            if created_candidate:
                self._best_effort_rmdir_owned_dir(candidate_path, resolved_root)
            raise
        except OSError as exc:
            if created_candidate:
                self._best_effort_rmdir_owned_dir(candidate_path, resolved_root)
            raise ArtifactStorageIOError(
                "Filesystem error finalizing evaluation staging directory"
            ) from exc
        except BaseException:
            if created_candidate:
                self._best_effort_rmdir_owned_dir(candidate_path, resolved_root)
            raise

        return AssignedEvaluationStaging(
            workflow_id=workflow_id,
            evaluation_run_id=evaluation_run_id,
            candidate_id=cid,
            staging_prefix=f"local://staging/{workflow_id}/{evaluation_run_id}/{cid}",
            staging_dir=candidate_path,
        )

    def publish_evaluation_artifacts(
        self,
        staging: AssignedEvaluationStaging,
        descriptors: Sequence[ArtifactDescriptor],
    ) -> tuple[ArtifactDescriptor, ...]:
        if not isinstance(staging, AssignedEvaluationStaging):
            raise ArtifactReferenceError("Expected AssignedEvaluationStaging")
        if (
            type(staging.workflow_id) is not UUID
            or type(staging.evaluation_run_id) is not UUID
            or type(staging.candidate_id) is not UUID
        ):
            raise ArtifactReferenceError("Assigned evaluation staging contains non-UUID identities")
        expected_prefix = (
            f"local://staging/{staging.workflow_id}/"
            f"{staging.evaluation_run_id}/{staging.candidate_id}"
        )
        if staging.staging_prefix != expected_prefix:
            raise ArtifactReferenceError(
                "Assigned evaluation staging prefix does not match identities"
            )
        if not isinstance(staging.staging_dir, Path) or not str(staging.staging_dir).strip():
            raise ArtifactReferenceError(
                "Assigned evaluation staging directory must be a non-empty Path"
            )
        if ".." in staging.staging_dir.parts:
            raise ArtifactConfinementError(
                "Assigned evaluation staging directory must not contain '..' segments"
            )

        if isinstance(descriptors, (str, bytes, bytearray)) or not isinstance(
            descriptors, Sequence
        ):
            raise ArtifactReferenceError("Expected a sequence of ArtifactDescriptor instances")
        if not descriptors:
            return ()

        # Phase 0: Strictly read-only staging re-verification & full batch pre-validation.
        resolved_root, reverified_dir = self._resolve_existing_confined_path(
            (
                "staging",
                str(staging.workflow_id),
                str(staging.evaluation_run_id),
                str(staging.candidate_id),
            )
        )
        reverified_info = _require_not_link_or_junction(
            reverified_dir,
            "Evaluation staging path must not be a symlink or junction",
            allow_missing=False,
            missing_error=ArtifactNotFoundError,
        )
        if not stat.S_ISDIR(reverified_info.st_mode):
            raise ArtifactConfinementError("Evaluation staging path is not an ordinary directory")
        staging_dir_info = _require_not_link_or_junction(
            staging.staging_dir,
            "Evaluation staging path must not be a symlink or junction",
            allow_missing=False,
            missing_error=ArtifactNotFoundError,
        )
        if not stat.S_ISDIR(staging_dir_info.st_mode):
            raise ArtifactConfinementError("Evaluation staging path is not an ordinary directory")
        try:
            reverified_resolved = reverified_dir.resolve(strict=True)
            staging_resolved = staging.staging_dir.resolve(strict=True)
        except FileNotFoundError as exc:
            raise ArtifactNotFoundError("Evaluation staging directory does not exist") from exc
        except OSError as exc:
            raise ArtifactStorageIOError("Failed to resolve evaluation staging directory") from exc
        if reverified_resolved != staging_resolved or not reverified_resolved.is_relative_to(
            resolved_root
        ):
            raise ArtifactConfinementError(
                "Evaluation staging directory differs from confined root"
            )

        work_items: list[tuple[int, Path, str, str | None, dict[str, Any]]] = []
        prefix_with_slash = staging.staging_prefix + "/"
        for index, item in enumerate(descriptors):
            if not isinstance(item, ArtifactDescriptor):
                raise ArtifactReferenceError("Expected ArtifactDescriptor")
            detached_meta = _detach_strict_metadata(item.metadata, error_cls=ArtifactIntegrityError)
            ref = item.artifact_ref
            if not isinstance(ref, str) or not ref or ref.strip() != ref:
                raise ArtifactReferenceError(
                    "Expected non-empty canonical artifact reference without outer whitespace"
                )
            if item.artifact_hash is not None:
                _validate_sha256_spelling(item.artifact_hash, error_cls=ArtifactIntegrityError)
            if not ref.startswith(prefix_with_slash):
                raise ArtifactReferenceError(
                    "Evaluation artifacts must be staged inside the assigned staging directory"
                )
            leaf = _validate_evaluation_leaf(ref.removeprefix(prefix_with_slash))
            _, candidate_path = self._resolve_existing_confined_path(
                (
                    "staging",
                    str(staging.workflow_id),
                    str(staging.evaluation_run_id),
                    str(staging.candidate_id),
                    leaf,
                )
            )
            try:
                candidate_parent_resolved = candidate_path.parent.resolve(strict=True)
            except FileNotFoundError as exc:
                raise ArtifactNotFoundError("Evaluation staging directory does not exist") from exc
            except OSError as exc:
                raise ArtifactStorageIOError(
                    "Failed to resolve evaluation artifact parent directory"
                ) from exc
            if candidate_parent_resolved != reverified_resolved:
                raise ArtifactConfinementError(
                    "Evaluation artifact source parent differs from assigned staging directory"
                )
            pre_info = _require_not_link_or_junction(
                candidate_path,
                "Evaluation artifact source path must not be a symlink or junction",
                allow_missing=False,
                missing_error=ArtifactNotFoundError,
            )
            if not stat.S_ISREG(pre_info.st_mode):
                raise ArtifactIntegrityError(
                    "Evaluation artifact source is not an ordinary regular file"
                )
            work_items.append((index, candidate_path, leaf, item.artifact_hash, detached_meta))

        # Phase 1 + Phase 2: Pre-initialize all rollback-read state strictly BEFORE try.
        eval_root: Path = resolved_root
        seal_fd: int | None = None
        owned_pub_dirs: list[Path] = []
        owned_seal_files: list[Path] = []
        prepared_seals: list[_PreparedEvaluationSeal] = []
        published_entries: list[_PreparedEvaluationSeal] = []
        published_descriptors: list[ArtifactDescriptor] = []

        try:
            eval_root = self._prepare_evaluation_root()
            run_eval_dir = self._prepare_evaluation_dir_chain(
                eval_root,
                ("evaluations", str(staging.workflow_id), str(staging.evaluation_run_id)),
            )

            # Phase 1: Single-pass sealing & exact-bytes hash verification (zero final_path writes).
            for index, source_path, leaf, expected_hash, detached_meta in work_items:
                publication_id = uuid4()
                logical_key = (
                    f"evaluations/{staging.workflow_id}/"
                    f"{staging.evaluation_run_id}/{publication_id}/{leaf}"
                )
                parts = _validate_logical_key(logical_key)
                if parts[-1] != leaf:
                    raise ArtifactReferenceError("Validated evaluation logical key leaf mismatch")

                pub_dir = run_eval_dir / str(publication_id)
                final_path = pub_dir / leaf

                run_dir_info = _require_not_link_or_junction(
                    run_eval_dir,
                    "Evaluation parent path must not be a symlink or junction",
                    allow_missing=False,
                    missing_error=ArtifactStorageIOError,
                )
                if not stat.S_ISDIR(run_dir_info.st_mode) or not run_eval_dir.resolve(
                    strict=True
                ).is_relative_to(eval_root):
                    raise ArtifactConfinementError("Evaluation parent directory escaped root")

                if (
                    _require_not_link_or_junction(
                        pub_dir,
                        "Evaluation publication directory must not be a symlink or junction",
                        allow_missing=True,
                    )
                    is not None
                ):
                    raise ArtifactCollisionError("Evaluation publication directory already exists")
                if not pub_dir.resolve(strict=False).is_relative_to(eval_root):
                    raise ArtifactConfinementError("Evaluation publication directory escapes root")

                try:
                    os.mkdir(pub_dir, 0o700)
                except FileExistsError as exc:
                    raise ArtifactCollisionError(
                        "Evaluation publication directory already exists"
                    ) from exc
                except OSError as exc:
                    raise ArtifactStorageIOError(
                        "Failed to create exclusive evaluation publication directory"
                    ) from exc
                owned_pub_dirs.append(pub_dir)

                _sync_directory_required(run_eval_dir)
                pub_info = _require_not_link_or_junction(
                    pub_dir,
                    "Evaluation publication directory must remain an ordinary directory",
                    allow_missing=False,
                    missing_error=ArtifactStorageIOError,
                )
                if not stat.S_ISDIR(pub_info.st_mode) or not pub_dir.resolve(
                    strict=True
                ).is_relative_to(eval_root):
                    raise ArtifactConfinementError("Evaluation publication directory escaped root")
                if (
                    _require_not_link_or_junction(
                        final_path,
                        "Artifact file path must not be a symlink or junction",
                        allow_missing=True,
                    )
                    is not None
                ):
                    raise ArtifactCollisionError("Target evaluation artifact already exists")
                if not final_path.resolve(strict=False).is_relative_to(eval_root):
                    raise ArtifactConfinementError("Evaluation artifact destination escaped root")

                seal_path = pub_dir / f".seal.{uuid4().hex}.bin"
                try:
                    seal_fd = os.open(
                        seal_path,
                        os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_BINARY,
                        0o600,
                    )
                except FileExistsError as exc:
                    raise ArtifactCollisionError(
                        "Seal file already exists at collision target"
                    ) from exc
                except OSError as exc:
                    raise ArtifactStorageIOError("Failed to create exclusive seal file") from exc
                owned_seal_files.append(seal_path)

                computed_hash, byte_count = self._seal_source_to_fd(source_path, seal_fd)
                os.fsync(seal_fd)
                fd_to_close = seal_fd
                seal_fd = None
                os.close(fd_to_close)

                if expected_hash is not None and computed_hash != expected_hash:
                    raise ArtifactIntegrityError(
                        "Claimed SHA-256 digest does not match actual artifact bytes"
                    )
                prepared_seals.append(
                    _PreparedEvaluationSeal(
                        index=index,
                        logical_key=logical_key,
                        seal_path=seal_path,
                        final_path=final_path,
                        computed_hash=computed_hash,
                        byte_count=byte_count,
                        detached_meta=detached_meta,
                    )
                )

            # Phase 2: Publish ALL verified seals with immediate destination ownership tracking.
            for entry in prepared_seals:
                parent_info = _require_not_link_or_junction(
                    entry.final_path.parent,
                    "Artifact parent must remain an ordinary directory",
                    allow_missing=False,
                    missing_error=ArtifactStorageIOError,
                )
                if not stat.S_ISDIR(parent_info.st_mode) or not entry.final_path.parent.resolve(
                    strict=True
                ).is_relative_to(eval_root):
                    raise ArtifactConfinementError("Evaluation publication directory escaped root")
                existing_final = _require_not_link_or_junction(
                    entry.final_path,
                    "Published path must not be a symlink or junction",
                    allow_missing=True,
                )
                if existing_final is not None:
                    raise ArtifactCollisionError("Destination artifact already exists")

                if _is_windows_platform():
                    os.rename(entry.seal_path, entry.final_path)
                    published_entries.append(entry)
                else:
                    os.link(entry.seal_path, entry.final_path)
                    published_entries.append(entry)
                    os.unlink(entry.seal_path)
                    _sync_directory_required(entry.final_path.parent)

                self._verify_published_evaluation_file(
                    entry.final_path, entry.computed_hash, entry.byte_count
                )
                published_descriptors.append(
                    ArtifactDescriptor(
                        artifact_ref=f"local://{entry.logical_key}",
                        artifact_hash=entry.computed_hash,
                        metadata=entry.detached_meta,
                    )
                )
        except BaseException as exc:
            if seal_fd is not None:
                try:
                    os.close(seal_fd)
                except OSError:
                    pass
                seal_fd = None
            for seal in reversed(owned_seal_files):
                self._best_effort_unlink_owned_file(seal, eval_root)
            for entry in reversed(published_entries):
                self._best_effort_unlink_owned_file(entry.final_path, eval_root)
            for pub_dir in reversed(owned_pub_dirs):
                self._best_effort_rmdir_owned_dir(pub_dir, eval_root)
            if isinstance(exc, ArtifactStoreError):
                raise
            if isinstance(exc, FileExistsError):
                raise ArtifactCollisionError("Destination artifact already exists") from exc
            if isinstance(exc, OSError):
                raise ArtifactStorageIOError(
                    "Filesystem error while sealing or publishing evaluation artifacts"
                ) from exc
            raise

        return tuple(published_descriptors)
