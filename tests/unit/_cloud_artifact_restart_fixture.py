"""Standalone, test-only worker for the M3-008 process-crash fixture."""

import json
import os
import re
import sys
from hashlib import sha256
from pathlib import Path
from typing import TypedDict, cast

COMMITTED = Path("journal.json")
PENDING = Path("journal.pending")
EFFECT = Path("effect.json")
SEALED = Path("sealed.bin")
PINNED = Path("pinned.bin")
MAX_DATA = 4_096
MAX_FILES = 16
MAX_BYTES = 256 * 1_024


class Identity(TypedDict):
    journal: str
    operation: str
    attempt: str
    target: str
    qualification: str
    key: str
    marker: str


class State(Identity):
    schema: int
    revision: int
    fence: str
    size: int
    sha256: str
    reservation: int
    phase: str
    generation: str | None


class Candidate(TypedDict):
    attempt: str
    target: str
    qualification: str
    key: str
    marker: str
    generation: str
    size: int
    locked: bool
    retain_until: int


class Control(TypedDict):
    identity: Identity
    minimum_revision: int
    fence: str
    lease: str
    now: int
    minimum_retention: int
    complete: bool
    candidates: list[Candidate]


class Rejected(ValueError):
    """Fixture state cannot be trusted."""


def _emit(event: str, state: State | None = None) -> None:
    print(json.dumps({"event": event, "state": state}, sort_keys=True), flush=True)


def _barrier(event: str, state: State | None = None) -> str:
    _emit(event, state)
    command = sys.stdin.readline(256)
    if not command.endswith("\n"):
        raise Rejected("Missing supervisor continuation")
    return command.removesuffix("\n")


def _continue(event: str, state: State) -> None:
    if _barrier(event, state) != "continue":
        raise Rejected("Unexpected supervisor continuation")


def _write_exclusive(path: Path, content: bytes) -> None:
    files = list(Path.cwd().iterdir())
    if len(files) >= MAX_FILES or sum(p.stat().st_size for p in files) + len(content) > MAX_BYTES:
        raise Rejected("Fixture disk limit exceeded")
    with path.open("xb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def _encode(data: object) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode("ascii")


def _commit(state: State, *, initial: bool = False) -> None:
    _write_exclusive(PENDING, _encode(state))
    if initial:
        _continue("BEFORE_INTENT", state)
    os.replace(PENDING, COMMITTED)
    _continue("COMMITTED_INTENT" if initial else "COMMITTED_PIN", state)


def _digest(path: Path) -> tuple[int, str]:
    digest = sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1_024), b""):
            size += len(chunk)
            if size > MAX_DATA:
                raise Rejected("Fixture artifact size limit exceeded")
            digest.update(chunk)
    return size, digest.hexdigest()


def _intent(control: Control) -> State:
    size, digest = _digest(SEALED)
    return State(
        **control["identity"],
        schema=1,
        revision=1,
        fence=control["fence"],
        size=size,
        sha256=digest,
        reservation=size,
        phase="armed",
        generation=None,
    )


def _pin(state: State, generation: str) -> State:
    if re.fullmatch(r"[1-9][0-9]*", generation) is None:
        raise Rejected("Invalid generation")
    pinned = state.copy()
    pinned["revision"] = 2
    pinned["phase"] = "pinned"
    pinned["generation"] = generation
    return pinned


def _effect(state: State) -> dict[str, object]:
    return {
        "attempt": state["attempt"],
        "target": state["target"],
        "qualification": state["qualification"],
        "key": state["key"],
        "marker": state["marker"],
        "size": state["size"],
        "sha256": state["sha256"],
    }


def _create(control: Control) -> None:
    if COMMITTED.exists() or EFFECT.exists() or control["minimum_revision"] != 0:
        raise Rejected("Existing attempt")
    intent = _intent(control)
    _commit(intent, initial=True)
    _write_exclusive(EFFECT, _encode(_effect(intent)))
    generation = _barrier("EFFECT", intent)
    state = _pin(intent, generation)
    _commit(state)
    _emit("DONE", state)


def _read_state(control: Control) -> State | None:
    if not COMMITTED.exists():
        if control["minimum_revision"] != 0:
            raise Rejected("Missing committed journal")
        return None
    with COMMITTED.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise Rejected("Oversize journal")
    observed: object = json.loads(raw)
    if not isinstance(observed, dict):
        raise Rejected("Invalid journal shape")
    intent = _intent(control)
    generation: object = observed.get("generation")
    if generation is not None and not isinstance(generation, str):
        raise Rejected("Invalid journal generation")
    expected = intent if generation is None else _pin(intent, generation)
    if raw != _encode(expected) or expected["revision"] < control["minimum_revision"]:
        raise Rejected("Invalid or rolled-back committed state")
    return expected


def _matching_generation(state: State, control: Control) -> str | None:
    candidates = control["candidates"]
    if control["complete"] is not True or len(candidates) != 1:
        return None
    candidate = candidates[0]
    generation = candidate["generation"]
    if (
        re.fullmatch(r"[1-9][0-9]*", generation) is None
        or state["generation"] not in (None, generation)
        or candidate["attempt"] != state["attempt"]
        or candidate["target"] != state["target"]
        or candidate["qualification"] != state["qualification"]
        or candidate["key"] != state["key"]
        or candidate["marker"] != state["marker"]
        or candidate["size"] != state["size"]
        or candidate["locked"] is not True
        or candidate["retain_until"] < control["now"] + control["minimum_retention"]
        or not EFFECT.is_file()
        or EFFECT.read_bytes() != _encode(_effect(state))
        or not PINNED.is_file()
        or _digest(PINNED) != (state["size"], state["sha256"])
    ):
        return None
    return generation


def _recover(control: Control) -> None:
    state = _read_state(control)
    if state is None:
        _emit("ABSENT")
        return
    generation = _matching_generation(state, control)
    if generation is None:
        _emit("UNRESOLVED", state)
        return
    if state["generation"] is None:
        state = _pin(state, generation)
        _commit(state)
    _emit("VERIFIED", state)


def main() -> int:
    try:
        control = cast(Control, json.loads(sys.argv[2]))
        if control["lease"] != control["fence"]:
            raise Rejected("Stale supervisor lease")
        if sys.argv[1] == "create":
            _create(control)
        elif sys.argv[1] == "recover":
            _recover(control)
        else:
            raise Rejected("Unknown fixture mode")
    except (OSError, ValueError, KeyError, TypeError):
        _emit("REJECTED")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
