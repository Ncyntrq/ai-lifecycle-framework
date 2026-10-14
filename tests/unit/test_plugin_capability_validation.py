import pytest

from ai_lifecycle.domain_contract import (
    DomainPlugin,
    PluginCapability,
    PluginMetadata,
)
from ai_lifecycle.plugin_management.capability_validation import (
    validate_declared_capabilities,
)
from ai_lifecycle.plugin_management.errors import (
    MissingCapabilityImplementationError,
)
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader


class BrokenTrainingPlugin:
    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            plugin_id="broken-training",
            name="Broken Training Plugin",
            version="1.0.0",
            domain_type="test",
            capabilities=frozenset(
                {
                    PluginCapability.TRAINING,
                }
            ),
        )


def test_fake_plugin_loads_and_declared_capabilities_are_implemented() -> None:
    loader = LocalPythonPluginLoader()

    loaded = loader.load("python://ai_lifecycle_plugins.fake_demo:plugin")

    assert isinstance(loaded, DomainPlugin)

    validate_declared_capabilities(
        loaded,
        loaded.metadata.capabilities,
    )

    assert loaded.metadata.plugin_id == "fake-demo"
    assert loaded.metadata.version == "1.0.0"


def test_declared_but_missing_capability_is_rejected() -> None:
    plugin = BrokenTrainingPlugin()

    with pytest.raises(MissingCapabilityImplementationError):
        validate_declared_capabilities(
            plugin,
            plugin.metadata.capabilities,
        )
