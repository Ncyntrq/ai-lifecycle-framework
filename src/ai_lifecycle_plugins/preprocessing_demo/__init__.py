"""Deterministic local preprocessing demo plugin implementing Q1/D1 output files."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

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


def _require_output_target(execution_context: Mapping[str, Any]) -> tuple[str, Path]:
    raw_target = execution_context.get("output_target")
    if not isinstance(raw_target, Mapping):
        raise ValueError("Preprocessing execution_context must provide mapping 'output_target'")
    artifact_ref = raw_target.get("artifact_ref")
    local_path = raw_target.get("local_path")
    if not isinstance(artifact_ref, str) or not artifact_ref.strip():
        raise ValueError("Preprocessing output_target requires non-empty 'artifact_ref'")
    if not isinstance(local_path, str) or not local_path.strip():
        raise ValueError("Preprocessing output_target requires non-empty 'local_path'")
    return artifact_ref, Path(local_path)


class LocalPreprocessingDemoPlugin:
    """Deterministic demo plugin writing real bytes to assigned local staging targets."""

    @property
    def metadata(self) -> PluginMetadata:
        return PluginMetadata(
            plugin_id="local-preprocessing-demo",
            name="Deterministic Local Preprocessing Demo Plugin",
            version="1.0.0",
            domain_type="test-local",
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

    def validate(self, input: ValidationInput) -> ValidationOutput:
        return ValidationOutput(
            valid=True,
            violations=(),
            warnings=(),
            summary="Deterministic local validation passed.",
            output_metadata={"plugin_id": self.metadata.plugin_id},
        )

    def preprocess(self, input: PreprocessingInput) -> PreprocessingOutput:
        artifact_ref, target_path = _require_output_target(input.execution_context)
        payload = json.dumps(
            {
                "applied_config": dict(input.preprocessing_config),
                "schema": "local-preprocessing-demo-v1",
                "source_artifact_ref": input.source_data_ref.artifact_ref,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

        target_path.parent.mkdir(parents=True, exist_ok=True)
        part_path = target_path.with_name(target_path.name + ".part")
        with part_path.open("wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(part_path, target_path)

        computed_hash = f"sha256:{hashlib.sha256(payload).hexdigest()}"
        return PreprocessingOutput(
            prepared_data_ref=ArtifactDescriptor(
                artifact_ref=artifact_ref,
                artifact_hash=computed_hash,
                metadata={
                    "byte_length": len(payload),
                    "source_artifact_ref": input.source_data_ref.artifact_ref,
                },
            ),
            preprocessing_summary="Deterministic local source preprocessing completed.",
            applied_config=dict(input.preprocessing_config),
            output_metadata={
                "deterministic": True,
                "format": "json-v1",
            },
        )

    def train(self, input: TrainingInput) -> TrainingOutput:
        return TrainingOutput(
            produced_model_artifact=ArtifactDescriptor(
                artifact_ref="fake://local-preprocessing-demo-model",
                artifact_hash="sha256:" + "3" * 64,
                metadata={"deterministic": True},
            ),
            training_summary="Deterministic local demo training completed.",
            training_metrics={"loss": 0.05},
            output_metadata={"deterministic": True},
        )

    def evaluate(self, input: EvaluationInput) -> EvaluationOutput:
        return EvaluationOutput(
            metrics={"accuracy": 0.96},
            summary="Deterministic local demo evaluation completed.",
            artifacts=(),
            output_metadata={"deterministic": True},
        )

    def get_policy(self) -> QualityGatePolicySpec:
        return QualityGatePolicySpec(
            policy_id="local-preprocessing-demo-default",
            version="1.0",
            conditions=(
                QualityGateCondition(
                    metric="accuracy",
                    operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                    threshold=0.90,
                ),
            ),
        )


plugin = LocalPreprocessingDemoPlugin()
