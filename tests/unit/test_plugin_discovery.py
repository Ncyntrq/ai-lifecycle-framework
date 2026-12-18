"""Unit and API tests for dynamic local plugin discovery & inspection."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

from _asgi_client import AsgiTestClient
from ai_lifecycle.api.dependencies import (
    get_plugin_discovery_service,
    get_plugin_query_service,
)
from ai_lifecycle.api.main import create_app
from ai_lifecycle.common.authorization import Role
from ai_lifecycle.domain_contract import PluginCapability, PluginMetadata
from ai_lifecycle.plugin_management.discovery import (
    AvailablePluginDescriptor,
    PluginDiscoveryService,
)
from ai_lifecycle.plugin_management.models import PluginStatus, PluginValidationStatus
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot


class _DummyPlugin:
    def __init__(self, metadata: PluginMetadata) -> None:
        self._metadata = metadata

    @property
    def metadata(self) -> PluginMetadata:
        return self._metadata


def test_discover_available_filters_demo_and_marks_registered() -> None:
    prod_meta = PluginMetadata(
        plugin_id="cv-prod",
        version="1.0.0",
        name="CV Production",
        domain_type="computer-vision",
        capabilities=frozenset({PluginCapability.TRAINING, PluginCapability.VALIDATION}),
    )
    demo_meta = PluginMetadata(
        plugin_id="cv-demo",
        version="0.1.0",
        name="CV Demo",
        domain_type="test-local",
        capabilities=frozenset({PluginCapability.VALIDATION}),
    )

    loader = MagicMock()
    loader.load.side_effect = lambda ref: (
        _DummyPlugin(prod_meta) if "cv_prod" in ref else _DummyPlugin(demo_meta)
    )
    hasher = MagicMock()
    hasher.hash_reference.side_effect = lambda ref: "a" * 64 if "cv_prod" in ref else "b" * 64

    service = PluginDiscoveryService(loader=loader, artifact_hasher=hasher)
    service._candidate_references = lambda: [  # type: ignore[method-assign]
        "python://ai_lifecycle_plugins.cv_prod:plugin",
        "python://ai_lifecycle_plugins.cv_demo:plugin",
    ]

    without_demo = service.discover_available(
        include_demo=False,
        registered_pairs={("cv-prod", "1.0.0")},
    )
    assert len(without_demo) == 1
    assert without_demo[0].plugin_id == "cv-prod"
    assert without_demo[0].is_demo is False
    assert without_demo[0].already_registered is True
    assert without_demo[0].capabilities == (
        PluginCapability.TRAINING,
        PluginCapability.VALIDATION,
    )

    with_demo = service.discover_available(include_demo=True)
    assert [d.plugin_id for d in with_demo] == ["cv-demo", "cv-prod"]
    assert with_demo[0].is_demo is True


def test_discover_available_real_installed_plugins() -> None:
    service = PluginDiscoveryService()
    found = service.discover_available(include_demo=True)
    assert len(found) >= 1
    for item in found:
        assert item.plugin_id
        assert item.artifact_ref.startswith("python://")
        assert item.artifact_hash.startswith("sha256:")
        assert len(item.artifact_hash) == 71


def test_plugins_available_and_inspect_routes_enforce_admin_role() -> None:
    app = create_app()
    discovery = MagicMock(spec=PluginDiscoveryService)
    descriptor = AvailablePluginDescriptor(
        plugin_id="cv-prod",
        version="1.0.0",
        name="CV Production",
        domain_type="computer-vision",
        capabilities=(PluginCapability.TRAINING,),
        artifact_ref="python://ai_lifecycle_plugins.cv_prod:plugin",
        artifact_hash="c" * 64,
        is_demo=False,
        already_registered=True,
    )
    discovery.discover_available.return_value = (descriptor,)
    discovery.inspect_reference.return_value = descriptor

    query_service = MagicMock()
    query_service.list_registrations.return_value = [
        PluginRegistrationSnapshot(
            id=uuid.uuid4(),
            plugin_id="cv-prod",
            version="1.0.0",
            name="CV Production",
            domain_type="computer-vision",
            capabilities=frozenset({PluginCapability.TRAINING}),
            artifact_ref="python://ai_lifecycle_plugins.cv_prod:plugin",
            artifact_hash="c" * 64,
            registration_metadata={},
            validation_status=PluginValidationStatus.VALID,
            status=PluginStatus.ACTIVE,
            registered_at=datetime.now(UTC),
            registered_by=uuid.uuid4(),
        )
    ]

    app.dependency_overrides[get_plugin_discovery_service] = lambda: discovery
    app.dependency_overrides[get_plugin_query_service] = lambda: query_service

    client = AsgiTestClient(app)
    non_admin_headers = {"X-Actor-Id": str(uuid.uuid4()), "X-Actor-Roles": Role.ML_ENGINEER.value}
    admin_headers = {"X-Actor-Id": str(uuid.uuid4()), "X-Actor-Roles": Role.ADMIN.value}

    forbidden = client.get("/plugins/available", headers=non_admin_headers)
    assert forbidden.status_code == 403

    available = client.get("/plugins/available?include_demo=false", headers=admin_headers)
    assert available.status_code == 200
    assert available.json()[0]["plugin_id"] == "cv-prod"
    assert available.json()[0]["already_registered"] is True

    forbidden_inspect = client.post(
        "/plugins/inspect",
        json_data={"artifact_ref": descriptor.artifact_ref},
        headers=non_admin_headers,
    )
    assert forbidden_inspect.status_code == 403

    inspected = client.post(
        "/plugins/inspect",
        json_data={"artifact_ref": descriptor.artifact_ref},
        headers=admin_headers,
    )
    assert inspected.status_code == 200
    assert inspected.json()["artifact_hash"] == "c" * 64
