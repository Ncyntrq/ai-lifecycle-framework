"""Private Q1 lexical checks only; no storage or publication evidence."""

from uuid import UUID as _UUID


class _ArtifactReferenceInvalid(ValueError):
    """A malformed or foreign reference cannot identify the assigned artifact."""


def _parse_artifact_reference(reference: object) -> tuple[_UUID, _UUID, _UUID]:
    """Return workflow, operation and candidate/publication IDs without normalization."""
    if not isinstance(reference, str) or not reference.isascii():
        raise _ArtifactReferenceInvalid("Expected a canonical local artifact reference")

    parts = reference.split("/")
    if len(parts) != 7 or parts[:2] != ["local:", ""]:
        raise _ArtifactReferenceInvalid("Expected a canonical local artifact reference")
    if (parts[2], parts[6]) not in {
        ("staging", "output.bin"),
        ("prepared", "artifact.bin"),
    }:
        raise _ArtifactReferenceInvalid("Expected a canonical local artifact reference")

    try:
        workflow_id, operation_id, artifact_id = (_UUID(part) for part in parts[3:6])
    except ValueError:
        raise _ArtifactReferenceInvalid("Expected canonical artifact UUIDs") from None
    identities = (workflow_id, operation_id, artifact_id)
    if any(str(identity) != part for identity, part in zip(identities, parts[3:6], strict=True)):
        raise _ArtifactReferenceInvalid("Expected canonical artifact UUIDs")
    return identities


def _require_artifact_reference(
    reference: object,
    *,
    expected_reference: object,
    workflow_id: _UUID,
    operation_id: _UUID,
    artifact_id: _UUID,
) -> None:
    """Require the entire assigned URI and all three trusted Core identities.

    artifact_id is the candidate UUID for staging or publication UUID for prepared.
    Successful lexical validation supplies no publication or durability evidence.
    """
    identities = _parse_artifact_reference(reference)
    _parse_artifact_reference(expected_reference)
    expected_identities = (workflow_id, operation_id, artifact_id)
    if (
        not all(isinstance(identity, _UUID) for identity in expected_identities)
        or identities != expected_identities
        or reference != expected_reference
    ):
        raise _ArtifactReferenceInvalid("Artifact reference does not match its assigned identity")
