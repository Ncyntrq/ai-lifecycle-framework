"""Unit and API tests for confined dataset ZIP upload and SHA-256 sealing."""

from __future__ import annotations

import asyncio
import hashlib
import io
import json
import urllib.parse
import uuid
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest

from ai_lifecycle.api.dependencies import get_dataset_command_service, get_dataset_query_service
from ai_lifecycle.api.main import create_app
from ai_lifecycle.common.authorization import Role
from ai_lifecycle.dataset.errors import DatasetUploadError, DatasetUploadTooLargeError
from ai_lifecycle.dataset.schemas import (
    CreateDatasetVersionCommand,
    DatasetSnapshot,
    DatasetVersionSnapshot,
)
from ai_lifecycle.dataset.upload import extract_and_seal_dataset_zip
from ai_lifecycle.infrastructure.config import get_settings


def _post_raw_zip(app: Any, url: str, raw_bytes: bytes, headers: dict[str, str]) -> tuple[int, Any]:
    parsed = urllib.parse.urlparse(url)
    req_headers = [(k.lower().encode("latin1"), v.encode("latin1")) for k, v in headers.items()]
    req_headers.append((b"content-type", b"application/zip"))
    req_headers.append((b"content-length", str(len(raw_bytes)).encode("latin1")))
    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": parsed.path,
        "raw_path": parsed.path.encode("ascii"),
        "query_string": parsed.query.encode("ascii"),
        "headers": req_headers,
        "server": ("testserver", 80),
        "client": ("127.0.0.1", 12345),
    }
    sent = False
    status_code = 500
    body = bytearray()

    async def receive() -> dict[str, Any]:
        nonlocal sent
        if not sent:
            sent = True
            return {"type": "http.request", "body": raw_bytes, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(msg: dict[str, Any]) -> None:
        nonlocal status_code
        if msg["type"] == "http.response.start":
            status_code = int(msg["status"])
        elif msg["type"] == "http.response.body":
            body.extend(msg.get("body", b""))

    asyncio.run(app(scope, receive, send))
    return status_code, json.loads(body.decode("utf-8"))


def _build_zip(entries: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, data in entries.items():
            zf.writestr(name, data)
    return buf.getvalue()


def test_extract_and_seal_valid_zip_strips_wrapper_dir(tmp_path: Path) -> None:
    dataset_id = uuid.uuid4()
    manifest_bytes = json.dumps({"samples": [{"id": "img1"}]}).encode("utf-8")
    raw_zip = _build_zip(
        {
            "bundle/manifest.json": manifest_bytes,
            "bundle/images/a.png": b"png-bytes-a",
            "bundle/images/b.png": b"png-bytes-b",
        }
    )

    manifest_ref, digest, meta = extract_and_seal_dataset_zip(
        raw_zip,
        artifact_root=tmp_path,
        dataset_id=dataset_id,
    )

    assert Path(manifest_ref).name == "manifest.json"
    assert Path(manifest_ref).is_file()
    assert meta["file_count"] == 3
    sealed_manifest = json.loads(Path(manifest_ref).read_text(encoding="utf-8"))
    assert sealed_manifest == {"samples": [{"id": "img1"}]}
    assert digest == hashlib.sha256(Path(manifest_ref).read_bytes()).hexdigest()
    assert (Path(manifest_ref).parent / "images" / "a.png").read_bytes() == b"png-bytes-a"


def test_extract_and_seal_rejects_zip_slip_and_symlink(tmp_path: Path) -> None:
    dataset_id = uuid.uuid4()
    slip_zip = _build_zip(
        {
            "manifest.json": b"{}",
            "../escape.txt": b"boom",
        }
    )
    with pytest.raises(DatasetUploadError, match="unsafe segment"):
        extract_and_seal_dataset_zip(slip_zip, artifact_root=tmp_path, dataset_id=dataset_id)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w") as zf:
        zf.writestr("manifest.json", b"{}")
        info = zipfile.ZipInfo("link.png")
        info.external_attr = 0o120777 << 16
        zf.writestr(info, b"/etc/passwd")
    with pytest.raises(DatasetUploadError, match="(?i)symlink"):
        extract_and_seal_dataset_zip(buf.getvalue(), artifact_root=tmp_path, dataset_id=dataset_id)


def test_extract_and_seal_rejects_zip_bomb_and_missing_manifest(tmp_path: Path) -> None:
    dataset_id = uuid.uuid4()
    bomb_zip = _build_zip({"manifest.json": b"x" * 2048})
    with pytest.raises(DatasetUploadTooLargeError):
        extract_and_seal_dataset_zip(
            bomb_zip,
            artifact_root=tmp_path,
            dataset_id=dataset_id,
            max_uncompressed_bytes=512,
        )

    no_manifest = _build_zip({"images/only.png": b"data"})
    with pytest.raises(DatasetUploadError, match="manifest.json"):
        extract_and_seal_dataset_zip(no_manifest, artifact_root=tmp_path, dataset_id=dataset_id)

    invalid_json = _build_zip({"manifest.json": b'{"nan": NaN}'})
    with pytest.raises(DatasetUploadError, match="Invalid manifest.json"):
        extract_and_seal_dataset_zip(invalid_json, artifact_root=tmp_path, dataset_id=dataset_id)


def test_upload_dataset_version_zip_route(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    dataset_id = uuid.uuid4()
    actor_id = uuid.uuid4()
    monkeypatch.setenv("ARTIFACT_ROOT", str(tmp_path))
    monkeypatch.setenv("MAX_DATASET_UPLOAD_BYTES", "5000")
    get_settings.cache_clear()
    try:
        app = create_app()
        query_service = MagicMock()
        query_service.get_dataset.return_value = DatasetSnapshot(
            id=dataset_id,
            name="solar",
            description="",
            created_at=datetime.now(UTC),
            created_by=actor_id,
            metadata={},
        )

        captured_commands: list[CreateDatasetVersionCommand] = []

        def _register_version(
            command: CreateDatasetVersionCommand, actor: object
        ) -> DatasetVersionSnapshot:
            captured_commands.append(command)
            return DatasetVersionSnapshot(
                id=uuid.uuid4(),
                dataset_id=dataset_id,
                version=1,
                manifest_ref=command.manifest_ref,
                content_identity=command.content_identity,
                created_at=datetime.now(UTC),
                created_by=actor_id,
                metadata=command.metadata,
            )

        command_service = MagicMock()
        command_service.create_dataset_version.side_effect = _register_version

        app.dependency_overrides[get_dataset_query_service] = lambda: query_service
        app.dependency_overrides[get_dataset_command_service] = lambda: command_service

        ml_headers = {"X-Actor-Id": str(actor_id), "X-Actor-Roles": Role.ML_ENGINEER.value}
        reviewer_headers = {"X-Actor-Id": str(actor_id), "X-Actor-Roles": Role.REVIEWER.value}

        valid_zip = _build_zip({"manifest.json": b'{"items": []}', "a.png": b"img"})
        status_forbidden, _ = _post_raw_zip(
            app,
            f"/datasets/{dataset_id}/versions/upload",
            valid_zip,
            reviewer_headers,
        )
        assert status_forbidden == 403

        status_ok, body_ok = _post_raw_zip(
            app,
            f"/datasets/{dataset_id}/versions/upload?split=train&note=clean",
            valid_zip,
            ml_headers,
        )
        assert status_ok == 201
        assert body_ok["version"] == 1
        assert len(captured_commands) == 1
        assert dict(captured_commands[0].metadata)["split"] == "train"
        assert dict(captured_commands[0].metadata)["note"] == "clean"

        status_large, _ = _post_raw_zip(
            app,
            f"/datasets/{dataset_id}/versions/upload",
            b"0" * 5001,
            ml_headers,
        )
        assert status_large == 413

        status_bad, _ = _post_raw_zip(
            app,
            f"/datasets/{dataset_id}/versions/upload",
            b"not-a-zip",
            ml_headers,
        )
        assert status_bad == 422
    finally:
        get_settings.cache_clear()
