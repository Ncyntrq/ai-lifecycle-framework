"""Bounded real-process crash and reopen checks for the test-only B05 fixture."""

import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from queue import Queue
from threading import Thread
from time import monotonic
from typing import BinaryIO, TypedDict, cast

import pytest
from _cloud_artifact_restart_fixture import Candidate, Control, Identity, State

WORKER = Path(__file__).with_name("_cloud_artifact_restart_fixture.py").resolve()
APPROVED_ROOT = WORKER.parents[2] / ".tmp" / "cloud-b05-offline-fixture"
DATA = b"sealed fixture payload"
GENERATION = "18446744073709551615"
FENCE = "fence-2"
IDENTITY = Identity(
    journal="fixture-journal",
    operation="fixture-operation",
    attempt="fixture-attempt",
    target="synthetic-gcs",
    qualification="synthetic-profile-r1",
    key="prepared/fixture/artifact.bin",
    marker="fixture-marker",
)
MAX_OUTPUT = 64 * 1_024
SUITE_DEADLINE = monotonic() + 600
CASE_COUNT = 0


class Event(TypedDict):
    event: str
    state: State | None


def _read_output(stream: BinaryIO, events: Queue[bytes | None]) -> None:
    remaining = MAX_OUTPUT
    while line := stream.readline(remaining + 1):
        remaining -= len(line)
        if remaining < 0:
            events.put(b"")
            return
        events.put(line)
    events.put(None)


class Supervisor:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.journal = root / "journal.json"
        self.pending = root / "journal.pending"
        self.effect = root / "effect.json"
        self.pinned = root / "pinned.bin"
        self.minimum_revision = 0
        self.commits: dict[int, bytes] = {}
        self.pids: set[int] = set()
        (root / "sealed.bin").write_bytes(DATA)

    def expected(self, generation: str | None = None) -> State:
        return State(
            **IDENTITY,
            schema=1,
            revision=1 if generation is None else 2,
            fence=FENCE,
            size=len(DATA),
            sha256=sha256(DATA).hexdigest(),
            reservation=len(DATA),
            phase="armed" if generation is None else "pinned",
            generation=generation,
        )

    def candidate(self, generation: str = GENERATION) -> Candidate:
        return Candidate(
            attempt=IDENTITY["attempt"],
            target=IDENTITY["target"],
            qualification=IDENTITY["qualification"],
            key=IDENTITY["key"],
            marker=IDENTITY["marker"],
            generation=generation,
            size=len(DATA),
            locked=True,
            retain_until=300,
        )

    def _snapshot(self) -> tuple[bytes | None, bytes | None]:
        return tuple_snapshot(self.journal, self.effect)

    def _limits(self) -> None:
        files = list(self.root.iterdir())
        assert len(files) <= 16
        assert all(p.is_file() and not p.is_symlink() and not p.is_junction() for p in files)
        assert sum(p.stat().st_size for p in files) <= 256 * 1_024
        for artifact in (self.root / "sealed.bin", self.pinned):
            assert not artifact.exists() or artifact.stat().st_size <= 4_096

    def _observe(self, message: Event) -> bytes | None:
        event, state = message["event"], message["state"]
        if event == "BEFORE_INTENT":
            assert not self.journal.exists() and not self.effect.exists()
            assert state == self.expected() == json.loads(self.pending.read_bytes())
            return b"continue\n"
        if event in ("COMMITTED_INTENT", "COMMITTED_PIN"):
            expected = self.expected(GENERATION if event == "COMMITTED_PIN" else None)
            raw = self.journal.read_bytes()
            assert state == expected == json.loads(raw)
            assert not self.pending.exists()
            if event == "COMMITTED_INTENT":
                assert not self.effect.exists()
            self.minimum_revision = expected["revision"]
            self.commits[self.minimum_revision] = raw
            return b"continue\n"
        if event == "EFFECT":
            assert self.journal.read_bytes() == self.commits[1]
            assert state == self.expected()
            assert json.loads(self.effect.read_bytes()) == {
                "attempt": IDENTITY["attempt"],
                "target": IDENTITY["target"],
                "qualification": IDENTITY["qualification"],
                "key": IDENTITY["key"],
                "marker": IDENTITY["marker"],
                "size": len(DATA),
                "sha256": sha256(DATA).hexdigest(),
            }
            return GENERATION.encode("ascii") + b"\n"
        assert event in {"ABSENT", "UNRESOLVED", "VERIFIED", "REJECTED", "DONE"}
        return None

    def run(
        self,
        mode: str,
        *,
        stop: str | None = None,
        candidates: list[Candidate] | None = None,
        complete: bool = True,
        lease: str = FENCE,
        identity: Identity = IDENTITY,
    ) -> Event:
        assert len(self.pids) < 5
        self._limits()
        control = Control(
            identity=identity,
            minimum_revision=self.minimum_revision,
            fence=FENCE,
            lease=lease,
            now=100,
            minimum_retention=30,
            complete=complete,
            candidates=[] if candidates is None else candidates,
        )
        deadline = min(SUITE_DEADLINE, monotonic() + 30)
        assert deadline - monotonic() > 5
        env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
        process = subprocess.Popen(
            [sys.executable, "-B", "-I", str(WORKER), mode, json.dumps(control)],
            cwd=self.root,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        events: Queue[bytes | None] = Queue()
        last: Event | None = None
        killed = False
        reader: Thread | None = None
        try:
            assert process.pid not in self.pids
            self.pids.add(process.pid)
            assert process.stdin is not None and process.stdout is not None
            reader = Thread(target=_read_output, args=(process.stdout, events), daemon=True)
            reader.start()
            while (line := events.get(timeout=max(0, deadline - 5 - monotonic()))) is not None:
                assert line, "Child output limit exceeded"
                message = cast(Event, json.loads(line))
                last = message
                self._limits()
                command = self._observe(message)
                if message["event"] == stop:
                    assert process.poll() is None
                    process.kill()
                    killed = True
                    break
                if command is not None:
                    process.stdin.write(command)
                    process.stdin.flush()
            wait_until = deadline if killed else deadline - 5
            exit_code = process.wait(timeout=max(0, wait_until - monotonic()))
        finally:
            try:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=max(0, deadline - monotonic()))
            finally:
                if process.stdin is not None:
                    process.stdin.close()
                if reader is not None:
                    reader.join(timeout=max(0, deadline - monotonic()))
                    assert not reader.is_alive(), "Child output reader did not terminate"
                if process.stdout is not None:
                    process.stdout.close()

        assert last is not None
        if stop is not None:
            assert killed and last["event"] == stop and exit_code != 0
            assert events.get_nowait() is None and events.empty()
        else:
            assert exit_code == (2 if last["event"] == "REJECTED" else 0)
        assert monotonic() <= deadline
        self._limits()
        journal, effect = self._snapshot()
        print(
            json.dumps(
                {
                    "scenario": self.root.name,
                    "pid": process.pid,
                    "exit": exit_code,
                    "event": last["event"],
                    "killed": killed,
                    "journal_sha256": None if journal is None else sha256(journal).hexdigest(),
                    "effect_count": int(effect is not None),
                    "generation": None if last["state"] is None else last["state"]["generation"],
                    "reservation": None if last["state"] is None else last["state"]["reservation"],
                },
                sort_keys=True,
            )
        )
        return last

    def assert_unchanged_recovery(
        self,
        event: str,
        *,
        candidates: list[Candidate] | None = None,
        complete: bool = True,
        lease: str = FENCE,
        identity: Identity = IDENTITY,
    ) -> None:
        before = self._snapshot()
        result = self.run(
            "recover", candidates=candidates, complete=complete, lease=lease, identity=identity
        )
        assert result["event"] == event
        assert self._snapshot() == before
        if event in ("UNRESOLVED", "VERIFIED"):
            assert before[0] is not None
            assert result["state"] == json.loads(before[0])
        elif event in ("ABSENT", "REJECTED"):
            assert result["state"] is None


def tuple_snapshot(journal: Path, effect: Path) -> tuple[bytes | None, bytes | None]:
    return (
        journal.read_bytes() if journal.exists() else None,
        effect.read_bytes() if effect.exists() else None,
    )


@pytest.fixture
def supervisor(tmp_path: Path) -> Supervisor:
    global CASE_COUNT
    parent = tmp_path.resolve().parent
    if (
        APPROVED_ROOT.resolve() != APPROVED_ROOT
        or tmp_path.resolve() != tmp_path
        or parent.parent != APPROVED_ROOT
        or not parent.name.startswith("pytest-")
    ):
        pytest.skip("M3-008 requires its admitted fresh workspace-local --basetemp")
    CASE_COUNT += 1
    assert CASE_COUNT <= 12
    return Supervisor(tmp_path)


def test_crash_before_intent_commit_ignores_pending(supervisor: Supervisor) -> None:
    supervisor.run("create", stop="BEFORE_INTENT")
    before = supervisor.pending.read_bytes()
    supervisor.assert_unchanged_recovery("ABSENT")
    assert not supervisor.journal.exists() and not supervisor.effect.exists()
    assert supervisor.pending.read_bytes() == before


def test_crash_after_intent_before_create_retains_reservation(supervisor: Supervisor) -> None:
    supervisor.run("create", stop="COMMITTED_INTENT")
    assert not supervisor.effect.exists()
    assert supervisor.journal.read_bytes() == supervisor.commits[1]
    supervisor.assert_unchanged_recovery("UNRESOLVED")


def test_crash_after_effect_then_unique_recovery_persists_exact_pin(
    supervisor: Supervisor,
) -> None:
    supervisor.run("create", stop="EFFECT")
    effect = supervisor.effect.read_bytes()
    assert supervisor.journal.read_bytes() == supervisor.commits[1]
    supervisor.pinned.write_bytes(DATA)
    assert supervisor.run("recover", candidates=[supervisor.candidate()]) == {
        "event": "VERIFIED",
        "state": supervisor.expected(GENERATION),
    }
    assert supervisor.journal.read_bytes() == supervisor.commits[2]
    supervisor.assert_unchanged_recovery("VERIFIED", candidates=[supervisor.candidate()])
    assert supervisor.effect.read_bytes() == effect


@pytest.mark.parametrize("proof", ["empty", "incomplete", "multiple", "mismatched"])
def test_ambiguous_effect_keeps_reservation(supervisor: Supervisor, proof: str) -> None:
    supervisor.run("create", stop="EFFECT")
    supervisor.pinned.write_bytes(DATA)
    match = supervisor.candidate()
    foreign = match.copy()
    foreign["marker"] = "foreign"
    candidates = {
        "empty": [],
        "incomplete": [match],
        "multiple": [match, supervisor.candidate("7")],
        "mismatched": [foreign],
    }[proof]
    supervisor.assert_unchanged_recovery(
        "UNRESOLVED", candidates=candidates, complete=proof != "incomplete"
    )
    if proof == "mismatched":
        expired = match.copy()
        expired["retain_until"] = 129
        supervisor.assert_unchanged_recovery("UNRESOLVED", candidates=[expired])
        supervisor.pinned.write_bytes(b"!" + DATA[1:])
        supervisor.assert_unchanged_recovery("UNRESOLVED", candidates=[match])


def test_restart_preserves_committed_pin_and_rejects_rebinding(supervisor: Supervisor) -> None:
    supervisor.run("create", stop="COMMITTED_PIN")
    assert supervisor.journal.read_bytes() == supervisor.commits[2]
    supervisor.pinned.write_bytes(DATA)
    supervisor.assert_unchanged_recovery("UNRESOLVED", candidates=[supervisor.candidate("7")])
    supervisor.assert_unchanged_recovery("VERIFIED", candidates=[supervisor.candidate()])


@pytest.mark.parametrize("fault", ["rollback", "stale-fence", "wrong-journal", "corruption"])
def test_restart_rejects_bad_state_or_lease(supervisor: Supervisor, fault: str) -> None:
    supervisor.run("create", stop="COMMITTED_PIN")
    identity = IDENTITY.copy()
    lease = FENCE
    if fault == "rollback":
        assert supervisor.minimum_revision == 2
        supervisor.journal.write_bytes(supervisor.commits[1])
    elif fault == "stale-fence":
        lease = "fence-1"
    elif fault == "wrong-journal":
        identity["journal"] = "foreign-journal"
    else:
        supervisor.journal.write_bytes(b"{")
    supervisor.pinned.write_bytes(DATA)
    supervisor.assert_unchanged_recovery(
        "REJECTED", candidates=[supervisor.candidate()], lease=lease, identity=identity
    )
