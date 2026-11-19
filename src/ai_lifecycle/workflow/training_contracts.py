"""Pure stage outcomes for P0 model training and registration coordination."""

from typing import Self

from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

from ai_lifecycle.model_lifecycle.contracts import (
    ModelRegistrationErrorInfo,
    ModelRegistrationFailureCode,
    TrainingErrorInfo,
    TrainingFailureCode,
    TrainingRunStatus,
    published_model_identity,
)
from ai_lifecycle.model_lifecycle.snapshots import ModelVersionSnapshot, TrainingRunSnapshot
from ai_lifecycle.workflow.preprocessing_contracts import _same_json_value
from ai_lifecycle.workflow.schemas import LifecycleConfig, WorkflowSnapshot
from ai_lifecycle.workflow.state import WorkflowState


class TrainingExecutionOutcome(BaseModel):
    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )

    workflow: WorkflowSnapshot
    training_run: TrainingRunSnapshot | None
    model_version: ModelVersionSnapshot | None

    @model_validator(mode="after")
    def require_consistent_outcome(self) -> Self:
        configuration = LifecycleConfig.model_validate(self.workflow.lifecycle_config)
        if self.training_run is not None:
            if (
                self.training_run.workflow_id != self.workflow.id
                or self.training_run.source_dataset_version_id
                != self.workflow.source_dataset_version_id
                or self.training_run.plugin_registration_id != self.workflow.plugin_registration_id
            ):
                raise ValueError("Outcome must preserve exact Workflow/source/plugin identity")
            if not _same_json_value(
                self.training_run.training_config, configuration.training_config
            ):
                raise ValueError("TrainingRun configuration must match pinned Workflow config")
            if (
                self.training_run.prepared_data_artifact_id is not None
            ) != configuration.preprocessing_enabled:
                raise ValueError(
                    "TrainingRun prepared_data_artifact_id presence must match "
                    "pinned preprocessing_enabled setting"
                )

        if self.model_version is not None:
            if (
                self.training_run is None
                or self.training_run.status is not TrainingRunStatus.SUCCEEDED
            ):
                raise ValueError("Registered ModelVersion requires a SUCCEEDED TrainingRun")
            if self.model_version.training_run_id != self.training_run.id:
                raise ValueError("ModelVersion must reference the exact producing TrainingRun")
            ref_workflow_id, ref_run_id, _ = published_model_identity(
                self.model_version.model_artifact_ref
            )
            if ref_workflow_id != self.workflow.id or ref_run_id != self.training_run.id:
                raise ValueError("ModelVersion artifact reference must match Workflow/TrainingRun")
            if (
                self.workflow.state is not WorkflowState.IN_PROGRESS
                or self.workflow.failure_reason is not None
            ):
                raise ValueError("Successful training registration leaves Workflow IN_PROGRESS")
            return self

        if (
            self.training_run is not None
            and self.training_run.status is TrainingRunStatus.SUCCEEDED
        ):
            reason = self.workflow.failure_reason
            if (
                self.workflow.state is not WorkflowState.FAILED
                or reason is None
                or reason.stage != "MODEL_REGISTRATION"
                or not isinstance(reason.code, ModelRegistrationFailureCode)
            ):
                raise ValueError(
                    "SUCCEEDED TrainingRun without ModelVersion requires committed "
                    "MODEL_REGISTRATION failure evidence"
                )
            ModelRegistrationErrorInfo(code=reason.code, message=reason.message)
            return self

        if (
            self.training_run is not None
            and self.training_run.status is not TrainingRunStatus.FAILED
        ):
            raise ValueError("Incomplete TrainingRun cannot appear in a terminal stage outcome")

        reason = self.workflow.failure_reason
        if (
            self.workflow.state is not WorkflowState.FAILED
            or reason is None
            or reason.stage != "TRAINING"
            or not isinstance(reason.code, TrainingFailureCode)
        ):
            raise ValueError("Failed training requires committed TRAINING failure evidence")
        if self.training_run is not None and self.training_run.error_info is not None:
            if (
                reason.code != self.training_run.error_info.code
                or reason.message != self.training_run.error_info.message
            ):
                raise ValueError("Workflow and TrainingRun failure diagnostics must agree")
        return self


class TrainingInvalidConfigurationOutcome(BaseModel):
    """R1 Option 2 committed technical-failure variant for malformed historical config."""

    model_config = ConfigDict(
        frozen=True, extra="forbid", validate_default=True, revalidate_instances="always"
    )

    workflow: WorkflowSnapshot

    @model_validator(mode="after")
    def require_malformed_committed_failure(self) -> Self:
        reason = self.workflow.failure_reason
        if (
            self.workflow.state is not WorkflowState.FAILED
            or self.workflow.completed_at is None
            or reason is None
            or reason.stage != "TRAINING"
            or reason.code is not TrainingFailureCode.CONTEXT_INVALID
        ):
            raise ValueError(
                "Malformed configuration outcome requires committed FAILED TRAINING reason"
            )
        TrainingErrorInfo(code=TrainingFailureCode.CONTEXT_INVALID, message=reason.message)
        try:
            LifecycleConfig.model_validate(self.workflow.lifecycle_config)
        except (ValidationError, ValueError, TypeError):
            return self
        raise ValueError("Valid lifecycle configuration must use TrainingExecutionOutcome")


TrainingStageOutcome = TrainingExecutionOutcome | TrainingInvalidConfigurationOutcome
