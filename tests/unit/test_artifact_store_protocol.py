from collections.abc import Callable

import pytest
from test_artifact_store_platform import EVIDENCE, TARGET

from ai_lifecycle.infrastructure._artifact_store_offline import _run_offline_sequence


def test_eligible_sequence_calls_each_step_in_order_and_returns_no_evidence() -> None:
    calls: list[str] = []

    def recheck() -> None:
        calls.append("retained-root-recheck")

    def marker() -> None:
        calls.append("next-step-marker")

    run: Callable[..., object] = _run_offline_sequence
    result = run(TARGET, EVIDENCE, recheck_retained_root=recheck, mark_next_step=marker)
    assert calls == ["retained-root-recheck", "next-step-marker"]
    assert result is None


def assert_fault_stops_sequence(failure: type[BaseException], fault_at: str) -> None:
    calls: list[str] = []
    error = failure("synthetic fault after operation start")

    def recheck() -> None:
        calls.append("retained-root-recheck")
        if fault_at == "retained-root-recheck":
            raise error

    def marker() -> None:
        calls.append("next-step-marker")
        if fault_at == "next-step-marker":
            raise error

    with pytest.raises(failure) as caught:
        _run_offline_sequence(
            TARGET, EVIDENCE, recheck_retained_root=recheck, mark_next_step=marker
        )

    assert caught.value is error
    expected = ["retained-root-recheck"]
    if fault_at == "next-step-marker":
        expected.append("next-step-marker")
    assert calls == expected


def test_fault_propagates_and_stops_without_retry() -> None:
    for failure in (RuntimeError, InterruptedError, KeyboardInterrupt):
        for fault_at in ("retained-root-recheck", "next-step-marker"):
            assert_fault_stops_sequence(failure, fault_at)
