import uuid
from pathlib import Path

from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    DomainPlugin,
    PluginCapability,
    PreprocessingCapability,
    PreprocessingInput,
)
from ai_lifecycle.infrastructure import LocalArtifactStore
from ai_lifecycle.plugin_management.capability_validation import (
    validate_declared_capabilities,
)
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader

LOCAL_PREPROCESSING_DEMO_REF = "python://ai_lifecycle_plugins.preprocessing_demo:plugin"


def test_local_preprocessing_demo_satisfies_contract_and_publishes_real_bytes(
    tmp_path: Path,
) -> None:
    plugin = LocalPythonPluginLoader().load(LOCAL_PREPROCESSING_DEMO_REF)
    assert isinstance(plugin, DomainPlugin)
    metadata = plugin.metadata

    assert metadata.plugin_id == "local-preprocessing-demo"
    assert metadata.version == "1.0.0"
    validate_declared_capabilities(plugin, metadata.capabilities)
    assert PluginCapability.PREPROCESSING in metadata.capabilities
    assert isinstance(plugin, PreprocessingCapability)

    store = LocalArtifactStore(tmp_path / "artifacts")
    workflow_id = uuid.uuid4()
    operation_id = uuid.uuid4()
    target = store.allocate_preprocessing_staging(workflow_id, operation_id)

    output = plugin.preprocess(
        PreprocessingInput(
            source_data_ref=ArtifactDescriptor(artifact_ref="local://datasets/ds/v1/manifest.json"),
            preprocessing_config={"resize": [64, 64]},
            execution_context={"output_target": target.to_execution_context_target()},
        )
    )

    assert target.local_path.is_file()
    assert not target.local_path.with_name("output.bin.part").exists()
    assert output.prepared_data_ref.artifact_ref == target.artifact_ref
    assert output.applied_config == {"resize": [64, 64]}

    published = store.publish_prepared_artifact(target, output.prepared_data_ref)
    assert store.exists(published.artifact_ref) is True
    assert store.verify(published.artifact_ref, published.artifact_hash) is True
