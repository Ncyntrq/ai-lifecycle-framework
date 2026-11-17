"""Fault and admission tests for the private GCS decision model."""

import os
import runpy
import socket
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from threading import Event
from uuid import UUID

import pytest

from ai_lifecycle.common.artifact_reference import (
    CloudArtifactReference,
    QualifiedCloudArtifactTarget,
    parse_cloud_artifact_reference,
)
from ai_lifecycle.infrastructure import _artifact_store_gcs_offline as model

WORKFLOW, OPERATION, PUBLICATION, MARKER = (UUID(int=i) for i in range(1, 5))
KEY = f"prepared/{WORKFLOW}/{OPERATION}/{PUBLICATION}/artifact.bin"
TARGET = QualifiedCloudArtifactTarget("gs", "synthetic-bucket")
QUALIFICATION = model._Qualification(TARGET, "profile-r1", 10_000, 30)
LEASE = model._Lease(UUID(int=5), UUID(int=6))
CANDIDATE = model._Candidate(WORKFLOW, OPERATION, PUBLICATION, MARKER, b"sealed")
PIN = parse_cloud_artifact_reference(f"gs://{TARGET.bucket}/{KEY}?generation=9007199254740993")
METADATA = model._Metadata(PIN, MARKER, len(CANDIDATE.data), True, 5_000)
BASE_METER = model._Meter(1, 100, 0, model._Usage())
BASE_CONTROL = model._Control(100, 1, QUALIFICATION, BASE_METER)


class _Fake:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.create_request: model._Create | None = None
        self.on_create: Callable[[], str | None] = lambda: PIN.version
        self.candidates: tuple[model._Metadata, ...] = (METADATA,)
        self.discovery_complete = True
        self.observed = METADATA
        self.readback = model._Readback(PIN, (b"sea", b"led"), True, True)

    def create(self, request: model._Create) -> str | None:
        self.calls.append("create")
        self.create_request = request
        return self.on_create()

    def discover(self, bucket: str, key: str, *, limit: int) -> model._Discovery:
        self.calls.append("discover")
        assert (bucket, key, limit) == (TARGET.bucket, KEY, 2)
        return model._Discovery(self.candidates, self.discovery_complete)

    def metadata(self, pin: CloudArtifactReference) -> model._Metadata:
        self.calls.append("metadata")
        return self.observed

    def read(self, pin: CloudArtifactReference) -> model._Readback:
        self.calls.append("read")
        return self.readback


class _Scenario:
    def __init__(self) -> None:
        self.meter = BASE_METER
        self.control = BASE_CONTROL
        self.journal: model._Journal | None = model._Journal(LEASE)
        self.lease = LEASE
        self.transport = _Fake()

    def clock(self) -> model._Control:
        return self.control

    def publish(self, candidate: model._Candidate = CANDIDATE) -> model._Verified:
        return model._publish(
            candidate, QUALIFICATION, self.journal, self.lease, self.clock, self.transport
        )

    def recover(self, *, authorized: bool = True) -> model._Verified:
        return model._recover(
            OPERATION, self.journal, self.lease, self.clock, self.transport, authorized=authorized
        )

    def use_meter(
        self,
        *,
        storage: int = 0,
        usage: model._Usage = BASE_METER.usage,
        caps: model._Usage = BASE_METER.caps,
        storage_cap: int = BASE_METER.storage_cap,
    ) -> None:
        self.control = replace(
            self.control,
            meter=replace(
                self.meter, storage=storage, usage=usage, caps=caps, storage_cap=storage_cap
            ),
        )


def _timeout() -> str:
    raise TimeoutError("potentially sensitive provider text")


def _conflict() -> str:
    raise model._CreateConflict()


def _fail_unknown() -> str:
    raise RuntimeError("unclassified effect")


def _interrupt_stream() -> Iterable[bytes]:
    yield b"sealed"
    raise TimeoutError("interrupted before EOF")


def test_publish_one_conditional_create_and_full_pin() -> None:
    s = _Scenario()
    digest = sha256(b"sealed").hexdigest()
    candidate = replace(CANDIDATE, claimed_sha256=f"sha256:{digest}")
    assert s.publish(candidate) == model._Verified(PIN, 6, digest)
    assert s.transport.create_request == model._Create(TARGET.bucket, KEY, MARKER, b"sealed", 0)
    assert s.transport.calls == ["create", "metadata", "read"]
    with pytest.raises(model._Rejected):
        s.publish()
    with pytest.raises(model._Rejected):
        s.recover()


@pytest.mark.parametrize(
    "control",
    [
        replace(BASE_CONTROL, qualification=None),
        replace(BASE_CONTROL, qualification=replace(QUALIFICATION, revision="other")),
        replace(BASE_CONTROL, now=QUALIFICATION.expires_at),
        replace(BASE_CONTROL, meter=None),
        replace(BASE_CONTROL, minimum_journal_revision=1),
        replace(BASE_CONTROL, meter=replace(BASE_METER, observed_at=-100_000)),
        replace(BASE_CONTROL, meter=replace(BASE_METER, period=0)),
    ],
)
def test_missing_or_stale_control_prevents_any_call(control: model._Control) -> None:
    s = _Scenario()
    s.control = control
    with pytest.raises(model._Rejected):
        s.publish()
    assert s.transport.calls == []


def test_wrong_claim_lost_journal_and_stale_fence_reject_before_create() -> None:
    s = _Scenario()
    with pytest.raises(model._Rejected):
        s.publish(replace(CANDIDATE, claimed_sha256="sha256:" + "0" * 64))
    s.lease = replace(LEASE, fence=UUID(int=44))
    with pytest.raises(model._Rejected):
        s.publish()
    s.journal = None
    with pytest.raises(model._Rejected):
        s.publish()
    assert s.transport.calls == []


@pytest.mark.parametrize("generation", [None, "", "0", "01", "1&generation=2"])
def test_bad_returned_pin_freezes_without_read(generation: str | None) -> None:
    s = _Scenario()
    s.transport.on_create = lambda: generation
    with pytest.raises(model._Rejected):
        s.publish()
    assert s.transport.calls == ["create"]


@pytest.mark.parametrize(
    "observed",
    [
        replace(METADATA, pin=replace(PIN, version="2")),
        replace(METADATA, pin=replace(PIN, bucket="foreign")),
        replace(METADATA, marker=UUID(int=8)),
        replace(METADATA, size=5),
        replace(METADATA, locked=False),
        replace(METADATA, retain_until=129),
    ],
)
def test_metadata_identity_and_retention_precede_read(observed: model._Metadata) -> None:
    s = _Scenario()
    s.transport.observed = observed
    with pytest.raises(model._Rejected):
        s.publish()
    assert s.transport.calls == ["create", "metadata"]


@pytest.mark.parametrize(
    "readback",
    [
        replace(model._Readback(PIN, (b"sealed",), True, True), raw=False),
        model._Readback(PIN, (b"sealed",), True, False),
        model._Readback(replace(PIN, version="2"), (b"sealed",), True, True),
        model._Readback(PIN, (b"seal",), True, True),
        model._Readback(PIN, (b"sealeD",), True, True),
        model._Readback(PIN, (b"sealed!",), True, True),
    ],
)
def test_wrong_readback_never_returns_verification(readback: model._Readback) -> None:
    s = _Scenario()
    s.transport.readback = readback
    with pytest.raises(model._Rejected):
        s.publish()
    assert s.transport.calls == ["create", "metadata", "read"]


def test_full_bytes_without_eof_do_not_verify_and_known_pin_cannot_change() -> None:
    s = _Scenario()
    s.transport.readback = replace(s.transport.readback, chunks=_interrupt_stream())
    with pytest.raises(model._Rejected):
        s.publish()
    s.transport.candidates = (replace(METADATA, pin=replace(PIN, version="9")),)
    with pytest.raises(model._Rejected, match="cannot replace"):
        s.recover()
    assert s.transport.calls == ["create", "metadata", "read", "discover"]


def test_definitive_conflict_is_terminal() -> None:
    s = _Scenario()
    s.transport.on_create = _conflict
    with pytest.raises(model._Rejected, match="create-only conflict"):
        s.publish()
    with pytest.raises(model._Rejected):
        s.recover()
    assert s.transport.calls == ["create"]


@pytest.mark.parametrize("failure", [_timeout, _fail_unknown])
def test_ambiguous_write_retains_capacity_until_exact_late_discovery(
    failure: Callable[[], str],
) -> None:
    s = _Scenario()
    s.use_meter(storage=4_000_000_000 - 6)
    s.transport.on_create = failure
    with pytest.raises(model._Rejected, match="effect is unresolved"):
        s.publish()
    s.transport.candidates = ()
    with pytest.raises(model._Rejected):
        s.recover(authorized=False)
    with pytest.raises(model._Rejected):
        s.recover()
    another = replace(CANDIDATE, operation=UUID(int=10), publication=UUID(int=11))
    with pytest.raises(model._Rejected, match="storage reservation"):
        s.publish(another)
    s.transport.candidates = (METADATA,)
    assert s.recover().pin == PIN
    assert s.transport.calls == ["create", "discover", "discover", "metadata", "read"]


@pytest.mark.parametrize(
    "candidates", [(METADATA, METADATA), (replace(METADATA, marker=UUID(int=8)),)]
)
def test_recovery_rejects_multiple_or_foreign_versions(
    candidates: tuple[model._Metadata, ...],
) -> None:
    s = _Scenario()
    s.transport.on_create = _timeout
    with pytest.raises(model._Rejected):
        s.publish()
    s.transport.candidates = candidates
    with pytest.raises(model._Rejected):
        s.recover()
    assert s.transport.calls == ["create", "discover"]


def test_incomplete_discovery_never_verifies_a_single_visible_version() -> None:
    s = _Scenario()
    s.transport.on_create = _timeout
    with pytest.raises(model._Rejected):
        s.publish()
    s.transport.discovery_complete = False
    with pytest.raises(model._Rejected):
        s.recover()
    assert s.transport.calls == ["create", "discover"]


@pytest.mark.parametrize(
    "usage",
    [
        model._Usage(class_a=3_600),
        model._Usage(class_b=35_999),
        model._Usage(outbound=72_000_000_000 - 5),
    ],
)
def test_normal_admission_cannot_spend_recovery_reserve(usage: model._Usage) -> None:
    s = _Scenario()
    s.use_meter(usage=usage)
    with pytest.raises(model._Rejected, match="reservation denied"):
        s.publish()
    assert s.transport.calls == []


def test_exact_object_limit_and_oversize() -> None:
    s = _Scenario()
    data = b"a" * 32_000_000
    with pytest.raises(model._Rejected, match="immutable snapshot"):
        s.publish(replace(CANDIDATE, data=data + b"b"))
    assert s.transport.calls == []
    s.transport.observed = replace(METADATA, size=len(data))
    s.transport.readback = replace(s.transport.readback, chunks=(data,))
    assert s.publish(replace(CANDIDATE, data=data)).size == len(data)


def test_overread_is_charged_before_later_admission() -> None:
    s = _Scenario()
    s.use_meter(caps=model._Usage(100, 100, 15))
    s.transport.readback = replace(s.transport.readback, chunks=(b"sealed!!!",))
    with pytest.raises(model._Rejected, match="exceeds its reserved size"):
        s.publish()
    next_candidate = replace(CANDIDATE, operation=UUID(int=10), publication=UUID(int=11))
    with pytest.raises(model._Rejected, match="reservation denied"):
        s.publish(next_candidate)
    assert s.transport.calls == ["create", "metadata", "read"]


def test_lower_verified_caps_and_storage_boundary() -> None:
    s = _Scenario()
    s.use_meter(storage_cap=5)
    with pytest.raises(model._Rejected, match="storage reservation"):
        s.publish()
    s.use_meter(storage_cap=6, caps=model._Usage(10, 10, 10))
    assert s.publish().size == 6


def test_recovery_budget_can_spend_its_reserve_but_cannot_exceed_cap() -> None:
    s = _Scenario()
    s.use_meter(caps=model._Usage(10, 9, 100), usage=model._Usage(class_b=6))
    s.transport.on_create = _timeout
    with pytest.raises(model._Rejected, match="effect is unresolved"):
        s.publish()
    with pytest.raises(model._Rejected, match="reservation denied"):
        s.recover()
    assert s.transport.calls == ["create"]
    s.use_meter(caps=model._Usage(10, 10, 100), usage=model._Usage(class_b=6))
    assert s.recover().pin == PIN


def test_discovery_requires_class_a_budget() -> None:
    s = _Scenario()
    s.transport.on_create = _timeout
    with pytest.raises(model._Rejected):
        s.publish()
    s.use_meter(caps=model._Usage(1, 40_000, 80_000_000_000))
    with pytest.raises(model._Rejected, match="reservation denied"):
        s.recover()
    assert s.transport.calls == ["create"]


def test_meter_drift_stops_in_flight_effects() -> None:
    s = _Scenario()

    def create() -> str:
        s.use_meter(usage=model._Usage(class_b=40_000))
        return PIN.version

    s.transport.on_create = create
    with pytest.raises(model._Rejected, match="capacity exhausted"):
        s.publish()
    assert s.transport.calls == ["create"]


def test_late_meter_and_period_rollover_keep_pending_reservations() -> None:
    s = _Scenario()

    def create() -> str:
        s.control = replace(s.control, period=2, now=102)
        return PIN.version

    s.transport.on_create = create
    with pytest.raises(model._Rejected, match="meter"):
        s.publish()
    another = replace(CANDIDATE, operation=UUID(int=17), publication=UUID(int=18))
    s.control = replace(s.control, meter=replace(s.meter, period=2, observed_at=102, storage_cap=6))
    with pytest.raises(model._Rejected, match="storage reservation"):
        s.publish(another)
    assert s.recover().pin == PIN
    s.control = replace(s.control, meter=replace(s.meter, period=2, observed_at=101))
    with pytest.raises(model._Rejected, match="meter"):
        s.publish(another)
    assert s.transport.calls == ["create", "discover", "metadata", "read"]


def test_new_period_carries_unresolved_request_reservations() -> None:
    s = _Scenario()
    s.transport.on_create = _timeout
    with pytest.raises(model._Rejected):
        s.publish()
    meter = model._Meter(2, 102, 0, model._Usage(), model._Usage(10, 3, 100))
    s.control = model._Control(102, 2, QUALIFICATION, meter)
    with pytest.raises(model._Rejected, match="reservation denied"):
        s.recover()  # 2 carried Class B plus 2 requested exceed the new period cap.
    assert s.transport.calls == ["create"]


def test_retention_checked_at_eof() -> None:
    s = _Scenario()

    def chunks() -> Iterable[bytes]:
        yield b"sealed"
        s.control = replace(s.control, now=METADATA.retain_until - 29)

    s.transport.readback = replace(s.transport.readback, chunks=chunks())
    with pytest.raises(model._Rejected, match="retention"):
        s.publish()


def test_concurrent_admission_and_fence_loss_do_not_acknowledge_stale_writer() -> None:
    s = _Scenario()
    s.use_meter(storage_cap=6)
    entered, release = Event(), Event()
    new_lease = replace(LEASE, fence=UUID(int=25))

    def create() -> str:
        entered.set()
        assert release.wait(timeout=5)
        return PIN.version

    s.transport.on_create = create
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(s.publish)
        try:
            assert entered.wait(timeout=5)
            with pytest.raises(model._Rejected, match="reserved attempt"):
                s.publish()
            another = replace(CANDIDATE, operation=UUID(int=26), publication=UUID(int=27))
            with pytest.raises(model._Rejected, match="storage reservation"):
                s.publish(another)
            assert s.journal is not None
            s.journal.refence(new_lease)
            with pytest.raises(model._Rejected):
                s.journal.refence(LEASE)
        finally:
            release.set()
        with pytest.raises(model._Rejected, match="journal fence"):
            pending.result(timeout=5)
    assert s.transport.calls == ["create"]
    s.lease = new_lease
    assert s.recover().pin == PIN


def test_import_remains_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("Synthetic model attempted network or credential discovery")

    path = model.__file__
    assert path is not None
    with monkeypatch.context() as guard:
        guard.setattr(socket, "socket", forbidden)
        guard.setattr(socket, "create_connection", forbidden)
        guard.setattr(socket, "getaddrinfo", forbidden)
        guard.setattr(os, "getenv", forbidden)
        guard.setattr(Path, "home", forbidden)
        assert "_publish" in runpy.run_path(path)
