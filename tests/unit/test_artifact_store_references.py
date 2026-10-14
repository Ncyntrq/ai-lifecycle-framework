import ast
import builtins
import io
import os
import sys
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from ai_lifecycle.infrastructure import artifact_store
from ai_lifecycle.infrastructure.artifact_store import (
    _ArtifactReferenceInvalid,
    _parse_artifact_reference,
    _require_artifact_reference,
)

WORKFLOW_ID = UUID("aaaaaaaa-aaaa-1aaa-8aaa-aaaaaaaaaaaa")
OPERATION_ID = UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb")
ARTIFACT_ID = UUID("cccccccc-cccc-0ccc-0ccc-cccccccccccc")
OTHER_ID = UUID("dddddddd-dddd-5ddd-8ddd-dddddddddddd")
IDENTITIES = (WORKFLOW_ID, OPERATION_ID, ARTIFACT_ID)
STAGING = f"local://staging/{WORKFLOW_ID}/{OPERATION_ID}/{ARTIFACT_ID}/output.bin"
PREPARED = f"local://prepared/{WORKFLOW_ID}/{OPERATION_ID}/{ARTIFACT_ID}/artifact.bin"
REFERENCES = (STAGING, PREPARED)
SOURCE = Path(__file__).resolve().parents[2] / "src/ai_lifecycle/infrastructure/artifact_store.py"


@pytest.mark.parametrize("reference", REFERENCES)
def test_canonical_references_return_only_exact_uuid_identities(reference: str) -> None:
    assert _parse_artifact_reference(reference) == IDENTITIES
    assert (
        _require_artifact_reference(
            reference,
            expected_reference=reference,
            workflow_id=WORKFLOW_ID,
            operation_id=OPERATION_ID,
            artifact_id=ARTIFACT_ID,
        )
        is None
    )


@pytest.mark.parametrize(
    "namespace,basename", [("staging", "output.bin"), ("prepared", "artifact.bin")]
)
@pytest.mark.parametrize(
    "identity",
    [UUID(int=0), UUID(int=(1 << 128) - 1), OTHER_ID, ARTIFACT_ID],
)
def test_q1_does_not_restrict_uuid_version_or_variant(
    namespace: str, basename: str, identity: UUID
) -> None:
    reference = f"local://{namespace}/{identity}/{identity}/{identity}/{basename}"
    assert _parse_artifact_reference(reference) == (identity, identity, identity)


@pytest.mark.parametrize("reference", REFERENCES)
@pytest.mark.parametrize("component", [3, 4, 5])
def test_each_foreign_workflow_operation_candidate_or_publication_is_rejected(
    reference: str, component: int
) -> None:
    parts = reference.split("/")
    parts[component] = str(OTHER_ID)
    foreign = "/".join(parts)
    assert _parse_artifact_reference(foreign)[component - 3] == OTHER_ID
    with pytest.raises(_ArtifactReferenceInvalid, match="assigned identity"):
        _require_artifact_reference(
            foreign,
            expected_reference=reference,
            workflow_id=WORKFLOW_ID,
            operation_id=OPERATION_ID,
            artifact_id=ARTIFACT_ID,
        )


@pytest.mark.parametrize("reference", REFERENCES)
@pytest.mark.parametrize("component", [0, 1, 2])
def test_matching_reference_still_requires_every_trusted_core_identity(
    reference: str, component: int
) -> None:
    expected_ids = list(IDENTITIES)
    expected_ids[component] = OTHER_ID
    with pytest.raises(_ArtifactReferenceInvalid, match="assigned identity"):
        _require_artifact_reference(
            reference,
            expected_reference=reference,
            workflow_id=expected_ids[0],
            operation_id=expected_ids[1],
            artifact_id=expected_ids[2],
        )


@pytest.mark.parametrize("reference", REFERENCES)
def test_entire_expected_reference_must_match_including_namespace(reference: str) -> None:
    other_family = PREPARED if reference == STAGING else STAGING
    with pytest.raises(_ArtifactReferenceInvalid, match="assigned identity"):
        _require_artifact_reference(
            reference,
            expected_reference=other_family,
            workflow_id=WORKFLOW_ID,
            operation_id=OPERATION_ID,
            artifact_id=ARTIFACT_ID,
        )


@pytest.mark.parametrize("reference", REFERENCES)
@pytest.mark.parametrize("component", [3, 4, 5])
@pytest.mark.parametrize(
    "replacement",
    [
        str(WORKFLOW_ID).upper(),
        WORKFLOW_ID.hex,
        "{" + str(WORKFLOW_ID) + "}",
        WORKFLOW_ID.urn,
        " " + str(WORKFLOW_ID),
        str(WORKFLOW_ID) + "\n",
        str(WORKFLOW_ID).replace("-", "_"),
        "not-a-uuid",
        "",
        ".",
        "..",
    ],
)
def test_noncanonical_uuid_components_are_not_normalized(
    reference: str, component: int, replacement: str
) -> None:
    parts = reference.split("/")
    parts[component] = replacement
    with pytest.raises(_ArtifactReferenceInvalid):
        _parse_artifact_reference("/".join(parts))


def malformed_references(reference: str) -> list[str]:
    parts = reference.split("/")
    wrong_basename = "artifact.bin" if parts[2] == "staging" else "output.bin"
    return [
        reference.replace("local:", "file:", 1),
        reference.replace("local:", "LOCAL:", 1),
        reference.replace("local://", "local:/", 1),
        reference.replace("local://", "local:///", 1),
        reference.replace(parts[2], parts[2].upper(), 1),
        reference.replace(parts[2], "models", 1),
        reference.replace(parts[-1], wrong_basename),
        reference.replace(parts[-1], parts[-1].upper()),
        reference.replace(parts[-1], parts[-1] + "."),
        reference.replace(parts[-1], parts[-1] + " "),
        reference.replace(parts[-1], parts[-1] + ":stream"),
        reference.replace(parts[3] + "/", "", 1),
        reference.replace(parts[3] + "/", parts[3] + "/extra/", 1),
        reference.replace(parts[3] + "/", "./" + parts[3] + "/", 1),
        reference.replace(parts[3] + "/", "../" + parts[3] + "/", 1),
        reference.replace(parts[3] + "/", parts[3] + "//", 1),
        reference.replace("/", "\\"),
        reference.replace(parts[3], "%61" + parts[3][1:], 1),
        reference.replace(parts[3], "%2e%2e", 1),
        reference.replace(parts[3], "%ZZ", 1),
        reference.replace(parts[3], parts[3] + "%2fextra", 1),
        reference.replace(parts[3], "\uff41" + parts[3][1:], 1),
        reference.replace(parts[2], "user@" + parts[2], 1),
        reference.replace(parts[2], parts[2] + ":80", 1),
        reference.replace(parts[2], "[::1]", 1),
        reference + "?query=private-marker",
        reference + "#fragment",
        reference + "/",
        reference + "\x00",
        " " + reference,
        reference + "\n",
        reference + reference,
        "prefix" + reference,
        reference.replace("/output.bin", "/output.bin/../output.bin"),
    ]


@pytest.mark.parametrize(
    "reference",
    sorted(
        {value for canonical in REFERENCES for value in malformed_references(canonical)}
        - set(REFERENCES)
    ),
)
def test_malformed_syntax_never_matches_a_valid_prefix_or_normalized_alias(reference: str) -> None:
    with pytest.raises(_ArtifactReferenceInvalid) as failure:
        _parse_artifact_reference(reference)
    assert reference not in str(failure.value)


@pytest.mark.parametrize(
    "reference", [None, b"local://staging", 1, 1.0, True, [], {}, WORKFLOW_ID, ""]
)
def test_empty_and_wrong_type_references_raise_only_the_narrow_typed_error(
    reference: object,
) -> None:
    with pytest.raises(_ArtifactReferenceInvalid):
        _parse_artifact_reference(reference)
    with pytest.raises(_ArtifactReferenceInvalid):
        _require_artifact_reference(
            STAGING,
            expected_reference=reference,
            workflow_id=WORKFLOW_ID,
            operation_id=OPERATION_ID,
            artifact_id=ARTIFACT_ID,
        )


@pytest.mark.parametrize(
    "expected_reference", [STAGING.upper(), STAGING + "#fragment", PREPARED + "/"]
)
def test_expected_reference_is_itself_validated_without_normalization(
    expected_reference: str,
) -> None:
    with pytest.raises(_ArtifactReferenceInvalid):
        _require_artifact_reference(
            STAGING,
            expected_reference=expected_reference,
            workflow_id=WORKFLOW_ID,
            operation_id=OPERATION_ID,
            artifact_id=ARTIFACT_ID,
        )


@pytest.mark.parametrize("identity", [None, str(WORKFLOW_ID), 1, True])
@pytest.mark.parametrize("component", [0, 1, 2])
def test_core_identity_arguments_cannot_be_coerced(identity: Any, component: int) -> None:
    identities: list[Any] = list(IDENTITIES)
    identities[component] = identity
    with pytest.raises(_ArtifactReferenceInvalid):
        _require_artifact_reference(
            STAGING,
            expected_reference=STAGING,
            workflow_id=identities[0],
            operation_id=identities[1],
            artifact_id=identities[2],
        )


def test_s1_import_boundary_has_only_uuid_and_no_success_backend_or_dto() -> None:
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    imports = [node for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))]
    assert len(imports) == 1
    assert isinstance(imports[0], ast.ImportFrom)
    assert imports[0].module == "uuid"
    assert {
        node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))
    } == {
        "_ArtifactReferenceInvalid",
        "_parse_artifact_reference",
        "_require_artifact_reference",
    }
    assert issubclass(_ArtifactReferenceInvalid, ValueError)
    assert not hasattr(artifact_store, "PublishedPreparedDataDescriptor")


def test_module_initialization_and_validation_perform_no_storage_or_foreign_imports(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Reading/compiling the approved source is test setup, outside the pure-operation guard.
    code = compile(SOURCE.read_text(encoding="utf-8"), str(SOURCE), "exec")
    original_import = builtins.__import__
    probe: dict[str, Any] = {"__name__": "_s1_pure_import_probe"}
    modules_before = set(sys.modules)

    def forbid_io(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("S1 attempted filesystem or storage I/O")

    def only_uuid(name: str, *args: Any, **kwargs: Any) -> Any:
        assert name == "uuid", f"S1 attempted a foreign import: {name}"
        return original_import(name, *args, **kwargs)

    with monkeypatch.context() as guard:
        guard.setattr(builtins, "open", forbid_io)
        guard.setattr(io, "open", forbid_io)
        for name in (
            "open",
            "stat",
            "lstat",
            "mkdir",
            "makedirs",
            "rename",
            "replace",
            "remove",
            "unlink",
            "rmdir",
            "fsync",
            "read",
            "write",
            "scandir",
        ):
            guard.setattr(os, name, forbid_io)
        guard.setattr(builtins, "__import__", only_uuid)
        exec(code, probe)
        for reference in REFERENCES:
            assert probe["_parse_artifact_reference"](reference) == IDENTITIES
            assert (
                probe["_require_artifact_reference"](
                    reference,
                    expected_reference=reference,
                    workflow_id=WORKFLOW_ID,
                    operation_id=OPERATION_ID,
                    artifact_id=ARTIFACT_ID,
                )
                is None
            )
        try:
            probe["_parse_artifact_reference"](STAGING + "?bad")
        except probe["_ArtifactReferenceInvalid"]:
            pass
        else:
            raise AssertionError("Malformed reference accepted")
    assert set(sys.modules) == modules_before
