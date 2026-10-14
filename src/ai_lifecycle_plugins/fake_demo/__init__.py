from ai_lifecycle.domain_contract import (
    ArtifactDescriptor,
    ComparisonOperator,
    EvaluationInput,
    EvaluationOutput,
    PluginCapability,
    PluginMetadata,
    PreprocessingInput,
    PreprocessingOutput,
    QualityGateCondition,
    QualityGatePolicySpec,
    TrainingInput,
    TrainingOutput,
    ValidationInput,
    ValidationOutput,
)


class FakeDemoPlugin:
    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            plugin_id="fake-demo",
            name="Deterministic Fake Demo Plugin",
            version="1.0.0",
            domain_type="test",
            capabilities=frozenset(
                {
                    PluginCapability.VALIDATION,
                    PluginCapability.PREPROCESSING,
                    PluginCapability.TRAINING,
                    PluginCapability.EVALUATION,
                    PluginCapability.QUALITY_GATE_POLICY,
                }
            ),
        )

    def validate(
        self,
        input: ValidationInput,
    ) -> ValidationOutput:
        return ValidationOutput(
            valid=True,
            violations=(),
            warnings=(),
            summary="Deterministic validation passed.",
            output_metadata={
                "fake": True,
            },
        )

    def preprocess(
        self,
        input: PreprocessingInput,
    ) -> PreprocessingOutput:
        return PreprocessingOutput(
            prepared_data_ref=ArtifactDescriptor(
                artifact_ref="fake://prepared-data",
                artifact_hash="sha256:" + "1" * 64,
                metadata={
                    "source": input.source_data_ref.artifact_ref,
                },
            ),
            preprocessing_summary="Deterministic preprocessing completed.",
            applied_config=dict(input.preprocessing_config),
            output_metadata={
                "fake": True,
            },
        )

    def train(
        self,
        input: TrainingInput,
    ) -> TrainingOutput:
        return TrainingOutput(
            produced_model_artifact=ArtifactDescriptor(
                artifact_ref="fake://model",
                artifact_hash="sha256:" + "2" * 64,
                metadata={
                    "fake": True,
                },
            ),
            training_summary="Deterministic training completed.",
            training_metrics={
                "loss": 0.1,
            },
            output_metadata={
                "fake": True,
            },
        )

    def evaluate(
        self,
        input: EvaluationInput,
    ) -> EvaluationOutput:
        return EvaluationOutput(
            metrics={
                "accuracy": 0.95,
            },
            summary="Deterministic evaluation completed.",
            artifacts=(),
            output_metadata={
                "fake": True,
            },
        )

    def get_policy(self) -> QualityGatePolicySpec:
        return QualityGatePolicySpec(
            policy_id="fake-demo-default",
            version="1.0",
            conditions=(
                QualityGateCondition(
                    metric="accuracy",
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=0.90,
                ),
            ),
        )


plugin = FakeDemoPlugin()
