"""Evaluation-local ORM row projections; zero transaction or external I/O."""

from copy import deepcopy

from ai_lifecycle.domain_contract import ArtifactDescriptor
from ai_lifecycle.evaluation.contracts import (
    EvaluatedCondition,
    EvaluationErrorInfo,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    QualityGateResultSnapshot,
)
from ai_lifecycle.evaluation.models import (
    EvaluationResult,
    EvaluationRun,
    QualityGateResult,
)


def to_evaluation_run_snapshot(run: EvaluationRun) -> EvaluationRunSnapshot:
    return EvaluationRunSnapshot(
        id=run.id,
        workflow_id=run.workflow_id,
        model_version_id=run.model_version_id,
        evaluation_dataset_version_id=run.evaluation_dataset_version_id,
        prepared_data_artifact_id=run.prepared_data_artifact_id,
        plugin_registration_id=run.plugin_registration_id,
        evaluation_config=deepcopy(run.evaluation_config),
        status=run.status,
        started_at=run.started_at,
        completed_at=run.completed_at,
        error_info=EvaluationErrorInfo.model_validate(deepcopy(run.error_info))
        if run.error_info is not None
        else None,
        metadata=deepcopy(run.metadata_),
    )


def to_evaluation_result_snapshot(result: EvaluationResult) -> EvaluationResultSnapshot:
    return EvaluationResultSnapshot(
        id=result.id,
        evaluation_run_id=result.evaluation_run_id,
        metrics=deepcopy(result.metrics),
        summary=result.summary,
        artifact_refs=tuple(
            ArtifactDescriptor.model_validate(deepcopy(item)) for item in result.artifact_refs
        ),
        created_at=result.created_at,
        metadata=deepcopy(result.metadata_),
    )


def to_quality_gate_result_snapshot(result: QualityGateResult) -> QualityGateResultSnapshot:
    return QualityGateResultSnapshot(
        id=result.id,
        evaluation_result_id=result.evaluation_result_id,
        quality_gate_policy_id=result.quality_gate_policy_id,
        decision=result.decision,
        evaluated_conditions=tuple(
            EvaluatedCondition.model_validate(deepcopy(item))
            for item in result.evaluated_conditions
        ),
        created_at=result.created_at,
        metadata=deepcopy(result.metadata_),
    )


__all__ = [
    "EvaluationResultSnapshot",
    "EvaluationRunSnapshot",
    "QualityGateResultSnapshot",
    "to_evaluation_result_snapshot",
    "to_evaluation_run_snapshot",
    "to_quality_gate_result_snapshot",
]
