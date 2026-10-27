"""One-time GOV-RB-001 recovery recipe; never edits subjects or the review record.

Run only under the GOV-RB-001 recovery grant. The preservation capture is input;
the generic builder/publisher validates every recovered byte against the record.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import capture_review_snapshot as capture  # noqa: E402
import check_agent_state as checker  # noqa: E402

BACKUP = Path(__file__).parent / "20261016T082607345662Z"
RECORD = "docs/reviews/publication-PUB-002/aud03-pub002-2026-10-16-r01.md"
EXPECTED = {
    "docs/current.md": "f34305bde7a950842501e07676c5ec1d5c244932069f922c19f3e0206583df09",
    "docs/plans/publication-remediation-tasks.md": (
        "e4319e86aedbeee4c107fff2019b91b7929943b6c65ce090007e72d4d4859e64"
    ),
    "docs/plans/publication-remediation.md": (
        "962848023ecab21efb3a6b2018e8bfd6981e300eaa31f14d6dde77e6ec2e11df"
    ),
}


def remove(data, pattern):
    result, count = re.subn(pattern, b"", data, flags=re.DOTALL)
    if count != 1:
        raise ValueError("recipe requires exactly one bounded match")
    return result


def paragraph(data, prefix):
    return re.search(re.escape(prefix) + rb".*?\n\n", data, re.DOTALL)[0]


def main():
    inventory_raw = (BACKUP / "inventory.json").read_bytes()
    if checker.digest(inventory_raw) != (BACKUP / "inventory.sha256").read_text().strip():
        raise ValueError("preservation inventory mismatch")
    inventory = json.loads(inventory_raw)
    entries = {e["path"]: e for e in inventory["files"]}

    def preserved(path):
        entry = entries[path]
        data = (BACKUP / entry["copy"]).read_bytes()
        if len(data) != entry["size"] or checker.digest(data) != entry["sha256"]:
            raise ValueError("preservation copy mismatch: " + path)
        return data

    record = preserved(RECORD)
    if checker.digest(record) != "2c505f7a189fa387dd1e3ebdd7cbc9c1bf6659ca12f9ca74bc071c3f2f282039":
        raise ValueError("immutable record fingerprint mismatch")
    review = checker.parse_review(ROOT, RECORD, record.decode())
    payloads = {s.path: preserved(s.path) for s in review.subjects}
    current, board, plan = EXPECTED
    for path, marker in ((current, b"handoff"), (board, b"pointer")):
        payloads[path] = remove(
            payloads[path],
            (
                rb"<!-- gov-rb-001-handoff:start -->.*?<!-- gov-rb-001-handoff:end -->\n\n"
                if marker == b"handoff"
                else rb"\n<!-- gov-rb-001-pointer:start -->.*?<!-- gov-rb-001-pointer:end -->\n\Z"
            ),
        )
    for path, expected in EXPECTED.items():
        if checker.digest(payloads[path]) != expected:
            raise ValueError("diagnosis-time hash mismatch: " + path)
    payloads[current] = remove(
        payloads[current],
        rb"## AUD-02 / PUB-001 implementation handoff.*?"
        rb"(?=## AUD-03 / PUB-002 implementation handoff)",
    )
    payloads[board] = remove(
        payloads[board],
        rb"### AUD-02 / PUB-001 repair grant.*?(?=### AUD-03 / PUB-002 repair grant)",
    )
    original_board = checker.Git(ROOT).blob(review.base_revision, board)
    row = rb"\| PUB-001 \|[^\n]*"
    original_row = re.search(row, original_board)[0]
    payloads[board] = re.sub(row, lambda _: original_row, payloads[board])
    prefix = b"8 I001 + 1 F401 + 5 E501 and the format failure."
    payloads[board] = payloads[board].replace(
        paragraph(payloads[board], prefix), paragraph(original_board, prefix), 1
    )
    for prefix in (
        b"The later AUD-02 / PUB-001 grant",
        b"AUD-02 execution (2026-10-16):",
        b"Later AUD-02 outcome:",
    ):
        payloads[plan] = payloads[plan].replace(paragraph(payloads[plan], prefix), b"", 1)
    payloads[plan] = remove(
        payloads[plan],
        "- 2026-10-16: direct **“Làm AUD-02.”**".encode().replace(b"*", rb"\*")
        + rb".*?(?=- 2026-10-16:)",
    )
    payloads[plan] = remove(payloads[plan], rb"\n## AUD-02 / PUB-001 execution.*\Z")
    for subject in review.subjects:
        if not checker.matches(subject, payloads[subject.path]):
            raise ValueError("reconstructed manifest mismatch: " + subject.path)
    artifact = capture.build_archive(
        ROOT,
        RECORD,
        record,
        payloads,
        method="reconstruction",
        source=(
            "Human instruction 'Lam GOV-RB-001'; docs/plans/review-binding-durability.md "
            "recovery recipe; preservation 20261016T082607345662Z; this script removes only "
            "specified additions in memory and requires all original hashes/sizes"
        ),
    )
    result = capture.publish_archive(ROOT, RECORD, record, artifact, lambda: None)
    print("PASS: all five reconstructed subjects match; archive", result)


if __name__ == "__main__":
    main()
