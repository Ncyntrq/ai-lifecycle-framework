"""Root pytest configuration: register custom markers and auto-tag test lanes.

Registers `product`, `governance`, `slow`, and `deferred` via pytest_configure()
so `-m product -W error` executes warning-free independently of pyproject.toml
and without touching any protected governance or deferred test files.
Placed at repository root to avoid mypy duplicate-module collision with
`tests/integration/conftest.py` while `W2-E3` (`pyproject.toml`) is deferred.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_TESTS_DIR = str(Path(__file__).resolve().parent / "tests")
if _TESTS_DIR not in sys.path:
    sys.path.insert(0, _TESTS_DIR)

GOVERNANCE_MODULES: frozenset[str] = frozenset(
    {
        "test_agent_state.py",
        "test_review_snapshot.py",
        "test_exact_candidate.py",
        "test_git_whitespace.py",
        "test_commit_a_admission.py",
        "test_git_recording_retention.py",
        "test_evidence_package.py",
        "test_ep002_evidence_package.py",
        "test_orchestrate_evidence.py",
        "test_wp_pub_evidence_package.py",
    }
)

SLOW_GOVERNANCE_MODULES: frozenset[str] = frozenset(
    {
        "test_agent_state.py",
        "test_exact_candidate.py",
        "test_git_whitespace.py",
        "test_commit_a_admission.py",
        "test_git_recording_retention.py",
        "test_evidence_package.py",
        "test_ep002_evidence_package.py",
        "test_orchestrate_evidence.py",
        "test_wp_pub_evidence_package.py",
    }
)

DEFERRED_MODULES: frozenset[str] = frozenset(
    {
        "test_cloud_artifact_restart_fixture.py",
        "test_artifact_store_gcs_offline.py",
        "test_artifact_store_gcs_transport.py",
        "test_cloud_artifact_references.py",
    }
)


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers", "product: Fast P0 product unit, contract, and architecture tests."
    )
    config.addinivalue_line(
        "markers", "governance: Historical governance, git, and retention subprocess tests."
    )
    config.addinivalue_line("markers", "slow: Multi-minute subprocess or live-DB suites.")
    config.addinivalue_line("markers", "deferred: Deferred M3-008/M3-010 cloud/GCS suites.")


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        item_path = Path(str(item.path))
        filename = item_path.name
        parts = item_path.parts

        if filename in GOVERNANCE_MODULES:
            item.add_marker(pytest.mark.governance)
            if filename in SLOW_GOVERNANCE_MODULES:
                item.add_marker(pytest.mark.slow)
            continue

        if filename in DEFERRED_MODULES:
            item.add_marker(pytest.mark.deferred)
            continue

        if "integration" in parts or "e2e" in parts:
            item.add_marker(pytest.mark.slow)
            continue

        if any(folder in parts for folder in ("unit", "contract", "architecture")):
            item.add_marker(pytest.mark.product)
