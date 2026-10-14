import pytest

from ai_lifecycle.plugin_management.errors import (
    InvalidPluginArtifactReferenceError,
)
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader


def test_parse_controlled_plugin_reference() -> None:
    loader = LocalPythonPluginLoader()

    reference = loader.parse_reference("python://ai_lifecycle_plugins.primary_demo:plugin")

    assert reference.module_name == "ai_lifecycle_plugins.primary_demo"
    assert reference.attribute_name == "plugin"


@pytest.mark.parametrize(
    "artifact_ref",
    [
        "os://ai_lifecycle_plugins.primary_demo:plugin",
        "python://os:path",
        "python://subprocess:Popen",
        "python://ai_lifecycle_plugins.primary_demo",
        "python://ai_lifecycle_plugins.primary_demo:",
        "python://:plugin",
        "python://ai_lifecycle_plugins.bad-name:plugin",
        "python://ai_lifecycle_plugins.primary_demo:bad-name",
    ],
)
def test_rejects_uncontrolled_or_malformed_reference(
    artifact_ref: str,
) -> None:
    loader = LocalPythonPluginLoader()

    with pytest.raises(InvalidPluginArtifactReferenceError):
        loader.parse_reference(artifact_ref)
