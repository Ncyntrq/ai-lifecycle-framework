"""Pure parsing and identity checks for version-pinned cloud artifact references."""

from dataclasses import dataclass
from re import fullmatch
from typing import Literal
from urllib.parse import quote, unquote
from uuid import UUID

CloudScheme = Literal["gs", "s3"]


class InvalidCloudArtifactReference(ValueError):
    """The reference is malformed or does not match the assigned identity."""


@dataclass(frozen=True, slots=True)
class CloudArtifactReference:
    """Lexical identity only, with no storage or qualification evidence."""

    scheme: CloudScheme
    bucket: str
    workflow_id: UUID
    operation_id: UUID
    publication_id: UUID
    version: str

    def to_uri(self) -> str:
        qualifier = (
            f"generation={self.version}"
            if self.scheme == "gs"
            else f"versionId={quote(self.version, safe='')}"
        )
        return (
            f"{self.scheme}://{self.bucket}/prepared/{self.workflow_id}/"
            f"{self.operation_id}/{self.publication_id}/artifact.bin?{qualifier}"
        )


@dataclass(frozen=True, slots=True)
class QualifiedCloudArtifactTarget:
    """Trusted target identity supplied by the caller, never inferred from a URI."""

    scheme: CloudScheme
    bucket: str


def _canonical_uuid(segment: str) -> UUID:
    try:
        value = UUID(segment)
    except ValueError:
        raise InvalidCloudArtifactReference("Expected canonical artifact UUIDs") from None
    if str(value) != segment:
        raise InvalidCloudArtifactReference("Expected canonical artifact UUIDs")
    return value


def _s3_version(encoded: str) -> str:
    try:
        version = unquote(encoded, errors="strict")
    except UnicodeDecodeError:
        raise InvalidCloudArtifactReference("Expected a canonical S3 version pin") from None
    if not version or version == "null" or quote(version, safe="") != encoded:
        raise InvalidCloudArtifactReference("Expected a canonical S3 version pin")
    return version


def parse_cloud_artifact_reference(reference: object) -> CloudArtifactReference:
    """Parse a canonical prepared URI without resolving or authorizing its target."""
    if not isinstance(reference, str) or not reference.isascii():
        raise InvalidCloudArtifactReference("Expected a canonical cloud artifact reference")

    location, separator, query = reference.partition("?")
    parts = location.split("/")
    if len(parts) != 8 or parts[1] != "" or parts[3] != "prepared" or parts[7] != "artifact.bin":
        raise InvalidCloudArtifactReference("Expected a canonical prepared artifact path")

    bucket = parts[2]
    label_pattern = r"[a-z0-9](?:[a-z0-9_-]*[a-z0-9])?"
    if len(bucket) < 3 or not all(fullmatch(label_pattern, label) for label in bucket.split(".")):
        raise InvalidCloudArtifactReference("Expected a canonical bucket name")

    scheme: CloudScheme
    if parts[0] == "gs:" and separator and query.startswith("generation="):
        scheme = "gs"
        version = query.removeprefix("generation=")
        if not fullmatch(r"[1-9][0-9]*", version):
            raise InvalidCloudArtifactReference("Expected a canonical GCS generation pin")
    elif parts[0] == "s3:" and separator and query.startswith("versionId=") and "_" not in bucket:
        scheme = "s3"
        version = _s3_version(query.removeprefix("versionId="))
    else:
        raise InvalidCloudArtifactReference("Expected a supported cloud scheme and version pin")

    return CloudArtifactReference(
        scheme=scheme,
        bucket=bucket,
        workflow_id=_canonical_uuid(parts[4]),
        operation_id=_canonical_uuid(parts[5]),
        publication_id=_canonical_uuid(parts[6]),
        version=version,
    )


def require_cloud_artifact_reference(
    reference: object,
    *,
    target: QualifiedCloudArtifactTarget | None,
    workflow_id: UUID,
    operation_id: UUID,
    publication_id: UUID,
) -> CloudArtifactReference:
    """Match an assigned reference to the caller's trusted target and producer identity."""
    if target is None:
        raise InvalidCloudArtifactReference("A qualified cloud artifact target is required")
    parsed = parse_cloud_artifact_reference(reference)
    if (parsed.scheme, parsed.bucket) != (target.scheme, target.bucket) or (
        parsed.workflow_id,
        parsed.operation_id,
        parsed.publication_id,
    ) != (workflow_id, operation_id, publication_id):
        raise InvalidCloudArtifactReference("Cloud reference does not match its assigned identity")
    return parsed
