"""Pure frozen schemas and contracts for AuditEvent and Provenance views."""

import uuid
from enum import StrEnum
from typing import Self

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictStr,
    field_validator,
    model_validator,
)

from ai_lifecycle.common.immutable_json import ImmutableJSONObject


class _AuditProvenanceDTO(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
        validate_default=True,
        revalidate_instances="always",
    )


class AuditEventType(StrEnum):
    """Canonical lifecycle and administrative audit event taxonomy."""

    DATASET_REGISTERED = "DATASET_REGISTERED"
    DATASET_VERSION_CREATED = "DATASET_VERSION_CREATED"
    PLUGIN_REGISTERED = "PLUGIN_REGISTERED"
    PLUGIN_ENABLED = "PLUGIN_ENABLED"
    PLUGIN_DISABLED = "PLUGIN_DISABLED"
    QUALITY_GATE_POLICY_REGISTERED = "QUALITY_GATE_POLICY_REGISTERED"
    QUALITY_GATE_POLICY_DISABLED = "QUALITY_GATE_POLICY_DISABLED"
    WORKFLOW_CREATED = "WORKFLOW_CREATED"
    WORKFLOW_STARTED = "WORKFLOW_STARTED"
    WORKFLOW_START_FAILED = "WORKFLOW_START_FAILED"
    DOMAIN_VALIDATION_COMPLETED = "DOMAIN_VALIDATION_COMPLETED"
    DOMAIN_VALIDATION_REJECTED = "DOMAIN_VALIDATION_REJECTED"
    DOMAIN_VALIDATION_EXECUTION_FAILED = "DOMAIN_VALIDATION_EXECUTION_FAILED"
    PREPROCESSING_COMPLETED = "PREPROCESSING_COMPLETED"
    PREPROCESSING_FAILED = "PREPROCESSING_FAILED"
    TRAINING_STARTED = "TRAINING_STARTED"
    TRAINING_COMPLETED = "TRAINING_COMPLETED"
    TRAINING_FAILED = "TRAINING_FAILED"
    MODEL_VERSION_REGISTERED = "MODEL_VERSION_REGISTERED"
    MODEL_REGISTRATION_FAILED = "MODEL_REGISTRATION_FAILED"
    EVALUATION_STARTED = "EVALUATION_STARTED"
    EVALUATION_COMPLETED = "EVALUATION_COMPLETED"
    EVALUATION_FAILED = "EVALUATION_FAILED"
    QUALITY_GATE_EVALUATED = "QUALITY_GATE_EVALUATED"
    QUALITY_GATE_EXECUTION_FAILED = "QUALITY_GATE_EXECUTION_FAILED"
    REVIEW_TASK_CREATED = "REVIEW_TASK_CREATED"
    REVIEW_TASK_CREATION_FAILED = "REVIEW_TASK_CREATION_FAILED"
    REVIEW_DECISION_RECORDED = "REVIEW_DECISION_RECORDED"


def _validate_identifier_label(value: str, *, field_name: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{field_name} must be non-blank")
    if len(stripped) > 128:
        raise ValueError(f"{field_name} must be at most 128 characters")
    return stripped


class RecordAuditEventCommand(_AuditProvenanceDTO):
    """Command to append one immutable AuditEvent record."""

    event_type: AuditEventType
    actor_id: uuid.UUID | None = None
    target_type: StrictStr
    target_id: uuid.UUID
    occurred_at: AwareDatetime | None = None
    details: ImmutableJSONObject = Field(default_factory=dict)
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @field_validator("target_type")
    @classmethod
    def validate_target_type(cls, value: str) -> str:
        return _validate_identifier_label(value, field_name="target_type")


class AuditEventSnapshot(_AuditProvenanceDTO):
    """Immutable read projection of a persisted AuditEvent."""

    id: uuid.UUID
    event_type: AuditEventType | StrictStr
    actor_id: uuid.UUID | None
    occurred_at: AwareDatetime
    target_type: StrictStr
    target_id: uuid.UUID
    details: ImmutableJSONObject = Field(default_factory=dict)
    metadata: ImmutableJSONObject = Field(default_factory=dict)

    @field_validator("event_type")
    @classmethod
    def validate_event_type(cls, value: AuditEventType | str) -> AuditEventType | str:
        if isinstance(value, AuditEventType):
            return value
        normalized = _validate_identifier_label(value, field_name="event_type")
        try:
            return AuditEventType(normalized)
        except ValueError:
            return normalized

    @field_validator("target_type")
    @classmethod
    def validate_target_type(cls, value: str) -> str:
        return _validate_identifier_label(value, field_name="target_type")


# Foreign snapshots imported after AuditEvent taxonomy/commands to prevent circular import
# with workflow/review modules that import AuditEventType and RecordAuditEventCommand.
from ai_lifecycle.dataset.preprocessing_contracts import (  # noqa: E402
    PreparedDataArtifactSnapshot,
    PreprocessingOperationSnapshot,
)
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot  # noqa: E402
from ai_lifecycle.evaluation.contracts import (  # noqa: E402
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    QualityGateResultSnapshot,
)
from ai_lifecycle.evaluation.schemas import QualityGatePolicySnapshot  # noqa: E402
from ai_lifecycle.human_review.schemas import (  # noqa: E402
    ReviewDecisionSnapshot,
    ReviewTaskSnapshot,
)
from ai_lifecycle.model_lifecycle.snapshots import (  # noqa: E402
    ModelVersionSnapshot,
    TrainingRunSnapshot,
)
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot  # noqa: E402
from ai_lifecycle.workflow.schemas import (  # noqa: E402
    ValidationResultSnapshot,
    WorkflowSnapshot,
)


class WorkflowProvenanceView(_AuditProvenanceDTO):
    """Reconstructed 13-entity DAG view starting from a Workflow root."""

    workflow: WorkflowSnapshot
    source_dataset_version: DatasetVersionSnapshot
    evaluation_dataset_version: DatasetVersionSnapshot
    plugin_registration: PluginRegistrationSnapshot
    quality_gate_policy: QualityGatePolicySnapshot
    validation_result: ValidationResultSnapshot | None = None
    preprocessing_operation: PreprocessingOperationSnapshot | None = None
    prepared_data_artifact: PreparedDataArtifactSnapshot | None = None
    training_run: TrainingRunSnapshot | None = None
    model_version: ModelVersionSnapshot | None = None
    evaluation_run: EvaluationRunSnapshot | None = None
    evaluation_result: EvaluationResultSnapshot | None = None
    quality_gate_result: QualityGateResultSnapshot | None = None
    review_task: ReviewTaskSnapshot | None = None
    review_decision: ReviewDecisionSnapshot | None = None

    @model_validator(mode="after")
    def validate_dag_consistency(self) -> Self:
        if self.source_dataset_version.id != self.workflow.source_dataset_version_id:
            raise ValueError("source_dataset_version must match workflow.source_dataset_version_id")
        if self.evaluation_dataset_version.id != self.workflow.evaluation_dataset_version_id:
            raise ValueError(
                "evaluation_dataset_version must match workflow.evaluation_dataset_version_id"
            )
        if self.plugin_registration.id != self.workflow.plugin_registration_id:
            raise ValueError("plugin_registration must match workflow.plugin_registration_id")
        if self.quality_gate_policy.id != self.workflow.quality_gate_policy_id:
            raise ValueError("quality_gate_policy must match workflow.quality_gate_policy_id")
        if (
            self.validation_result is not None
            and self.validation_result.workflow_id != self.workflow.id
        ):
            raise ValueError("validation_result must match workflow.id")
        if (
            self.preprocessing_operation is not None
            and self.preprocessing_operation.workflow_id != self.workflow.id
        ):
            raise ValueError("preprocessing_operation must match workflow.id")
        if (
            self.prepared_data_artifact is not None
            and self.preprocessing_operation is not None
            and self.prepared_data_artifact.preprocessing_operation_id
            != self.preprocessing_operation.id
        ):
            raise ValueError("prepared_data_artifact must match preprocessing_operation.id")
        if self.training_run is not None and self.training_run.workflow_id != self.workflow.id:
            raise ValueError("training_run must match workflow.id")
        if self.model_version is not None:
            if self.training_run is None:
                raise ValueError("model_version requires producing training_run")
            if self.model_version.training_run_id != self.training_run.id:
                raise ValueError("model_version must reference training_run.id")
        if self.evaluation_run is not None and self.evaluation_run.workflow_id != self.workflow.id:
            raise ValueError("evaluation_run must match workflow.id")
        if self.evaluation_result is not None:
            if self.evaluation_run is None:
                raise ValueError("evaluation_result requires producing evaluation_run")
            if self.evaluation_result.evaluation_run_id != self.evaluation_run.id:
                raise ValueError("evaluation_result must reference evaluation_run.id")
        if self.quality_gate_result is not None:
            if self.evaluation_result is None:
                raise ValueError("quality_gate_result requires evaluation_result")
            if self.quality_gate_result.evaluation_result_id != self.evaluation_result.id:
                raise ValueError("quality_gate_result must reference evaluation_result.id")
            if self.quality_gate_result.quality_gate_policy_id != self.quality_gate_policy.id:
                raise ValueError("quality_gate_result must reference quality_gate_policy.id")
        if self.review_task is not None:
            if self.quality_gate_result is None:
                raise ValueError("review_task requires quality_gate_result")
            if self.review_task.quality_gate_result_id != self.quality_gate_result.id:
                raise ValueError("review_task must reference quality_gate_result.id")
        if self.review_decision is not None:
            if self.review_task is None:
                raise ValueError("review_decision requires review_task")
            if self.review_decision.review_task_id != self.review_task.id:
                raise ValueError("review_decision must reference review_task.id")
        return self


class ModelProvenanceView(_AuditProvenanceDTO):
    """Reconstructed lineage and downstream DAG starting from a ModelVersion root."""

    model_version: ModelVersionSnapshot
    training_run: TrainingRunSnapshot
    workflow: WorkflowSnapshot
    source_dataset_version: DatasetVersionSnapshot
    evaluation_dataset_version: DatasetVersionSnapshot
    plugin_registration: PluginRegistrationSnapshot
    quality_gate_policy: QualityGatePolicySnapshot
    validation_result: ValidationResultSnapshot | None = None
    preprocessing_operation: PreprocessingOperationSnapshot | None = None
    prepared_data_artifact: PreparedDataArtifactSnapshot | None = None
    evaluation_run: EvaluationRunSnapshot | None = None
    evaluation_result: EvaluationResultSnapshot | None = None
    quality_gate_result: QualityGateResultSnapshot | None = None
    review_task: ReviewTaskSnapshot | None = None
    review_decision: ReviewDecisionSnapshot | None = None

    @model_validator(mode="after")
    def validate_model_lineage(self) -> Self:
        if self.model_version.training_run_id != self.training_run.id:
            raise ValueError("model_version must reference training_run.id")
        if self.training_run.workflow_id != self.workflow.id:
            raise ValueError("training_run must reference workflow.id")
        if self.training_run.source_dataset_version_id != self.source_dataset_version.id:
            raise ValueError("training_run must reference source_dataset_version.id")
        if self.workflow.evaluation_dataset_version_id != self.evaluation_dataset_version.id:
            raise ValueError("workflow must reference evaluation_dataset_version.id")
        if self.training_run.plugin_registration_id != self.plugin_registration.id:
            raise ValueError("training_run must reference plugin_registration.id")
        if self.workflow.quality_gate_policy_id != self.quality_gate_policy.id:
            raise ValueError("workflow must reference quality_gate_policy.id")
        if (
            self.validation_result is not None
            and self.validation_result.workflow_id != self.workflow.id
        ):
            raise ValueError("validation_result must match workflow.id")
        if (
            self.preprocessing_operation is not None
            and self.preprocessing_operation.workflow_id != self.workflow.id
        ):
            raise ValueError("preprocessing_operation must match workflow.id")
        if (
            self.prepared_data_artifact is not None
            and self.preprocessing_operation is not None
            and self.prepared_data_artifact.preprocessing_operation_id
            != self.preprocessing_operation.id
        ):
            raise ValueError("prepared_data_artifact must match preprocessing_operation.id")
        if self.evaluation_run is not None:
            if self.evaluation_run.model_version_id != self.model_version.id:
                raise ValueError("evaluation_run must reference model_version.id")
            if self.evaluation_run.workflow_id != self.workflow.id:
                raise ValueError("evaluation_run must reference workflow.id")
        if self.evaluation_result is not None:
            if self.evaluation_run is None:
                raise ValueError("evaluation_result requires evaluation_run")
            if self.evaluation_result.evaluation_run_id != self.evaluation_run.id:
                raise ValueError("evaluation_result must reference evaluation_run.id")
        if self.quality_gate_result is not None:
            if self.evaluation_result is None:
                raise ValueError("quality_gate_result requires evaluation_result")
            if self.quality_gate_result.evaluation_result_id != self.evaluation_result.id:
                raise ValueError("quality_gate_result must reference evaluation_result.id")
            if self.quality_gate_result.quality_gate_policy_id != self.quality_gate_policy.id:
                raise ValueError("quality_gate_result must reference quality_gate_policy.id")
        if self.review_task is not None:
            if self.quality_gate_result is None:
                raise ValueError("review_task requires quality_gate_result")
            if self.review_task.quality_gate_result_id != self.quality_gate_result.id:
                raise ValueError("review_task must reference quality_gate_result.id")
        if self.review_decision is not None:
            if self.review_task is None:
                raise ValueError("review_decision requires review_task")
            if self.review_decision.review_task_id != self.review_task.id:
                raise ValueError("review_decision must reference review_task.id")
        return self


class ReviewDecisionProvenanceView(_AuditProvenanceDTO):
    """Reconstructed full upstream provenance lineage starting from a ReviewDecision root."""

    review_decision: ReviewDecisionSnapshot
    review_task: ReviewTaskSnapshot
    quality_gate_result: QualityGateResultSnapshot
    quality_gate_policy: QualityGatePolicySnapshot
    evaluation_result: EvaluationResultSnapshot
    evaluation_run: EvaluationRunSnapshot
    model_version: ModelVersionSnapshot
    training_run: TrainingRunSnapshot
    workflow: WorkflowSnapshot
    source_dataset_version: DatasetVersionSnapshot
    evaluation_dataset_version: DatasetVersionSnapshot
    plugin_registration: PluginRegistrationSnapshot
    validation_result: ValidationResultSnapshot | None = None
    preprocessing_operation: PreprocessingOperationSnapshot | None = None
    prepared_data_artifact: PreparedDataArtifactSnapshot | None = None

    @model_validator(mode="after")
    def validate_review_decision_lineage(self) -> Self:
        if self.review_decision.review_task_id != self.review_task.id:
            raise ValueError("review_decision must reference review_task.id")
        if self.review_task.quality_gate_result_id != self.quality_gate_result.id:
            raise ValueError("review_task must reference quality_gate_result.id")
        if self.quality_gate_result.quality_gate_policy_id != self.quality_gate_policy.id:
            raise ValueError("quality_gate_result must reference quality_gate_policy.id")
        if self.quality_gate_result.evaluation_result_id != self.evaluation_result.id:
            raise ValueError("quality_gate_result must reference evaluation_result.id")
        if self.evaluation_result.evaluation_run_id != self.evaluation_run.id:
            raise ValueError("evaluation_result must reference evaluation_run.id")
        if self.evaluation_run.model_version_id != self.model_version.id:
            raise ValueError("evaluation_run must reference model_version.id")
        if self.model_version.training_run_id != self.training_run.id:
            raise ValueError("model_version must reference training_run.id")
        if self.evaluation_run.workflow_id != self.workflow.id:
            raise ValueError("evaluation_run must reference workflow.id")
        if self.training_run.workflow_id != self.workflow.id:
            raise ValueError("training_run must reference workflow.id")
        if self.training_run.source_dataset_version_id != self.source_dataset_version.id:
            raise ValueError("training_run must reference source_dataset_version.id")
        if self.evaluation_run.evaluation_dataset_version_id != self.evaluation_dataset_version.id:
            raise ValueError("evaluation_run must reference evaluation_dataset_version.id")
        if self.training_run.plugin_registration_id != self.plugin_registration.id:
            raise ValueError("training_run must reference plugin_registration.id")
        if (
            self.validation_result is not None
            and self.validation_result.workflow_id != self.workflow.id
        ):
            raise ValueError("validation_result must match workflow.id")
        if (
            self.preprocessing_operation is not None
            and self.preprocessing_operation.workflow_id != self.workflow.id
        ):
            raise ValueError("preprocessing_operation must match workflow.id")
        if (
            self.prepared_data_artifact is not None
            and self.preprocessing_operation is not None
            and self.prepared_data_artifact.preprocessing_operation_id
            != self.preprocessing_operation.id
        ):
            raise ValueError("prepared_data_artifact must match preprocessing_operation.id")
        return self


__all__ = [
    "AuditEventSnapshot",
    "AuditEventType",
    "ModelProvenanceView",
    "RecordAuditEventCommand",
    "ReviewDecisionProvenanceView",
    "WorkflowProvenanceView",
]
