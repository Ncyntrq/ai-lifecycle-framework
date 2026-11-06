"""Read-only R5 planning audit. Run with python -B from the repository root."""

import collections
import hashlib
import json
import posixpath
import re
import subprocess
import sys
import urllib.parse
import zlib
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT / "scripts"))
import check_agent_state as governance  # noqa: E402
import check_git_recording_retention as retention  # noqa: E402

BASE = "docs/verification-evidence/git-recording-retention"
M2 = BASE + "/m2-supplement"
AMENDMENT = "docs/verification-evidence/git-recording-m2-supplement-plan-20261105"
S0 = M2 + "/s0-exception-plan-20261105"
R5 = M2 + "/r5-lossless-decision-20261106"
PACKET = M2 + "/r5-consolidated-plan-20261106"
PLAN = "docs/plans/m2-supplement-r5-consolidated-recovery.md"
MARKER = b"m2-supplement-r5-consolidated-plan-20261106"
REVIEW_DIR = "docs/reviews/governance-git-recording-retention/"
R5_RECORD = REVIEW_DIR + "m2-supplement-r5-lossless-decision-2026-11-06-r01.md"
AMENDMENT_RECORD = REVIEW_DIR + "git-recording-m2-supplement-amendment-2026-11-05-r01.md"
S0_RECORD = REVIEW_DIR + "m2-supplement-s0-exception-resource-plan-2026-11-06-r01.md"
ARCHIVE_TARGETS = {
    AMENDMENT_RECORD: (
        AMENDMENT + "/baseline.json",
        AMENDMENT + "/delivery-manifest.json",
        AMENDMENT + "/independent-review-source.txt",
    ),
    S0_RECORD: (S0 + "/governance-receipt.json",),
}
G3_README = "docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md"
LINK = re.compile(
    r"\[[^\]\n]*\]\(\s*(?:<([^>\n]+)>|([^\s)\n]+))"
    r"|(?m:^ {0,3}\[[^\]\n]+\]:[ \t]*(?:<([^>\n]+)>|(\S+)))"
)
FENCE = re.compile(r"(?ms)^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[^\n]*(?:\n|$)")


def git(*args, **kwargs):
    command = ["git", "--no-optional-locks", "--no-pager", "-c", "core.fsmonitor=false", *args]
    return subprocess.run(command, capture_output=True, **kwargs)


def pin(raw):
    return {"size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def read(path):
    return (ROOT / path).read_bytes()


def load(path):
    return json.loads(read(path))


def snapshot(record, candidate=None):
    raw = read(record) if candidate is None else candidate
    review = governance.parse_review(ROOT, record, raw.decode("utf-8"))
    archive = governance.archive_location(ROOT, record)
    stored = read(archive)
    return review, archive, stored, governance.validate_archive(ROOT, review, raw, stored)


def evidence_anomaly(raw):
    if b"\x00" in raw:
        return None
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
    crlf = raw.count(b"\r\n")
    trailing = sum(
        line.endswith((b" ", b"\t")) for line in raw.split(b"\n") if not line.endswith(b"\r")
    )
    trailing += sum(line.endswith((b" \r", b"\t\r")) for line in raw.split(b"\n"))
    if not (crlf or trailing or (raw and not raw.endswith(b"\n"))):
        return None
    return {
        "CRLF": crlf,
        "trailing_space_lines": trailing,
        "missing_final_LF": not raw.endswith(b"\n"),
    }


def incoming_edges(contents, targets):
    edges = collections.defaultdict(list)
    for source, raw in contents.items():
        if not source.endswith(".md"):
            continue
        document = FENCE.sub("", raw.decode("utf-8-sig", errors="replace"))
        for match in LINK.finditer(document):
            literal = next(group for group in match.groups() if group is not None)
            if literal.startswith(("#", "//")) or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", literal):
                continue
            target = urllib.parse.unquote(literal.split("#", 1)[0])
            logical = posixpath.normpath(posixpath.join(posixpath.dirname(source), target))
            if logical in targets:
                edges[logical].append({"source": source, "literal": literal})
    return edges


def native_whitespace(path):
    result = git(
        "diff", "--no-index", "--check", "--no-ext-diff", "--no-textconv", "--", "nul", path
    )
    assert result.returncode == 3 and not result.stderr
    return {
        "exit": result.returncode,
        "stdout": pin(result.stdout),
        "stderr": pin(result.stderr),
        "first_diagnostic": result.stdout.splitlines()[0].decode("utf-8"),
    }


def bounded_gzip(packed, raw_pin):
    decoder = zlib.decompressobj(wbits=31)
    raw = decoder.decompress(packed, raw_pin["size"] + 1)
    if not decoder.eof or decoder.unused_data or decoder.unconsumed_tail or pin(raw) != raw_pin:
        raise ValueError("support gzip identity mismatch")
    return raw


def inventory():
    files = sorted(
        set(
            git("ls-files", "--cached", "--others", "--exclude-standard", "-z", check=True)
            .stdout.decode()
            .split("\0")
        )
        - {""}
    )
    contents = {
        name: read(name) for name in files if name != PLAN and not name.startswith(PACKET + "/")
    }
    handoff = contents["docs/current.md"]
    if handoff.startswith(b"<!-- " + MARKER + b":start -->\n"):
        contents["docs/current.md"] = handoff.split(b"<!-- " + MARKER + b":end -->\n\n", 1)[1]
    identities = {name: pin(raw) for name, raw in contents.items()}
    git_state = {
        "count": len(contents),
        "content_inventory": pin(
            json.dumps(identities, sort_keys=True, separators=(",", ":")).encode()
        ),
        "current_handoff": identities["docs/current.md"],
        "head": git("rev-parse", "HEAD", check=True).stdout.decode().strip(),
        "branch": git("branch", "--show-current", check=True).stdout.decode().strip(),
        "raw_index": pin(read(".git/index")),
        "logical_index": pin(git("ls-files", "--stage", "-z", check=True).stdout),
        "config": pin(git("config", "--show-origin", "--null", "--list", check=True).stdout),
        "cached_patch": pin(
            git("diff", "--cached", "--binary", "--no-ext-diff", "--no-textconv", check=True).stdout
        ),
    }
    return contents, git_state


def main():
    contents, baseline = inventory()
    evidence = {
        name
        for name in contents
        if name.startswith(
            (
                "docs/verification-evidence/",
                "docs/reviews/",
                "docs/review-snapshots/",
                "docs/review-snapshot-recovery/",
            )
        )
    }
    anomalies = {
        name: anomaly
        for name in sorted(evidence)
        if (anomaly := evidence_anomaly(contents[name])) is not None
    }
    scope = load(AMENDMENT + "/scope-lock.json")
    members = {row["path"]: row for row in scope["members"]}
    references = {row["path"] for row in scope["references"]}
    live = set(scope["unchanged_live_members"])
    targets = evidence | set(members)
    incoming = incoming_edges(contents, targets)
    assert len(members) == 109 and len(references) == 41 and len(live) == 68
    assert references | live == members.keys() and not references & live
    assert all(
        pin(contents[name]) == {k: row[k] for k in ("sha256", "size")}
        for name, row in members.items()
    )
    recovered = {}
    for contract, storage in [
        (retention.load_contract(ROOT), retention.ROOT),
        (retention.supplement_contract(ROOT), retention.SUPPLEMENT),
    ]:
        recovered.update(
            retention.validate(ROOT, ROOT / storage / "provenance.json", contract, storage=storage)
        )
    assert len(recovered) == 629 and not recovered.keys() & members.keys()
    assert (
        sum(map(len, recovered.values())) + sum(row["size"] for row in members.values()) == 52877160
    )
    metadata = load(BASE + "/m2/rca-cached-fail-20261105/analysis-v2/metadata-ledger.json")
    internals = [row for row in metadata if row["kind"] == "internal retained-original declaration"]
    assert len(metadata) == 121 and len(internals) == 102
    commit_a = "docs/verification-evidence/COMMIT-A/20261026-a3-stat-cache-failure/"
    declared_package = {
        commit_a + "source/" + row["path"]: {key: row[key] for key in ("sha256", "size")}
        for row in load(commit_a + "package.json")["files"]
    }
    mismatches = []
    for row in internals:
        target = row["target"]
        actual = pin(contents[target])
        if row["source"] == "COMMIT-A package.json":
            assert actual == declared_package[target]
        else:
            assert actual == row["actual"]
            expected = row["declared"]
            if actual["sha256"] != (expected["sha256"] if isinstance(expected, dict) else expected):
                mismatches.append(target)
    assert mismatches == [G3_README]
    _, _, _, g3 = snapshot(
        "docs/reviews/governance-GOV-CE-001/gov-ce-001-runtime-pilot-g3-2026-11-05-r01.md"
    )
    assert len(g3[G3_README]) == 4664 and g3[G3_README] + b"\n" == contents[G3_README]
    partial = load(M2 + "/recovery-01/consumer-map-partial.json")
    for reader in partial["historical_recipe_readers"]:
        assert pin(contents[reader["path"]]) == reader["pin"]

    projections = []
    for record, paths in ARCHIVE_TARGETS.items():
        review, archive, stored, payloads = snapshot(record)
        corrupt = json.loads(stored)
        entry = next(row for row in corrupt["subjects"] if row["path"] == paths[0])
        entry["content_base64"] = "AA=="
        try:
            governance.validate_archive(
                ROOT, review, contents[record], json.dumps(corrupt).encode()
            )
        except governance.InvalidEvidence:
            pass
        else:
            raise AssertionError("corrupt archive payload accepted")
        for name in paths:
            assert name in anomalies and name not in members and name not in recovered
            assert payloads[name] == contents[name]
            projections.append(
                {
                    "logical_path": name,
                    "source_record": record,
                    "record": pin(contents[record]),
                    "snapshot": archive,
                    "snapshot_pin": pin(stored),
                    "review_base": review.base_revision,
                    "raw": pin(payloads[name]),
                    "raw_details": anomalies[name],
                    "markdown_edges": incoming[name],
                    "native_whitespace_diagnosis": native_whitespace(name),
                }
            )
    retention.names_valid([row["logical_path"] for row in projections])

    raw = contents[R5_RECORD]
    assert raw.endswith(b"\n") and len(raw) == 11997
    postimage = raw[:-1]
    review, archive, stored, payloads = snapshot(R5_RECORD, postimage)
    assert review.verdict == "PASS WITH NON-BLOCKING NOTES" and len(payloads) == 28
    for wrong in (raw, postimage[:-1], postimage + b"\r\n"):
        try:
            snapshot(R5_RECORD, wrong)
        except governance.InvalidEvidence:
            continue
        raise AssertionError("invalid record/archive pairing accepted")

    ledger_raw = contents[R5 + "/proposed-representations.json"]
    ledger = json.loads(ledger_raw)
    assert (
        pin(ledger_raw)["sha256"]
        == "9928aa5cb222aaa77503e008103c70d799e396699cb030e44ff14eee599a52db"
    )
    for row in ledger["entries"]:
        packed = contents[row.get("planning_candidate", row["selected_storage"])]
        assert pin(packed) == row["gzip"]
        assert bounded_gzip(packed, row["raw"]) == contents[row["logical_path"]]
    assert len(ledger["entries"]) == 13
    other = load(S0 + "/stream-ledger.json")
    for row in other:
        packed = contents[S0 + "/" + row["compressed_path"]]
        assert pin(packed) == row["compressed_identity"]
        assert (
            bounded_gzip(packed, {k: row[k] for k in ("sha256", "size")})
            == contents[S0 + "/" + row["raw_path"]]
        )
    assert len(other) == 2
    live_diagnostics = []
    for name in sorted(live & anomalies.keys()):
        assert not members[name]["selected"] and not incoming[name]
        assert any(row["target"] == name for row in internals)
        live_diagnostics.append(
            {"path": name, "native_whitespace_diagnosis": native_whitespace(name)}
        )
    print(
        json.dumps(
            {
                "scope": "read-only planning audit, not candidate admission",
                "baseline": baseline,
                "binding": {
                    "path": R5_RECORD,
                    "archive": archive,
                    "archive_pin": pin(stored),
                    "preimage": pin(raw),
                    "postimage": pin(postimage),
                    "subjects": len(payloads),
                    "negative_binding_cases": 3,
                    "removed_byte_if_adopted": "0x0A",
                },
                "archive_projection": projections,
                "gzip_ledger": {"pin": pin(ledger_raw), "roundtrips": len(ledger["entries"])},
                "s0_separate_stream_ledger": {
                    "pin": pin(contents[S0 + "/stream-ledger.json"]),
                    "roundtrips": len(other),
                },
                "main": {
                    "existing_restored": len(recovered),
                    "new_members": len(members),
                    "references": len(references),
                    "canonical_live": len(live),
                    "metadata": {"matches": 101, "historical_G3": 1, "outward_historical": 19},
                    "members": [
                        {
                            "path": name,
                            "historically_selected": members[name]["selected"],
                            "is_reference": name in references,
                            "markdown_edges": incoming[name],
                            "metadata_readers": [
                                row["source"] for row in internals if row["target"] == name
                            ],
                        }
                        for name in sorted(members)
                    ],
                    "unselected_canonical_live_diagnostics": live_diagnostics,
                    "historical_recipes": [
                        row["path"] for row in partial["historical_recipe_readers"]
                    ],
                },
                "broad_discovery": {
                    "evidence_paths": len(evidence),
                    "anomalies": [
                        {
                            "path": name,
                            **details,
                            "pin": pin(contents[name]),
                            "markdown_edges": incoming[name],
                        }
                        for name, details in anomalies.items()
                    ],
                },
            },
            indent=2,
            sort_keys=True,
        )
    )


def eof_sweep():
    contents, baseline = inventory()
    rows = []
    for path, raw in contents.items():
        if not path.startswith(
            ("docs/verification-evidence/", "docs/reviews/", "docs/review-snapshot")
        ):
            continue
        if not raw.endswith((b"\n\n", b"\r\n\r\n")) or b"\x00" in raw:
            continue
        try:
            raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        rows.append({"path": path, "pin": pin(raw)})
    assert len(rows) == 16
    edges = incoming_edges(contents, {row["path"] for row in rows})
    scope = load(AMENDMENT + "/scope-lock.json")
    members = {row["path"]: row for row in scope["members"]}
    handoff = contents["docs/current.md"]
    for row in rows:
        path = row["path"]
        if path == R5_RECORD:
            row["disposition"] = "exact one-byte recovery proposed"
        elif path == G3_README:
            row["disposition"] = "both historical and live identities in fixed main contract"
        elif path in members:
            assert not members[path]["selected"] and not edges[path]
            row["disposition"] = "fixed main package, unselected canonical-live original"
            row["native_whitespace_diagnosis"] = native_whitespace(path)
        elif path.startswith(M2 + "/"):
            assert path.endswith("/current-handoff-addition.txt") and not edges[path]
            raw = contents[path]
            marker = re.match(rb"<!-- ([a-z0-9-]+):start -->\n", raw)[1]
            opening = b"<!-- " + marker + b":start -->\n"
            closing = b"<!-- " + marker + b":end -->\n\n"
            assert raw.endswith(closing)
            assert handoff.count(opening) == handoff.count(closing) == 1
            start = handoff.index(opening)
            end = handoff.index(closing, start) + len(closing)
            assert handoff[start:end] == raw
            row["disposition"] = "historical handoff overlay in original docs/current.md namespace"
            row["block_marker"] = marker.decode()
            row["native_whitespace_diagnosis"] = native_whitespace(path)
        else:
            row["disposition"] = "historical evidence or older valid binding outside new R5 scope"
    assert sum("block_marker" in row for row in rows) == 5
    assert sum(row["disposition"].startswith("fixed main package") for row in rows) == 2
    print(json.dumps({"baseline": baseline, "eof_blank_lines": rows}, indent=2, sort_keys=True))


if __name__ == "__main__":
    if sys.argv[1:] == ["--eof"]:
        eof_sweep()
    else:
        assert not sys.argv[1:]
        main()
