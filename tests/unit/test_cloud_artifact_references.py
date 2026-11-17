"""Offline lexical and trust-boundary tests for cloud artifact references."""

import os
import runpy
import socket
from pathlib import Path
from uuid import UUID

import pytest

from ai_lifecycle.common import artifact_reference
from ai_lifecycle.common.artifact_reference import (
    InvalidCloudArtifactReference,
    QualifiedCloudArtifactTarget,
    parse_cloud_artifact_reference,
    require_cloud_artifact_reference,
)
from ai_lifecycle.dataset.preprocessing_contracts import PublishedPreparedDataDescriptor

WORKFLOW = UUID("f12a18f9-e74b-4d05-906a-bd1de5ea2af1")
OPERATION = UUID("f9bf3b39-17f4-465f-8a85-f0f556787a2d")
PUBLICATION = UUID("5b122eaf-f17d-492e-a649-26f06c011f4d")
OTHER = UUID("92ec6ac7-0537-4636-a457-344dcf4b4bc1")
KEY = f"prepared/{WORKFLOW}/{OPERATION}/{PUBLICATION}/artifact.bin"
GCS = f"gs://gcs-bucket/{KEY}"
S3 = f"s3://s3-bucket/{KEY}"
GENERATION = "18446744073709551615"
GCS_PINNED = f"{GCS}?generation={GENERATION}"
S3_PINNED = f"{S3}?versionId=v%2F%2B%25%3F%26%3D%C3%A9%252F"
DIGEST = "sha256:" + "a" * 64


@pytest.mark.parametrize(
    ("uri", "target", "version"),
    [
        (GCS_PINNED, QualifiedCloudArtifactTarget("gs", "gcs-bucket"), GENERATION),
        (S3_PINNED, QualifiedCloudArtifactTarget("s3", "s3-bucket"), "v/+%?&=é%2F"),
    ],
)
def test_pinned_reference_round_trip(
    uri: str, target: QualifiedCloudArtifactTarget, version: str
) -> None:
    parsed = require_cloud_artifact_reference(
        uri, target=target, workflow_id=WORKFLOW, operation_id=OPERATION, publication_id=PUBLICATION
    )
    assert (parsed.workflow_id, parsed.operation_id, parsed.publication_id) == (
        WORKFLOW,
        OPERATION,
        PUBLICATION,
    )
    assert parsed.version == version
    assert parsed.to_uri() == uri


@pytest.mark.parametrize(
    "uri",
    [
        None,
        GCS,
        S3,
        f"{GCS}?generation=0",
        f"{GCS}?generation=01",
        f"{GCS}?generation=+1",
        f"{GCS}?generation=%31",
        f"{GCS}?generation=1&generation=2",
        f"{GCS}?Generation=1",
        f"{GCS}?generation=1#latest",
        f"{GCS}?generation=1\n",
        f"{GCS}?versionId=1",
        f"{S3}?versionId=",
        f"{S3}?versionId=null",
        f"{S3}?versionId=%6Eull",
        f"{S3}?versionId=a&versionId=b",
        f"{S3}?versionId=a#fragment",
        f"{S3}?versionId=a/b",
        f"{S3}?versionId=a+b",
        f"{S3}?versionId=%2f",
        f"{S3}?versionId=%",
        f"{S3}?versionId=%FF",
        f"{S3}?versionId=%C3",
        f"{S3}?versionId=é",
        GCS_PINNED.replace("gs://", "GS://"),
        GCS_PINNED.replace("gs://", "https://"),
        GCS_PINNED.replace("gcs-bucket", "other@gcs-bucket"),
        GCS_PINNED.replace("gcs-bucket", "gcs-bucket:443"),
        GCS_PINNED.replace("gcs-bucket", "%67cs-bucket"),
        GCS_PINNED.replace("prepared/", "staging/"),
        GCS_PINNED.replace("artifact.bin", "%61rtifact.bin"),
        GCS_PINNED.replace("artifact.bin", "../artifact.bin"),
        GCS_PINNED.replace("artifact.bin", "artifact.bin/"),
        GCS_PINNED.replace(str(WORKFLOW), str(WORKFLOW).upper()),
    ],
)
def test_rejects_noncanonical_reference(uri: object) -> None:
    with pytest.raises(InvalidCloudArtifactReference):
        parse_cloud_artifact_reference(uri)


@pytest.mark.parametrize(
    ("target", "workflow", "operation", "publication"),
    [
        (None, WORKFLOW, OPERATION, PUBLICATION),
        (QualifiedCloudArtifactTarget("gs", "other-bucket"), WORKFLOW, OPERATION, PUBLICATION),
        (QualifiedCloudArtifactTarget("s3", "gcs-bucket"), WORKFLOW, OPERATION, PUBLICATION),
        (QualifiedCloudArtifactTarget("gs", "gcs-bucket"), OTHER, OPERATION, PUBLICATION),
        (QualifiedCloudArtifactTarget("gs", "gcs-bucket"), WORKFLOW, OTHER, PUBLICATION),
        (QualifiedCloudArtifactTarget("gs", "gcs-bucket"), WORKFLOW, OPERATION, OTHER),
    ],
)
def test_trusted_identity_is_required(
    target: QualifiedCloudArtifactTarget | None, workflow: UUID, operation: UUID, publication: UUID
) -> None:
    with pytest.raises(InvalidCloudArtifactReference):
        require_cloud_artifact_reference(
            GCS_PINNED,
            target=target,
            workflow_id=workflow,
            operation_id=operation,
            publication_id=publication,
        )


def test_dataset_entry_point_remains_local_only() -> None:
    local = f"local://{KEY}"
    descriptor = PublishedPreparedDataDescriptor(artifact_ref=local, artifact_hash=DIGEST)
    assert descriptor.artifact_ref == local
    for cloud in (GCS_PINNED, S3_PINNED):
        with pytest.raises(ValueError, match="Expected canonical local://prepared reference"):
            PublishedPreparedDataDescriptor(artifact_ref=cloud, artifact_hash=DIGEST)


def test_parser_import_and_call_are_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("Parser attempted network access or credential discovery")

    source = artifact_reference.__file__
    assert source is not None
    with monkeypatch.context() as guard:
        guard.setattr(socket, "socket", forbidden)
        guard.setattr(socket, "create_connection", forbidden)
        guard.setattr(socket, "getaddrinfo", forbidden)
        guard.setattr(os, "getenv", forbidden)
        guard.setattr(Path, "home", forbidden)
        namespace = runpy.run_path(source)
        assert namespace["parse_cloud_artifact_reference"](GCS_PINNED).to_uri() == GCS_PINNED
