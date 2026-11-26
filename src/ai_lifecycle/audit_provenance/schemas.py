"""Pure frozen schemas and contracts for AuditEvent and Provenance views."""

from typing import Self

from pydantic import model_validator

from ai_lifecycle.audit_provenance.events import (
    AuditEventSnapshot,
    AuditEventType,
    RecordAuditEventCommand,
    _AuditProvenanceDTO,
    _validate_identifier_label,
)
from ai_lifecycle.dataset.preprocessing_contracts import (
    PreparedDataArtifactSnapshot,
    PreprocessingOperationSnapshot,
)
from ai_lifecycle.dataset.schemas import DatasetVersionSnapshot
from ai_lifecycle.evaluation.contracts import (
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    QualityGateResultSnapshot,
)
from ai_lifecycle.evaluation.schemas import QualityGatePolicySnapshot
from ai_lifecycle.human_review.schemas import (
    ReviewDecisionSnapshot,
    ReviewTaskSnapshot,
)
from ai_lifecycle.model_lifecycle.snapshots import (
    ModelVersionSnapshot,
    TrainingRunSnapshot,
)
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot
from ai_lifecycle.workflow.schemas import (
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
        if self.preprocessing_operation is not None:
            if self.preprocessing_operation.workflow_id != self.workflow.id:
                raise ValueError("preprocessing_operation must match workflow.id")
            if (
                self.preprocessing_operation.source_dataset_version_id
                != self.source_dataset_version.id
            ):
                raise ValueError("preprocessing_operation must match source_dataset_version.id")
            if self.preprocessing_operation.plugin_registration_id != self.plugin_registration.id:
                raise ValueError("preprocessing_operation must match plugin_registration.id")
        if self.prepared_data_artifact is not None:
            if self.preprocessing_operation is None:
                raise ValueError(
                    "prepared_data_artifact requires producing preprocessing_operation"
                )
            if self.prepared_data_artifact.preprocessing_operation_id != (
                self.preprocessing_operation.id
            ):
                raise ValueError("prepared_data_artifact must match preprocessing_operation.id")
        if self.training_run is not None:
            if self.training_run.workflow_id != self.workflow.id:
                raise ValueError("training_run must match workflow.id")
            if self.training_run.source_dataset_version_id != self.source_dataset_version.id:
                raise ValueError("training_run must match source_dataset_version.id")
            if self.training_run.plugin_registration_id != self.plugin_registration.id:
                raise ValueError("training_run must match plugin_registration.id")
            if self.training_run.prepared_data_artifact_id is not None:
                if (
                    self.prepared_data_artifact is None
                    or self.prepared_data_artifact.id != self.training_run.prepared_data_artifact_id
                ):
                    raise ValueError(
                        "training_run.prepared_data_artifact_id must match "
                        "prepared_data_artifact.id"
                    )
        if self.model_version is not None:
            if self.training_run is None:
                raise ValueError("model_version requires producing training_run")
            if self.model_version.training_run_id != self.training_run.id:
                raise ValueError("model_version must reference training_run.id")
        if self.evaluation_run is not None:
            if self.evaluation_run.workflow_id != self.workflow.id:
                raise ValueError("evaluation_run must match workflow.id")
            if self.model_version is None:
                raise ValueError("evaluation_run requires evaluated model_version")
            if self.evaluation_run.model_version_id != self.model_version.id:
                raise ValueError("evaluation_run must reference model_version.id")
            if (
                self.evaluation_run.evaluation_dataset_version_id
                != self.evaluation_dataset_version.id
            ):
                raise ValueError("evaluation_run must match evaluation_dataset_version.id")
            if self.evaluation_run.plugin_registration_id != self.plugin_registration.id:
                raise ValueError("evaluation_run must match plugin_registration.id")
            if self.evaluation_run.prepared_data_artifact_id is not None:
                if (
                    self.prepared_data_artifact is None
                    or self.prepared_data_artifact.id
                    != self.evaluation_run.prepared_data_artifact_id
                ):
                    raise ValueError(
                        "evaluation_run.prepared_data_artifact_id must match "
                        "prepared_data_artifact.id"
                    )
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
        if self.workflow.source_dataset_version_id != self.source_dataset_version.id:
            raise ValueError("workflow must reference source_dataset_version.id")
        if self.training_run.source_dataset_version_id != self.source_dataset_version.id:
            raise ValueError("training_run must reference source_dataset_version.id")
        if self.workflow.evaluation_dataset_version_id != self.evaluation_dataset_version.id:
            raise ValueError("workflow must reference evaluation_dataset_version.id")
        if self.workflow.plugin_registration_id != self.plugin_registration.id:
            raise ValueError("workflow must reference plugin_registration.id")
        if self.training_run.plugin_registration_id != self.plugin_registration.id:
            raise ValueError("training_run must reference plugin_registration.id")
        if self.workflow.quality_gate_policy_id != self.quality_gate_policy.id:
            raise ValueError("workflow must reference quality_gate_policy.id")
        if (
            self.validation_result is not None
            and self.validation_result.workflow_id != self.workflow.id
        ):
            raise ValueError("validation_result must match workflow.id")
        if self.preprocessing_operation is not None:
            if self.preprocessing_operation.workflow_id != self.workflow.id:
                raise ValueError("preprocessing_operation must match workflow.id")
            if (
                self.preprocessing_operation.source_dataset_version_id
                != self.source_dataset_version.id
            ):
                raise ValueError("preprocessing_operation must match source_dataset_version.id")
            if self.preprocessing_operation.plugin_registration_id != self.plugin_registration.id:
                raise ValueError("preprocessing_operation must match plugin_registration.id")
        if self.prepared_data_artifact is not None:
            if self.preprocessing_operation is None:
                raise ValueError(
                    "prepared_data_artifact requires producing preprocessing_operation"
                )
            if self.prepared_data_artifact.preprocessing_operation_id != (
                self.preprocessing_operation.id
            ):
                raise ValueError("prepared_data_artifact must match preprocessing_operation.id")
        if self.training_run.prepared_data_artifact_id is not None:
            if (
                self.prepared_data_artifact is None
                or self.prepared_data_artifact.id != self.training_run.prepared_data_artifact_id
            ):
                raise ValueError(
                    "training_run.prepared_data_artifact_id must match prepared_data_artifact.id"
                )
        if self.evaluation_run is not None:
            if self.evaluation_run.model_version_id != self.model_version.id:
                raise ValueError("evaluation_run must reference model_version.id")
            if self.evaluation_run.workflow_id != self.workflow.id:
                raise ValueError("evaluation_run must reference workflow.id")
            if (
                self.evaluation_run.evaluation_dataset_version_id
                != self.evaluation_dataset_version.id
            ):
                raise ValueError("evaluation_run must match evaluation_dataset_version.id")
            if self.evaluation_run.plugin_registration_id != self.plugin_registration.id:
                raise ValueError("evaluation_run must match plugin_registration.id")
            if self.evaluation_run.prepared_data_artifact_id is not None:
                if (
                    self.prepared_data_artifact is None
                    or self.prepared_data_artifact.id
                    != self.evaluation_run.prepared_data_artifact_id
                ):
                    raise ValueError(
                        "evaluation_run.prepared_data_artifact_id must match "
                        "prepared_data_artifact.id"
                    )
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
        if self.workflow.quality_gate_policy_id != self.quality_gate_policy.id:
            raise ValueError("workflow must reference quality_gate_policy.id")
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
        if self.workflow.source_dataset_version_id != self.source_dataset_version.id:
            raise ValueError("workflow must reference source_dataset_version.id")
        if self.training_run.source_dataset_version_id != self.source_dataset_version.id:
            raise ValueError("training_run must reference source_dataset_version.id")
        if self.workflow.evaluation_dataset_version_id != self.evaluation_dataset_version.id:
            raise ValueError("workflow must reference evaluation_dataset_version.id")
        if self.evaluation_run.evaluation_dataset_version_id != self.evaluation_dataset_version.id:
            raise ValueError("evaluation_run must reference evaluation_dataset_version.id")
        if self.workflow.plugin_registration_id != self.plugin_registration.id:
            raise ValueError("workflow must reference plugin_registration.id")
        if self.training_run.plugin_registration_id != self.plugin_registration.id:
            raise ValueError("training_run must reference plugin_registration.id")
        if self.evaluation_run.plugin_registration_id != self.plugin_registration.id:
            raise ValueError("evaluation_run must reference plugin_registration.id")
        if (
            self.validation_result is not None
            and self.validation_result.workflow_id != self.workflow.id
        ):
            raise ValueError("validation_result must match workflow.id")
        if self.preprocessing_operation is not None:
            if self.preprocessing_operation.workflow_id != self.workflow.id:
                raise ValueError("preprocessing_operation must match workflow.id")
            if (
                self.preprocessing_operation.source_dataset_version_id
                != self.source_dataset_version.id
            ):
                raise ValueError("preprocessing_operation must match source_dataset_version.id")
            if self.preprocessing_operation.plugin_registration_id != self.plugin_registration.id:
                raise ValueError("preprocessing_operation must match plugin_registration.id")
        if self.prepared_data_artifact is not None:
            if self.preprocessing_operation is None:
                raise ValueError(
                    "prepared_data_artifact requires producing preprocessing_operation"
                )
            if self.prepared_data_artifact.preprocessing_operation_id != (
                self.preprocessing_operation.id
            ):
                raise ValueError("prepared_data_artifact must match preprocessing_operation.id")
        if self.training_run.prepared_data_artifact_id is not None:
            if (
                self.prepared_data_artifact is None
                or self.prepared_data_artifact.id != self.training_run.prepared_data_artifact_id
            ):
                raise ValueError(
                    "training_run.prepared_data_artifact_id must match prepared_data_artifact.id"
                )
        if self.evaluation_run.prepared_data_artifact_id is not None:
            if (
                self.prepared_data_artifact is None
                or self.prepared_data_artifact.id != self.evaluation_run.prepared_data_artifact_id
            ):
                raise ValueError(
                    "evaluation_run.prepared_data_artifact_id must match prepared_data_artifact.id"
                )
        return self


__all__ = [
    "AuditEventSnapshot",
    "AuditEventType",
    "ModelProvenanceView",
    "RecordAuditEventCommand",
    "ReviewDecisionProvenanceView",
    "WorkflowProvenanceView",
    "_validate_identifier_label",
]
