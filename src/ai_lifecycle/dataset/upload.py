"""Confined dataset ZIP extraction and SHA-256 sealing for HTTP uploads."""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import stat
import uuid
import zipfile
from pathlib import Path
from typing import Any

from ai_lifecycle.dataset.errors import DatasetUploadError, DatasetUploadTooLargeError

DEFAULT_MAX_ZIP_UPLOAD_BYTES = 50 * 1024 * 1024  # 50 MiB compressed
DEFAULT_MAX_ZIP_UNCOMPRESSED_BYTES = 150 * 1024 * 1024  # 150 MiB uncompressed
DEFAULT_MAX_ZIP_FILES = 2000
_CHUNK_SIZE = 64 * 1024
_O_BINARY = getattr(os, "O_BINARY", 0)
_O_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_S_IFMT = 0o170000
_S_IFLNK = 0o120000


def _reject_non_finite_json(token: str) -> Any:
    raise ValueError(f"Non-finite JSON constant not allowed: {token!r}")


def _validate_member_parts(raw_name: str) -> tuple[str, ...]:
    if (
        not raw_name
        or "\x00" in raw_name
        or any(ord(ch) < 32 or ord(ch) == 0x7F for ch in raw_name)
    ):
        raise DatasetUploadError("Archive member path contains forbidden control characters")
    if "\\" in raw_name or ":" in raw_name or raw_name.startswith("/"):
        raise DatasetUploadError(f"Archive member path must be relative POSIX: {raw_name!r}")
    trimmed = raw_name.rstrip("/")
    if not trimmed:
        return ()
    parts = tuple(trimmed.split("/"))
    for part in parts:
        if part in {"", ".", ".."}:
            raise DatasetUploadError(f"Archive member path contains unsafe segment: {raw_name!r}")
    return parts


def _is_zip_symlink(info: zipfile.ZipInfo) -> bool:
    unix_mode = (info.external_attr >> 16) & _S_IFMT
    return unix_mode == _S_IFLNK


def _ensure_confined_dir(path: Path, root: Path) -> None:
    resolved_root = root.resolve()
    rel = path.relative_to(resolved_root)
    current = resolved_root
    for segment in rel.parts:
        current = current / segment
        try:
            st = os.lstat(current)
        except FileNotFoundError:
            current.mkdir(exist_ok=True)
            st = os.lstat(current)
        if stat.S_ISLNK(st.st_mode) or not stat.S_ISDIR(st.st_mode):
            raise DatasetUploadError("Dataset upload target path must be an ordinary directory")


def _write_confined_file(target_path: Path, data: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | _O_BINARY | _O_NOFOLLOW
    fd = os.open(target_path, flags, 0o600)
    try:
        view = memoryview(data)
        written = 0
        while written < len(data):
            n = os.write(fd, view[written:])
            if n <= 0:
                raise OSError("Short write extracting uploaded dataset file")
            written += n
        os.fsync(fd)
    finally:
        os.close(fd)


def extract_and_seal_dataset_zip(
    zip_bytes: bytes,
    *,
    artifact_root: Path,
    dataset_id: uuid.UUID,
    max_compressed_bytes: int = DEFAULT_MAX_ZIP_UPLOAD_BYTES,
    max_uncompressed_bytes: int = DEFAULT_MAX_ZIP_UNCOMPRESSED_BYTES,
    max_files: int = DEFAULT_MAX_ZIP_FILES,
) -> tuple[str, str, dict[str, Any]]:
    """Safely extract an uploaded dataset ZIP under ARTIFACT_ROOT and seal manifest.json.

    Returns ``(manifest_ref, content_identity_sha256, upload_metadata)``.
    """
    if not zip_bytes:
        raise DatasetUploadError("Uploaded dataset archive is empty")
    if len(zip_bytes) > max_compressed_bytes:
        raise DatasetUploadTooLargeError(
            f"Uploaded archive ({len(zip_bytes)} bytes) exceeds "
            f"limit ({max_compressed_bytes} bytes)"
        )

    try:
        zf_ctx = zipfile.ZipFile(io.BytesIO(zip_bytes), mode="r")
    except zipfile.BadZipFile as exc:
        raise DatasetUploadError(f"Uploaded file is not a valid ZIP archive: {exc}") from exc

    parsed_entries: list[tuple[zipfile.ZipInfo, tuple[str, ...]]] = []
    with zf_ctx as zf:
        infos = zf.infolist()
        if not infos:
            raise DatasetUploadError("Uploaded ZIP archive contains no entries")

        file_count = 0
        declared_total = 0
        for info in infos:
            if _is_zip_symlink(info):
                raise DatasetUploadError(
                    f"Symlinks are forbidden in dataset archives: {info.filename!r}"
                )
            parts = _validate_member_parts(info.filename)
            if not parts or info.is_dir():
                continue
            file_count += 1
            if file_count > max_files:
                raise DatasetUploadError(
                    f"Archive exceeds maximum allowed file count ({max_files})"
                )
            declared_total += max(0, info.file_size)
            if declared_total > max_uncompressed_bytes:
                raise DatasetUploadTooLargeError(
                    f"Archive uncompressed size exceeds limit ({max_uncompressed_bytes} bytes)"
                )
            parsed_entries.append((info, parts))

        if not parsed_entries:
            raise DatasetUploadError("Uploaded ZIP archive contains no files")

        # Strip single top-level wrapper folder when manifest.json is not already at root
        top_levels = {parts[0] for _, parts in parsed_entries}
        has_root_manifest = any(parts == ("manifest.json",) for _, parts in parsed_entries)
        strip_prefix = (
            len(top_levels) == 1
            and not has_root_manifest
            and all(len(parts) >= 2 for _, parts in parsed_entries)
        )
        normalized_entries: list[tuple[zipfile.ZipInfo, tuple[str, ...]]] = [
            (info, parts[1:] if strip_prefix else parts) for info, parts in parsed_entries
        ]

        if not any(parts == ("manifest.json",) for _, parts in normalized_entries):
            raise DatasetUploadError(
                "Dataset ZIP archive must contain 'manifest.json' at the archive root"
            )

        resolved_root = artifact_root.resolve()
        upload_base = resolved_root / "datasets" / "uploads" / str(dataset_id)
        target_dir = upload_base / uuid.uuid4().hex
        _ensure_confined_dir(target_dir, resolved_root)

        total_extracted = 0
        manifest_bytes: bytes | None = None
        try:
            for info, rel_parts in normalized_entries:
                dest_path = target_dir.joinpath(*rel_parts)
                _ensure_confined_dir(dest_path.parent, resolved_root)

                chunks: list[bytes] = []
                with zf.open(info, mode="r") as member_stream:
                    while True:
                        chunk = member_stream.read(_CHUNK_SIZE)
                        if not chunk:
                            break
                        total_extracted += len(chunk)
                        if total_extracted > max_uncompressed_bytes:
                            raise DatasetUploadTooLargeError(
                                "Archive decompressed content exceeds "
                                f"limit ({max_uncompressed_bytes} bytes)"
                            )
                        chunks.append(chunk)
                content = b"".join(chunks)
                _write_confined_file(dest_path, content)
                if rel_parts == ("manifest.json",):
                    manifest_bytes = content

            if manifest_bytes is None:
                raise DatasetUploadError("Dataset manifest.json missing after extraction")

            try:
                manifest_obj = json.loads(
                    manifest_bytes.decode("utf-8"), parse_constant=_reject_non_finite_json
                )
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                raise DatasetUploadError(
                    f"Invalid manifest.json in uploaded archive: {exc}"
                ) from exc

            if not isinstance(manifest_obj, dict):
                raise DatasetUploadError("manifest.json must be a JSON object")

            manifest_path = (target_dir / "manifest.json").resolve(strict=True)
            content_identity = hashlib.sha256(manifest_bytes).hexdigest()
            sample_count = (
                len(manifest_obj["samples"])
                if isinstance(manifest_obj.get("samples"), list)
                else None
            )
            upload_metadata: dict[str, Any] = {
                "uploaded_via": "zip",
                "uploaded_zip_bytes": len(zip_bytes),
                "extracted_bytes": total_extracted,
                "file_count": len(normalized_entries),
            }
            if sample_count is not None:
                upload_metadata["samples_count"] = sample_count
            return str(manifest_path), content_identity, upload_metadata
        except BaseException:
            shutil.rmtree(target_dir, ignore_errors=True)
            raise
