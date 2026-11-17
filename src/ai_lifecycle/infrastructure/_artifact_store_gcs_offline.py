"""Private GCS decision model for scripted, in-process offline tests."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass
from hashlib import sha256
from threading import Lock
from typing import Protocol
from uuid import UUID

from ai_lifecycle.common.artifact_reference import (
    CloudArtifactReference,
    InvalidCloudArtifactReference,
    QualifiedCloudArtifactTarget,
    require_cloud_artifact_reference,
)

_MAX_STORAGE = 4_000_000_000
_MAX_OBJECT = 32_000_000
_MAX_METER_AGE = 86_400


class _Rejected(ValueError):
    """The modeled publication cannot safely proceed."""


class _CreateConflict(Exception):
    """Definitive create-only conflict returned by the fake transport."""


@dataclass(frozen=True, slots=True)
class _Usage:
    class_a: int = 0
    class_b: int = 0
    outbound: int = 0

    def values(self) -> tuple[int, int, int]:
        return self.class_a, self.class_b, self.outbound

    def __add__(self, other: "_Usage") -> "_Usage":
        return _Usage(
            self.class_a + other.class_a,
            self.class_b + other.class_b,
            self.outbound + other.outbound,
        )

    def fits(self, cap: "_Usage", *, routine: bool = False) -> bool:
        return all(
            0 <= value <= (limit * 9 // 10 if routine else limit)
            for value, limit in zip(self.values(), cap.values(), strict=True)
        )


_MAX_USAGE = _Usage(4_000, 40_000, 80_000_000_000)


@dataclass(frozen=True, slots=True)
class _Qualification:
    target: QualifiedCloudArtifactTarget
    revision: str
    expires_at: int
    minimum_retention: int


@dataclass(frozen=True, slots=True)
class _Meter:
    """Usage not already represented by the journal, with proven account limits."""

    period: int
    observed_at: int
    storage: int
    usage: _Usage
    caps: _Usage = _MAX_USAGE
    storage_cap: int = _MAX_STORAGE


@dataclass(frozen=True, slots=True)
class _Control:
    now: int
    period: int
    qualification: _Qualification | None
    meter: _Meter | None
    minimum_journal_revision: int = 0


@dataclass(frozen=True, slots=True)
class _Lease:
    journal: UUID
    fence: UUID


@dataclass(frozen=True, slots=True)
class _Candidate:
    workflow: UUID
    operation: UUID
    publication: UUID
    marker: UUID
    data: bytes
    claimed_sha256: str | None = None


@dataclass(frozen=True, slots=True)
class _Create:
    bucket: str
    key: str
    marker: UUID
    data: bytes
    if_generation_match: int = 0


@dataclass(frozen=True, slots=True)
class _Metadata:
    pin: CloudArtifactReference
    marker: UUID
    size: int
    locked: bool
    retain_until: int


@dataclass(frozen=True, slots=True)
class _Readback:
    pin: CloudArtifactReference
    chunks: Iterable[bytes]
    raw: bool
    uncached: bool


@dataclass(frozen=True, slots=True)
class _Discovery:
    candidates: tuple[_Metadata, ...]
    complete: bool


class _Transport(Protocol):
    def create(self, request: _Create) -> str | None: ...

    def discover(self, bucket: str, key: str, *, limit: int) -> _Discovery: ...

    def metadata(self, pin: CloudArtifactReference) -> _Metadata: ...

    def read(self, pin: CloudArtifactReference) -> _Readback: ...


@dataclass(frozen=True, slots=True)
class _Verified:
    """Synthetic verification evidence for tests, outside Dataset."""

    pin: CloudArtifactReference
    size: int
    sha256: str


@dataclass(slots=True)
class _Attempt:
    candidate: _Candidate
    qualification: _Qualification
    request: _Create
    digest: str
    held: _Usage
    pin: CloudArtifactReference | None = None
    busy: bool = True
    terminal: bool = False


class _Journal:
    """In-memory reservation and attempt model. It supplies no durability evidence."""

    def __init__(self, lease: _Lease) -> None:
        self._lease = lease
        self._fences = {lease.fence}
        self._lock = Lock()
        self._attempts: dict[UUID, _Attempt] = {}
        self._revision = 0
        self._period = -1
        self._now = -1
        self._observation = -1
        self._spent = _Usage()
        self._routine = _Usage()

    def refence(self, lease: _Lease) -> None:
        with self._lock:
            if lease.journal != self._lease.journal or lease.fence in self._fences:
                raise _Rejected("Expected a new fence for the same journal")
            self._lease = lease
            self._fences.add(lease.fence)
            self._revision += 1

    def _check(
        self, lease: _Lease, expected: _Qualification, control: _Control, period: int | None
    ) -> _Meter:
        if (
            self._lease != lease
            or not 0 <= control.minimum_journal_revision <= self._revision
            or control.now < max(0, self._now)
            or control.period < max(0, self._period)
            or control.qualification != expected
            or expected.target.scheme != "gs"
            or not expected.revision
            or expected.expires_at <= control.now
            or expected.minimum_retention < 1
        ):
            raise _Rejected("Missing or stale synthetic qualification or journal fence")
        meter = control.meter
        if (
            meter is None
            or meter.period != control.period
            or not 0 <= control.now - meter.observed_at <= _MAX_METER_AGE
            or meter.observed_at < self._observation
            or not meter.caps.fits(_MAX_USAGE)
            or not 0 <= meter.storage <= meter.storage_cap <= _MAX_STORAGE
            or not meter.usage.fits(meter.caps)
        ):
            raise _Rejected("Missing, stale or out-of-range meter evidence")
        if control.period > self._period:
            self._period = control.period
            self._spent = _Usage()
            for attempt in self._attempts.values():
                if not attempt.terminal:
                    self._spent += attempt.held
            self._routine = self._spent
        self._now = control.now
        self._observation = meter.observed_at
        if period is not None and period != control.period:
            raise _Rejected("Attempt crossed a billing period")
        if not (meter.usage + self._spent).fits(meter.caps):
            raise _Rejected("Monthly modeled capacity exhausted")
        if self._stored() + meter.storage > meter.storage_cap:
            raise _Rejected("Modeled storage capacity exhausted")
        return meter

    def _stored(self) -> int:
        # This model never reclaims reserved storage without reconciliation.
        return sum(len(a.request.data) for a in self._attempts.values())

    def _reserve(self, meter: _Meter, charge: _Usage, *, recovery: bool) -> None:
        total = meter.usage + self._spent + charge
        routine = meter.usage + self._routine + charge
        routine_fits = recovery or routine.fits(meter.caps, routine=True)
        if not total.fits(meter.caps) or not routine_fits:
            raise _Rejected("Modeled request or egress reservation denied")
        self._spent += charge
        if not recovery:
            self._routine += charge

    def arm(self, lease: _Lease, control: _Control, attempt: _Attempt) -> None:
        with self._lock:
            meter = self._check(lease, attempt.qualification, control, None)
            if attempt.candidate.operation in self._attempts:
                raise _Rejected("Operation already has a reserved attempt")
            if self._stored() + meter.storage + len(attempt.request.data) > meter.storage_cap:
                raise _Rejected("Modeled storage reservation denied")
            self._reserve(meter, attempt.held, recovery=False)
            self._attempts[attempt.candidate.operation] = attempt
            self._revision += 1

    def reopen(self, lease: _Lease, control: _Control, operation: UUID) -> _Attempt:
        with self._lock:
            attempt = self._attempts.get(operation)
            if attempt is None or attempt.busy or attempt.terminal:
                raise _Rejected("No recoverable attempt")
            meter = self._check(lease, attempt.qualification, control, None)
            # Discovery is a bounded version listing, followed by metadata and data reads.
            charge = _Usage(1, 2, len(attempt.request.data))
            self._reserve(meter, charge, recovery=True)
            attempt.held += charge
            attempt.busy = True
            self._revision += 1
            return attempt

    def check(
        self,
        lease: _Lease,
        control: _Control,
        attempt: _Attempt,
        period: int,
        *,
        routine: bool,
        finish: bool = False,
        pin: CloudArtifactReference | None = None,
    ) -> None:
        with self._lock:
            meter = self._check(lease, attempt.qualification, control, period)
            if routine and not (meter.usage + self._routine).fits(meter.caps, routine=True):
                raise _Rejected("Routine traffic would consume the recovery reserve")
            if pin is not None:
                if attempt.pin is not None and attempt.pin != pin:
                    raise _Rejected("Recovery cannot replace a known pin")
                attempt.pin = pin
                self._revision += 1
            if finish:
                assert attempt.busy
                attempt.terminal = True
                self._revision += 1

    def charge_overread(self, attempt: _Attempt, excess: int, *, routine: bool) -> None:
        with self._lock:
            charge = _Usage(outbound=excess)
            self._spent += charge
            attempt.held += charge
            if routine:
                self._routine += charge

    def release(self, attempt: _Attempt) -> None:
        with self._lock:
            attempt.busy = False


def _call[T](operation: Callable[[], T]) -> T:
    try:
        return operation()
    except Exception:
        raise _Rejected("Synthetic transport result is unresolved") from None


def _pin(attempt: _Attempt, generation: str | None) -> CloudArtifactReference:
    request, candidate = attempt.request, attempt.candidate
    if not isinstance(generation, str):
        raise _Rejected("Expected the exact pinned GCS version")
    try:
        return require_cloud_artifact_reference(
            f"gs://{request.bucket}/{request.key}?generation={generation}",
            target=attempt.qualification.target,
            workflow_id=candidate.workflow,
            operation_id=candidate.operation,
            publication_id=candidate.publication,
        )
    except InvalidCloudArtifactReference:
        raise _Rejected("Expected the exact pinned GCS version") from None


def _check_metadata(
    attempt: _Attempt, expected: CloudArtifactReference, metadata: _Metadata, now: int
) -> None:
    if (
        metadata.pin != expected
        or metadata.marker != attempt.request.marker
        or type(metadata.size) is not int
        or metadata.size != len(attempt.request.data)
        or metadata.locked is not True
        or type(metadata.retain_until) is not int
        or metadata.retain_until < now + attempt.qualification.minimum_retention
    ):
        raise _Rejected("Synthetic version identity, size or retention does not match")


def _verify(
    attempt: _Attempt,
    pin: CloudArtifactReference,
    transport: _Transport,
    check: Callable[[], _Control],
    charge_overread: Callable[[int], None],
) -> tuple[_Verified, _Metadata]:
    check()
    metadata = _call(lambda: transport.metadata(pin))
    _check_metadata(attempt, pin, metadata, check().now)
    readback = _call(lambda: transport.read(pin))
    if readback.pin != pin or readback.raw is not True or readback.uncached is not True:
        raise _Rejected("Expected an uncached raw read of the exact pinned version")
    digest = sha256()
    size = 0
    chunks = _call(lambda: iter(readback.chunks))
    while True:
        check()
        try:
            chunk = next(chunks)
        except StopIteration:
            break
        except Exception:
            raise _Rejected("Synthetic readback was interrupted") from None
        if not isinstance(chunk, bytes) or not chunk:
            raise _Rejected("Invalid synthetic readback chunk")
        size += len(chunk)
        if size > len(attempt.request.data):
            charge_overread(size - len(attempt.request.data))
            raise _Rejected("Synthetic readback exceeds its reserved size")
        digest.update(chunk)
    _check_metadata(attempt, pin, metadata, check().now)
    if size != metadata.size or digest.hexdigest() != attempt.digest:
        raise _Rejected("Synthetic readback integrity check failed")
    return _Verified(pin, size, attempt.digest), metadata


def _publish(
    candidate: _Candidate,
    qualification: _Qualification,
    journal: _Journal | None,
    lease: _Lease,
    clock: Callable[[], _Control],
    transport: _Transport,
) -> _Verified:
    if (
        journal is None
        or not isinstance(candidate.marker, UUID)
        or not isinstance(candidate.data, bytes)
        or len(candidate.data) > _MAX_OBJECT
    ):
        raise _Rejected("Missing journal or invalid immutable snapshot")
    digest = sha256(candidate.data).hexdigest()
    if candidate.claimed_sha256 is not None and candidate.claimed_sha256 != f"sha256:{digest}":
        raise _Rejected("Claimed SHA-256 does not match the sealed bytes")
    key = (
        f"prepared/{candidate.workflow}/{candidate.operation}/{candidate.publication}/artifact.bin"
    )
    request = _Create(qualification.target.bucket, key, candidate.marker, candidate.data)
    attempt = _Attempt(candidate, qualification, request, digest, _Usage(1, 2, len(candidate.data)))
    _pin(attempt, "1")  # Validate the assigned key before arming or issuing any call.
    start = clock()
    journal.arm(lease, start, attempt)

    def check() -> _Control:
        current = clock()
        journal.check(lease, current, attempt, start.period, routine=True)
        return current

    try:
        check()
        try:
            generation = transport.create(request)
        except _CreateConflict:
            journal.check(
                lease,
                clock(),
                attempt,
                start.period,
                routine=True,
                finish=True,
            )
            raise _Rejected("Synthetic create-only conflict") from None
        except Exception:
            raise _Rejected("Synthetic create effect is unresolved") from None
        pin = _pin(attempt, generation)
        journal.check(lease, clock(), attempt, start.period, routine=True, pin=pin)
        result, metadata = _verify(
            attempt,
            pin,
            transport,
            check,
            lambda excess: journal.charge_overread(attempt, excess, routine=True),
        )
        current = clock()
        _check_metadata(attempt, pin, metadata, current.now)
        journal.check(lease, current, attempt, start.period, routine=True, finish=True)
        return result
    finally:
        journal.release(attempt)


def _recover(
    operation: UUID,
    journal: _Journal | None,
    lease: _Lease,
    clock: Callable[[], _Control],
    transport: _Transport,
    *,
    authorized: bool,
) -> _Verified:
    if journal is None or authorized is not True:
        raise _Rejected("Recovery requires an authorized synthetic journal")
    start = clock()
    attempt = journal.reopen(lease, start, operation)

    def check() -> _Control:
        current = clock()
        journal.check(lease, current, attempt, start.period, routine=False)
        return current

    try:
        check()
        request = attempt.request
        discovery = _call(lambda: transport.discover(request.bucket, request.key, limit=2))
        if discovery.complete is not True or len(discovery.candidates) != 1:
            raise _Rejected("Synthetic create effect is unresolved")
        metadata = discovery.candidates[0]
        pin = _pin(attempt, metadata.pin.version)
        _check_metadata(attempt, pin, metadata, check().now)
        journal.check(lease, clock(), attempt, start.period, routine=False, pin=pin)
        result, metadata = _verify(
            attempt,
            pin,
            transport,
            check,
            lambda excess: journal.charge_overread(attempt, excess, routine=False),
        )
        current = clock()
        _check_metadata(attempt, pin, metadata, current.now)
        journal.check(lease, current, attempt, start.period, routine=False, finish=True)
        return result
    finally:
        journal.release(attempt)
