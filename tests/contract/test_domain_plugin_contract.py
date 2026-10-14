import pytest

from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    DomainPlugin,
    EvaluationCapability,
    EvaluationInput,
    EvaluationOutput,
    PluginCapability,
    PluginMetadata,
    PreprocessingCapability,
    PreprocessingInput,
    PreprocessingOutput,
    QualityGatePolicyProvider,
    QualityGatePolicySpec,
    TrainingCapability,
    TrainingInput,
    TrainingOutput,
    ValidationCapability,
    ValidationInput,
    ValidationOutput,
)
from ai_lifecycle.plugin_management.capability_validation import (
    validate_declared_capabilities,
)
from ai_lifecycle.plugin_management.loader import LocalPythonPluginLoader

FAKE_DEMO_REF = "python://ai_lifecycle_plugins.fake_demo:plugin"
VALIDATION_ONLY_REF = "python://ai_lifecycle_plugins.validation_only_demo:plugin"

PLUGIN_REFERENCES = (
    FAKE_DEMO_REF,
    VALIDATION_ONLY_REF,
)

DECLARED_CAPABILITY_CASES = (
    (FAKE_DEMO_REF, PluginCapability.VALIDATION),
    (FAKE_DEMO_REF, PluginCapability.PREPROCESSING),
    (FAKE_DEMO_REF, PluginCapability.TRAINING),
    (FAKE_DEMO_REF, PluginCapability.EVALUATION),
    (FAKE_DEMO_REF, PluginCapability.QUALITY_GATE_POLICY),
    (VALIDATION_ONLY_REF, PluginCapability.VALIDATION),
)


def make_artifact(artifact_ref: str) -> ArtifactDescriptor:
    return ArtifactDescriptor(
        artifact_ref=artifact_ref,
        artifact_hash="sha256:" + "a" * 64,
        metadata={
            "contract_test": True,
        },
    )


@pytest.mark.parametrize(
    "artifact_ref",
    PLUGIN_REFERENCES,
)
def test_plugin_metadata_and_declared_capabilities_are_valid(
    artifact_ref: str,
) -> None:
    plugin = LocalPythonPluginLoader().load(artifact_ref)

    assert isinstance(plugin, DomainPlugin)

    metadata = plugin.metadata

    assert isinstance(metadata, PluginMetadata)
    assert metadata.plugin_id
    assert metadata.name
    assert metadata.version
    assert metadata.domain_type
    assert metadata.capabilities

    validate_declared_capabilities(
        plugin,
        metadata.capabilities,
    )


@pytest.mark.parametrize(
    ("artifact_ref", "capability"),
    DECLARED_CAPABILITY_CASES,
)
def test_declared_capability_satisfies_domain_contract(
    artifact_ref: str,
    capability: PluginCapability,
) -> None:
    plugin = LocalPythonPluginLoader().load(artifact_ref)

    if capability is PluginCapability.VALIDATION:
        assert isinstance(plugin, ValidationCapability)

        validation_output = plugin.validate(
            ValidationInput(
                dataset_ref=make_artifact("fake://dataset"),
            )
        )

        assert isinstance(validation_output, ValidationOutput)
        return

    if capability is PluginCapability.PREPROCESSING:
        assert isinstance(plugin, PreprocessingCapability)

        preprocessing_output = plugin.preprocess(
            PreprocessingInput(
                source_data_ref=make_artifact("fake://source-data"),
            )
        )

        assert isinstance(preprocessing_output, PreprocessingOutput)
        assert isinstance(
            preprocessing_output.prepared_data_ref,
            ArtifactDescriptor,
        )
        return

    if capability is PluginCapability.TRAINING:
        assert isinstance(plugin, TrainingCapability)

        training_output = plugin.train(
            TrainingInput(
                dataset_ref=make_artifact("fake://training-data"),
            )
        )

        assert isinstance(training_output, TrainingOutput)
        assert isinstance(
            training_output.produced_model_artifact,
            ArtifactDescriptor,
        )
        return

    if capability is PluginCapability.EVALUATION:
        assert isinstance(plugin, EvaluationCapability)

        evaluation_output = plugin.evaluate(
            EvaluationInput(
                model_ref=make_artifact("fake://model"),
                evaluation_data_ref=make_artifact("fake://evaluation-data"),
            )
        )

        assert isinstance(evaluation_output, EvaluationOutput)
        assert evaluation_output.metrics
        return

    if capability is PluginCapability.QUALITY_GATE_POLICY:
        assert isinstance(plugin, QualityGatePolicyProvider)

        policy = plugin.get_policy()

        assert isinstance(policy, QualityGatePolicySpec)
        assert policy.policy_id
        assert policy.version
        assert policy.conditions
        return

    raise AssertionError(f"Unhandled capability in contract test: {capability.value}")
