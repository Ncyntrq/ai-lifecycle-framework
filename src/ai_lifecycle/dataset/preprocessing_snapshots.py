"""Dataset-local row projections, with no query, transaction or artifact I/O.

Malformed persisted evidence raises validation errors; never repair it into success.
Service-level membership/cardinality checks belong to later M2 tasks.
"""

from ai_lifecycle.dataset.models import PreparedDataArtifact, PreprocessingOperation
from ai_lifecycle.dataset.preprocessing_contracts import (
    PreparedDataArtifactSnapshot,
    PreprocessingCompletionEnvelope,
    PreprocessingErrorInfo,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
)


def to_preprocessing_operation_snapshot(
    operation: PreprocessingOperation,
) -> PreprocessingOperationSnapshot:
    completion = (
        PreprocessingCompletionEnvelope.model_validate(operation.metadata_.get("completion"))
        if operation.status == PreprocessingStatus.SUCCEEDED
        else None
    )
    return PreprocessingOperationSnapshot(
        id=operation.id,
        workflow_id=operation.workflow_id,
        source_dataset_version_id=operation.source_dataset_version_id,
        plugin_registration_id=operation.plugin_registration_id,
        preprocessing_config=operation.preprocessing_config,
        status=operation.status,
        started_at=operation.started_at,
        completed_at=operation.completed_at,
        error_info=PreprocessingErrorInfo.model_validate(operation.error_info)
        if operation.error_info is not None
        else None,
        metadata=operation.metadata_,
        preprocessing_summary=completion.preprocessing_summary if completion else None,
        applied_config=completion.applied_config if completion else None,
        output_metadata=completion.output_metadata if completion else None,
    )


def to_prepared_data_artifact_snapshot(
    artifact: PreparedDataArtifact,
) -> PreparedDataArtifactSnapshot:
    return PreparedDataArtifactSnapshot(
        id=artifact.id,
        preprocessing_operation_id=artifact.preprocessing_operation_id,
        artifact_ref=artifact.artifact_ref,
        artifact_hash=artifact.artifact_hash,
        created_at=artifact.created_at,
        metadata=artifact.metadata_,
    )
