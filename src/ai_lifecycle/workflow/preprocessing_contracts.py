"""Pure outcomes for future optional source preparation coordination."""

from typing import Self

from pydantic import BaseModel, ConfigDict, StrictBool, model_validator

from ai_lifecycle.common.immutable_json import same_json_value
from ai_lifecycle.dataset.preprocessing_contracts import (
    PreparedDataArtifactSnapshot,
    PreprocessingCompletion,
    PreprocessingOperationSnapshot,
    PreprocessingStatus,
)
from ai_lifecycle.workflow.schemas import LifecycleConfig, WorkflowSnapshot
from ai_lifecycle.workflow.state import WorkflowState

_same_json_value = same_json_value


class PreprocessingExecutionOutcome(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )

    workflow: WorkflowSnapshot
    preprocessing_required: StrictBool
    operation: PreprocessingOperationSnapshot | None
    artifact: PreparedDataArtifactSnapshot | None

    @model_validator(mode="after")
    def require_consistent_outcome(self) -> Self:
        configuration = LifecycleConfig.model_validate(self.workflow.lifecycle_config)
        if self.preprocessing_required != configuration.preprocessing_enabled:
            raise ValueError("Preprocessing requirement must match pinned Workflow configuration")
        if self.operation is not None and (
            self.operation.workflow_id != self.workflow.id
            or self.operation.source_dataset_version_id != self.workflow.source_dataset_version_id
            or self.operation.plugin_registration_id != self.workflow.plugin_registration_id
        ):
            raise ValueError("Outcome must preserve exact Workflow/source/plugin identity")
        if self.operation is not None and not _same_json_value(
            self.operation.preprocessing_config, configuration.preprocessing_config
        ):
            raise ValueError("Operation requested configuration must match pinned Workflow config")
        if not self.preprocessing_required:
            if self.operation is not None or self.artifact is not None:
                raise ValueError("Disabled preprocessing has no preparation evidence")
            if self.workflow.state != WorkflowState.IN_PROGRESS:
                raise ValueError("Disabled preprocessing leaves Workflow IN_PROGRESS")
        elif self.artifact is not None:
            if self.operation is None or self.workflow.state != WorkflowState.IN_PROGRESS:
                raise ValueError("Successful preprocessing leaves Workflow IN_PROGRESS")
            PreprocessingCompletion(operation=self.operation, prepared_data_artifact=self.artifact)
        elif (
            self.workflow.state != WorkflowState.FAILED
            or self.workflow.failure_reason is None
            or self.workflow.failure_reason.stage != "PREPROCESSING"
            or (self.operation is not None and self.operation.status != PreprocessingStatus.FAILED)
        ):
            raise ValueError("Failed preprocessing requires PREPROCESSING failure evidence")
        elif self.operation is not None and self.operation.error_info is not None:
            reason = self.workflow.failure_reason
            if reason is None or (
                reason.code != self.operation.error_info.code
                or reason.message != self.operation.error_info.message
            ):
                raise ValueError("Workflow and operation failure diagnostics must agree")
        return self
