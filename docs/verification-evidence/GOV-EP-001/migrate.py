"""One-task create-only preparation and journaled promotion. No automatic rollback.

Usage: python -B .../migrate.py prepare|promote|preservation
Run from the canonical repository. Existing outputs are verified, never rebound.
"""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import check_evidence_package as ep

OUT = ROOT / ep.PACKAGE_ROOT
STAGE = ROOT / ".tmp/gov-ep-001-staging"
OLD = ROOT / ".tmp/goviso-host-admin/20261021T105839Z-99cd82df4d43/exact-candidate"
PLAN = "docs/plans/evidence-provenance-remediation.md"


def git(root, *args, data=None):
    p = subprocess.run(["git", "--no-optional-locks", "-C", str(root), *args],
                       input=data, capture_output=True,
                       env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    ep.need(p.returncode == 0, "git failed: " + args[0])
    return p.stdout


def identity(root):
    index = Path(git(root, "rev-parse", "--path-format=absolute", "--git-path", "index").decode().strip())
    return {"head": git(root, "rev-parse", "HEAD").decode().strip(),
            "index": ep.sha(index.read_bytes()),
            "entries": ep.sha(git(root, "ls-files", "--stage", "-z")),
            "staged": ep.sha(git(root, "diff", "--cached", "--binary", "--full-index", "--no-ext-diff"))}


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(value if isinstance(value, bytes) else ep.json_bytes(value))
        stream.flush()
        os.fsync(stream.fileno())


def protected():
    paths = git(ROOT, "ls-files", "--cached", "--others", "--exclude-standard", "-z").decode().split("\0")
    excluded = {PLAN, "scripts/check_evidence_package.py", "tests/unit/test_evidence_package.py"}
    excluded.update(ep.SOURCE + "/" + n for n in ep.SUCCESSORS)
    return {p: ep.sha((ROOT / p).read_bytes()) for p in sorted(set(paths))
            if p and p not in excluded and not p.startswith(ep.PACKAGE_ROOT + "/")}


def old_candidate():
    m = json.loads((OLD / "manifest.json").read_bytes())
    ep.need(ep.sha((OLD / "manifest.json").read_bytes()) == ep.CANDIDATE_PIN, "old manifest drift")
    ep.need(m["tree"] == ep.TREE, "old tree drift")
    actual = {p: ep.sha((OLD / "repo" / p).read_bytes()) for p in m["files"]}
    ep.need(actual == {p: v["sha256"] for p, v in m["files"].items()}, "old candidate drift")
    return {"identity": identity(OLD / "repo"), "manifest": ep.CANDIDATE_PIN, "files": actual}


def prepare():
    expected = {"head": "d6733f42456e218a2ef92ae0b1a8d8aa12e0d395",
                "index": "304e40328549ddb7c22d970ce38e3c6f4e4ebafa649d105c60d1b5caedfdbc6a",
                "entries": "eb77640f91e9ab46a29d9b1999a6729939e1b5cbe675adec6d16192025ccf6d0",
                "staged": "46db2f3a735580a85005932de3ecface1d8a21780820ffa035cde4ef2c84bbf3"}
    ep.need(identity(ROOT) == expected, "canonical baseline drift")
    payloads = {n: (ROOT / ep.SOURCE / n).read_bytes() for n in ep.PINS}
    ep.validate_payloads(payloads)
    before = {"canonical": expected, "protected": protected(), "old_candidate": old_candidate()}
    save(OUT / "before.json", before)
    # Retain raw canonical identity inputs outside the original bundle.
    save(OUT / "baseline-inputs.tar.gz", ep.package_bytes({
        "index.bin": (ROOT / ".git/index").read_bytes(),
        "entries.bin": git(ROOT, "ls-files", "--stage", "-z"),
        "staged.patch": git(ROOT, "diff", "--cached", "--binary", "--full-index", "--no-ext-diff"),
    }))
    packed = ep.package_bytes(payloads)
    ep.need(ep.unpack(packed) == payloads, "independent retention validation failed")
    manifest = {"schema": "evidence-package-v1", "task_id": ep.TASK,
                "created_at": datetime.datetime.now(datetime.UTC).isoformat(),
                "source_directory": ep.SOURCE,
                "source_candidate": {"manifest_sha256": ep.CANDIDATE_PIN, "tree": ep.TREE},
                "authorization_reference": "Human instruction 2026-10-22: Làm GOV-EP-001. Exact migration as specified in " + PLAN,
                "supersession_role": "storage-reference-only; historical claims unchanged",
                "originals": [ep.original(n) for n in sorted(ep.PINS)],
                "original_checksum_file": ep.original("SHA256SUMS.txt"),
                "package": {"path": ep.PACKAGE, "stored_size": len(packed), "stored_sha256": ep.sha(packed)}}
    raw = ep.json_bytes(manifest)
    save(STAGE / ep.PACKAGE, packed)
    save(STAGE / ep.MANIFEST, raw)
    for name in ep.PINS:
        content = payloads[name]
        if name in ep.JSON_MEMBERS:
            content = ep.json_bytes(ep.descriptor(name, manifest, raw))
        elif name in ep.SUCCESSORS:
            content = ep.notice(name, manifest, raw)
        save(STAGE / ep.SOURCE / name, content)
    validated, retained, mraw = ep.validate_manifest(STAGE, STAGE / ep.MANIFEST)
    ep.validate_references(STAGE, validated, mraw)
    ep.need(retained == payloads, "staging retention differs")
    save(OUT / "prepared.json", {"status": "PASS", "package_sha256": ep.sha(packed),
         "manifest_sha256": ep.sha(raw), "successors": {
             n: {"before_sha256": ep.PINS[n][1], "after_sha256": ep.sha((STAGE / ep.SOURCE / n).read_bytes())}
             for n in ep.SUCCESSORS}})
    counts = {n: payloads[n].count(b"\r\n") for n in ep.SUCCESSORS if n != "README.md"}
    ep.need(sum(counts.values()) == 7119, "diagnosis count drift")
    text = "# Additive erratum — 2026-10-22 (Asia/Bangkok)\n\n"
    text += "The original qa-results.json line 74 asserts that no trailing CR was present.\n"
    text += "That assertion is contradicted by the retained original bytes. It remains unchanged\n"
    text += "inside the package, under its original hash; this erratum does not rerun its checks.\n\n"
    text += "| Original member | CRLF sequences |\n| --- | ---: |\n"
    text += "".join(f"| {n} | {count} |\n" for n, count in sorted(counts.items()))
    text += "\nTotal: 7,119 terminal CR findings. No space/tab precedes those CRs.\n"
    ep.need(all(not line.endswith((b" \r", b"\t\r")) for n in counts for line in payloads[n].split(b"\n")), "unexpected space/tab")
    text += "The originating write operation and time are unknown. Hash consistency proves\n"
    text += "retention, not whitespace eligibility or correctness of historical claims.\n\n"
    text += "The 2026-10-21 full runner remains FAIL (exit 1; cached raw Git exit 2).\n"
    text += "SECRET_OUTPUT_DETECTED and the stale STARTED summary remain separate harness issues.\n"
    text += "This task changes storage representation only; GOV-ISO-001/R02 remains open.\n\n"
    text += "[Original identities and package](provenance.json). Retrieval commands are in\n"
    text += "[the successor README](../GOV-ISO-001/2026-10-19/README.md).\n"
    save(OUT / "erratum-2026-10-22.md", text.encode())
    print("PASS: prepared package, references, erratum; original entry points unchanged")


def promote():
    prepared = json.loads((OUT / "prepared.json").read_bytes())
    before = json.loads((OUT / "before.json").read_bytes())
    ep.need(identity(ROOT) == before["canonical"] and protected() == before["protected"], "protected drift")
    ep.need(old_candidate() == before["old_candidate"], "old candidate drift")
    m, _, raw = ep.validate_manifest(STAGE, STAGE / ep.MANIFEST)
    ep.validate_references(STAGE, m, raw)
    ep.need(ep.sha(raw) == prepared["manifest_sha256"], "prepared manifest drift")
    journal = OUT / "journal"
    journal.mkdir(exist_ok=True)
    operations = [(ep.PACKAGE, None, prepared["package_sha256"]),
                  (ep.MANIFEST, None, prepared["manifest_sha256"])]
    operations += [(ep.SOURCE + "/" + n, v["before_sha256"], v["after_sha256"])
                   for n, v in prepared["successors"].items()]
    for i, (relative, old, new) in enumerate(operations):
        path = ep.local_path(ROOT, relative)
        content = (STAGE / relative).read_bytes()
        ep.need(ep.sha(content) == new, "staged bytes drift")
        intent = {"path": relative, "before_sha256": old, "after_sha256": new}
        start, done = journal / f"{i:02}-intent.json", journal / f"{i:02}-done.json"
        if start.exists():
            ep.need(start.read_bytes() == ep.json_bytes(intent), "journal intent drift")
        else:
            ep.need(not path.exists() if old is None else ep.sha(path.read_bytes()) == old, "pre-replacement pin mismatch")
            save(start, intent)
        if done.exists():
            ep.need(done.read_bytes() == ep.json_bytes(intent) and ep.sha(path.read_bytes()) == new, "completed step drift")
            continue
        if path.exists() and ep.sha(path.read_bytes()) == new:
            save(done, intent)  # Interrupted after write, before completion record.
            continue
        if old is None:
            save(path, content)
        else:
            ep.need(ep.sha(path.read_bytes()) == old, "immediate predecessor mismatch")
            # In-place write is journaled; any interrupted partial write stops recovery.
            with path.open("r+b") as stream:
                ep.need(ep.sha(stream.read()) == old, "predecessor changed before write")
                stream.seek(0)
                stream.write(content)
                stream.truncate()
                stream.flush()
                os.fsync(stream.fileno())
        ep.need(ep.sha(path.read_bytes()) == new, "written successor mismatch")
        save(done, intent)
    m, _, raw = ep.validate_manifest(ROOT, ROOT / ep.MANIFEST)
    ep.validate_references(ROOT, m, raw)
    print("PASS: journaled migration complete; historical claims unchanged")


def preservation():
    before = json.loads((OUT / "before.json").read_bytes())
    current = {"canonical": identity(ROOT), "protected": protected(), "old_candidate": old_candidate()}
    ep.need(current == before, "preservation mismatch")
    save(OUT / "preservation.json", {"status": "PASS", "after": current})
    print("PASS: canonical Git, protected files and previous candidate unchanged")


if __name__ == "__main__":
    {"prepare": prepare, "promote": promote, "preservation": preservation}[sys.argv[1]]()
