"""Public provenance DAG reconstruction query service.

Preserves the absolute architectural invariant:
Uses exclusively public *QueryService interfaces from Core modules.
Zero foreign .models or .repository imports.
Zero downstream fabrication when early failures or non-reached states occur.
"""

import uuid

from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.errors import (
    ProvenanceIntegrityError,
    ProvenanceTargetNotFoundError,
)
from ai_lifecycle.audit_provenance.schemas import (
    ModelProvenanceView,
    ReviewDecisionProvenanceView,
    WorkflowProvenanceView,
)
from ai_lifecycle.dataset.preprocessing_contracts import (
    PreparedDataArtifactSnapshot,
    PreprocessingOperationSnapshot,
)
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.evaluation.contracts import EvaluationRunSnapshot
from ai_lifecycle.evaluation.service import (
    EvaluationQueryService,
    QualityGatePolicyQueryService,
)
from ai_lifecycle.human_review.service import HumanReviewQueryService
from ai_lifecycle.model_lifecycle.service import ModelLifecycleQueryService
from ai_lifecycle.model_lifecycle.snapshots import TrainingRunSnapshot
from ai_lifecycle.plugin_management.service import PluginRegistryQueryService
from ai_lifecycle.workflow.service import WorkflowQueryService


class ProvenanceQueryService:
    """Reconstructs full multi-entity lifecycle provenance DAGs across Core modules."""

    def __init__(
        self,
        session: Session,
        *,
        workflow_query: WorkflowQueryService | None = None,
        dataset_query: DatasetQueryService | None = None,
        plugin_query: PluginRegistryQueryService | None = None,
        policy_query: QualityGatePolicyQueryService | None = None,
        model_query: ModelLifecycleQueryService | None = None,
        eval_query: EvaluationQueryService | None = None,
        hr_query: HumanReviewQueryService | None = None,
    ) -> None:
        self._session = session
        self._workflow_query = workflow_query or WorkflowQueryService(session)
        self._dataset_query = dataset_query or DatasetQueryService(session)
        self._plugin_query = plugin_query or PluginRegistryQueryService(session)
        self._policy_query = policy_query or QualityGatePolicyQueryService(session)
        self._model_query = model_query or ModelLifecycleQueryService(session)
        self._eval_query = eval_query or EvaluationQueryService(session)
        self._hr_query = hr_query or HumanReviewQueryService(session)

    def _resolve_preprocessing_evidence(
        self,
        workflow_id: uuid.UUID,
        training_run: TrainingRunSnapshot | None,
        evaluation_run: EvaluationRunSnapshot | None,
    ) -> tuple[PreprocessingOperationSnapshot | None, PreparedDataArtifactSnapshot | None]:
        preprocessing_operation = self._dataset_query.find_preprocessing_operation_by_workflow(
            workflow_id
        )
        prepared_data_artifact: PreparedDataArtifactSnapshot | None = None
        if preprocessing_operation is not None:
            prepared_data_artifact = self._dataset_query.find_prepared_data_artifact_by_operation(
                preprocessing_operation.id
            )

        if training_run is not None and training_run.prepared_data_artifact_id is not None:
            if (
                prepared_data_artifact is None
                or prepared_data_artifact.id != training_run.prepared_data_artifact_id
            ):
                prepared_data_artifact = self._dataset_query.get_prepared_data_artifact(
                    training_run.prepared_data_artifact_id
                )
                if prepared_data_artifact is None:
                    raise ProvenanceIntegrityError(
                        f"TrainingRun {training_run.id} references missing prepared_data_artifact "
                        f"{training_run.prepared_data_artifact_id}"
                    )
            if preprocessing_operation is None:
                preprocessing_operation = self._dataset_query.get_preprocessing_operation(
                    prepared_data_artifact.preprocessing_operation_id
                )
                if preprocessing_operation is None:
                    raise ProvenanceIntegrityError(
                        f"PreparedDataArtifact {prepared_data_artifact.id} references missing "
                        f"preprocessing_operation "
                        f"{prepared_data_artifact.preprocessing_operation_id}"
                    )

        if evaluation_run is not None and evaluation_run.prepared_data_artifact_id is not None:
            if prepared_data_artifact is None:
                prepared_data_artifact = self._dataset_query.get_prepared_data_artifact(
                    evaluation_run.prepared_data_artifact_id
                )
                if prepared_data_artifact is None:
                    raise ProvenanceIntegrityError(
                        f"EvaluationRun {evaluation_run.id} references missing "
                        f"prepared_data_artifact {evaluation_run.prepared_data_artifact_id}"
                    )
            if preprocessing_operation is None:
                preprocessing_operation = self._dataset_query.get_preprocessing_operation(
                    prepared_data_artifact.preprocessing_operation_id
                )
                if preprocessing_operation is None:
                    raise ProvenanceIntegrityError(
                        f"PreparedDataArtifact {prepared_data_artifact.id} references missing "
                        f"preprocessing_operation "
                        f"{prepared_data_artifact.preprocessing_operation_id}"
                    )

        return preprocessing_operation, prepared_data_artifact

    def get_workflow_provenance(self, workflow_id: uuid.UUID) -> WorkflowProvenanceView:
        """Reconstruct full lifecycle DAG starting from a Workflow root."""
        workflow = self._workflow_query.get_workflow(workflow_id)
        if workflow is None:
            raise ProvenanceTargetNotFoundError("Workflow", workflow_id)

        source_dataset_version = self._dataset_query.get_dataset_version(
            workflow.source_dataset_version_id
        )
        if source_dataset_version is None:
            raise ProvenanceIntegrityError(
                f"Workflow {workflow_id} references missing source_dataset_version "
                f"{workflow.source_dataset_version_id}"
            )

        evaluation_dataset_version = self._dataset_query.get_dataset_version(
            workflow.evaluation_dataset_version_id
        )
        if evaluation_dataset_version is None:
            raise ProvenanceIntegrityError(
                f"Workflow {workflow_id} references missing evaluation_dataset_version "
                f"{workflow.evaluation_dataset_version_id}"
            )

        plugin_registration = self._plugin_query.get_registration(workflow.plugin_registration_id)
        if plugin_registration is None:
            raise ProvenanceIntegrityError(
                f"Workflow {workflow_id} references missing plugin_registration "
                f"{workflow.plugin_registration_id}"
            )

        quality_gate_policy = self._policy_query.get_policy(workflow.quality_gate_policy_id)
        if quality_gate_policy is None:
            raise ProvenanceIntegrityError(
                f"Workflow {workflow_id} references missing quality_gate_policy "
                f"{workflow.quality_gate_policy_id}"
            )

        validation_result = self._workflow_query.find_validation_result_by_workflow(workflow.id)
        training_run = self._model_query.find_training_run_by_workflow(workflow.id)
        model_version = None
        if training_run is not None:
            model_version = self._model_query.find_model_version_by_training_run(training_run.id)

        evaluation_run = self._eval_query.find_evaluation_run_by_workflow(workflow.id)
        evaluation_result = None
        if evaluation_run is not None:
            evaluation_result = self._eval_query.find_evaluation_result_by_run(evaluation_run.id)

        preprocessing_operation, prepared_data_artifact = self._resolve_preprocessing_evidence(
            workflow.id,
            training_run,
            evaluation_run,
        )

        quality_gate_result = None
        if evaluation_result is not None:
            quality_gate_result = self._eval_query.find_quality_gate_result_by_evaluation_result(
                evaluation_result.id
            )

        review_task = None
        if quality_gate_result is not None:
            review_task = self._hr_query.find_review_task_by_quality_gate_result(
                quality_gate_result.id
            )

        review_decision = None
        if review_task is not None:
            review_decision = self._hr_query.find_review_decision_by_task(review_task.id)

        try:
            return WorkflowProvenanceView(
                workflow=workflow,
                source_dataset_version=source_dataset_version,
                evaluation_dataset_version=evaluation_dataset_version,
                plugin_registration=plugin_registration,
                quality_gate_policy=quality_gate_policy,
                validation_result=validation_result,
                preprocessing_operation=preprocessing_operation,
                prepared_data_artifact=prepared_data_artifact,
                training_run=training_run,
                model_version=model_version,
                evaluation_run=evaluation_run,
                evaluation_result=evaluation_result,
                quality_gate_result=quality_gate_result,
                review_task=review_task,
                review_decision=review_decision,
            )
        except (ValueError, TypeError) as exc:
            raise ProvenanceIntegrityError(
                f"Workflow provenance DAG consistency error: {exc}"
            ) from exc

    def get_model_provenance(self, model_version_id: uuid.UUID) -> ModelProvenanceView:
        """Reconstruct producing lineage and downstream DAG for a ModelVersion root."""
        model_version = self._model_query.get_model_version(model_version_id)
        if model_version is None:
            raise ProvenanceTargetNotFoundError("ModelVersion", model_version_id)

        training_run = self._model_query.get_training_run(model_version.training_run_id)
        if training_run is None:
            raise ProvenanceIntegrityError(
                f"ModelVersion {model_version_id} references missing training_run "
                f"{model_version.training_run_id}"
            )

        workflow = self._workflow_query.get_workflow(training_run.workflow_id)
        if workflow is None:
            raise ProvenanceIntegrityError(
                f"TrainingRun {training_run.id} references missing workflow "
                f"{training_run.workflow_id}"
            )

        source_dataset_version = self._dataset_query.get_dataset_version(
            training_run.source_dataset_version_id
        )
        if source_dataset_version is None:
            raise ProvenanceIntegrityError(
                f"TrainingRun {training_run.id} references missing source_dataset_version "
                f"{training_run.source_dataset_version_id}"
            )

        evaluation_dataset_version = self._dataset_query.get_dataset_version(
            workflow.evaluation_dataset_version_id
        )
        if evaluation_dataset_version is None:
            raise ProvenanceIntegrityError(
                f"Workflow {workflow.id} references missing evaluation_dataset_version "
                f"{workflow.evaluation_dataset_version_id}"
            )

        plugin_registration = self._plugin_query.get_registration(
            training_run.plugin_registration_id
        )
        if plugin_registration is None:
            raise ProvenanceIntegrityError(
                f"TrainingRun {training_run.id} references missing plugin_registration "
                f"{training_run.plugin_registration_id}"
            )

        quality_gate_policy = self._policy_query.get_policy(workflow.quality_gate_policy_id)
        if quality_gate_policy is None:
            raise ProvenanceIntegrityError(
                f"Workflow {workflow.id} references missing quality_gate_policy "
                f"{workflow.quality_gate_policy_id}"
            )

        validation_result = self._workflow_query.find_validation_result_by_workflow(workflow.id)

        eval_run = self._eval_query.find_evaluation_run_by_workflow(workflow.id)
        evaluation_run = None
        evaluation_result = None
        quality_gate_result = None
        review_task = None
        review_decision = None
        if eval_run is not None and eval_run.model_version_id == model_version.id:
            evaluation_run = eval_run
            evaluation_result = self._eval_query.find_evaluation_result_by_run(evaluation_run.id)
            if evaluation_result is not None:
                quality_gate_result = (
                    self._eval_query.find_quality_gate_result_by_evaluation_result(
                        evaluation_result.id
                    )
                )
                if quality_gate_result is not None:
                    review_task = self._hr_query.find_review_task_by_quality_gate_result(
                        quality_gate_result.id
                    )
                    if review_task is not None:
                        review_decision = self._hr_query.find_review_decision_by_task(
                            review_task.id
                        )

        preprocessing_operation, prepared_data_artifact = self._resolve_preprocessing_evidence(
            workflow.id,
            training_run,
            evaluation_run,
        )

        try:
            return ModelProvenanceView(
                model_version=model_version,
                training_run=training_run,
                workflow=workflow,
                source_dataset_version=source_dataset_version,
                evaluation_dataset_version=evaluation_dataset_version,
                plugin_registration=plugin_registration,
                quality_gate_policy=quality_gate_policy,
                validation_result=validation_result,
                preprocessing_operation=preprocessing_operation,
                prepared_data_artifact=prepared_data_artifact,
                evaluation_run=evaluation_run,
                evaluation_result=evaluation_result,
                quality_gate_result=quality_gate_result,
                review_task=review_task,
                review_decision=review_decision,
            )
        except (ValueError, TypeError) as exc:
            raise ProvenanceIntegrityError(
                f"Model provenance DAG consistency error: {exc}"
            ) from exc

    def get_review_decision_provenance(
        self, review_decision_id: uuid.UUID
    ) -> ReviewDecisionProvenanceView:
        """Reconstruct complete upstream lineage for a ReviewDecision root."""
        review_decision = self._hr_query.get_review_decision(review_decision_id)
        if review_decision is None:
            raise ProvenanceTargetNotFoundError("ReviewDecision", review_decision_id)

        review_task = self._hr_query.get_review_task(review_decision.review_task_id)
        if review_task is None:
            raise ProvenanceIntegrityError(
                f"ReviewDecision {review_decision_id} references missing review_task "
                f"{review_decision.review_task_id}"
            )

        quality_gate_result = self._eval_query.get_quality_gate_result(
            review_task.quality_gate_result_id
        )
        if quality_gate_result is None:
            raise ProvenanceIntegrityError(
                f"ReviewTask {review_task.id} references missing quality_gate_result "
                f"{review_task.quality_gate_result_id}"
            )

        quality_gate_policy = self._policy_query.get_policy(
            quality_gate_result.quality_gate_policy_id
        )
        if quality_gate_policy is None:
            raise ProvenanceIntegrityError(
                f"QualityGateResult {quality_gate_result.id} references missing "
                f"quality_gate_policy {quality_gate_result.quality_gate_policy_id}"
            )

        evaluation_result = self._eval_query.get_evaluation_result(
            quality_gate_result.evaluation_result_id
        )
        if evaluation_result is None:
            raise ProvenanceIntegrityError(
                f"QualityGateResult {quality_gate_result.id} references missing evaluation_result "
                f"{quality_gate_result.evaluation_result_id}"
            )

        evaluation_run = self._eval_query.get_evaluation_run(evaluation_result.evaluation_run_id)
        if evaluation_run is None:
            raise ProvenanceIntegrityError(
                f"EvaluationResult {evaluation_result.id} references missing evaluation_run "
                f"{evaluation_result.evaluation_run_id}"
            )

        model_version = self._model_query.get_model_version(evaluation_run.model_version_id)
        if model_version is None:
            raise ProvenanceIntegrityError(
                f"EvaluationRun {evaluation_run.id} references missing model_version "
                f"{evaluation_run.model_version_id}"
            )

        training_run = self._model_query.get_training_run(model_version.training_run_id)
        if training_run is None:
            raise ProvenanceIntegrityError(
                f"ModelVersion {model_version.id} references missing training_run "
                f"{model_version.training_run_id}"
            )

        workflow = self._workflow_query.get_workflow(evaluation_run.workflow_id)
        if workflow is None:
            raise ProvenanceIntegrityError(
                f"EvaluationRun {evaluation_run.id} references missing workflow "
                f"{evaluation_run.workflow_id}"
            )
        if training_run.workflow_id != workflow.id:
            raise ProvenanceIntegrityError(
                f"TrainingRun workflow {training_run.workflow_id} does not match "
                f"EvaluationRun workflow {workflow.id}"
            )

        source_dataset_version = self._dataset_query.get_dataset_version(
            training_run.source_dataset_version_id
        )
        if source_dataset_version is None:
            raise ProvenanceIntegrityError(
                f"TrainingRun {training_run.id} references missing source_dataset_version "
                f"{training_run.source_dataset_version_id}"
            )

        evaluation_dataset_version = self._dataset_query.get_dataset_version(
            evaluation_run.evaluation_dataset_version_id
        )
        if evaluation_dataset_version is None:
            raise ProvenanceIntegrityError(
                f"EvaluationRun {evaluation_run.id} references missing evaluation_dataset_version "
                f"{evaluation_run.evaluation_dataset_version_id}"
            )

        plugin_registration = self._plugin_query.get_registration(
            training_run.plugin_registration_id
        )
        if plugin_registration is None:
            raise ProvenanceIntegrityError(
                f"TrainingRun {training_run.id} references missing plugin_registration "
                f"{training_run.plugin_registration_id}"
            )

        validation_result = self._workflow_query.find_validation_result_by_workflow(workflow.id)
        preprocessing_operation, prepared_data_artifact = self._resolve_preprocessing_evidence(
            workflow.id,
            training_run,
            evaluation_run,
        )

        try:
            return ReviewDecisionProvenanceView(
                review_decision=review_decision,
                review_task=review_task,
                quality_gate_result=quality_gate_result,
                quality_gate_policy=quality_gate_policy,
                evaluation_result=evaluation_result,
                evaluation_run=evaluation_run,
                model_version=model_version,
                training_run=training_run,
                workflow=workflow,
                source_dataset_version=source_dataset_version,
                evaluation_dataset_version=evaluation_dataset_version,
                plugin_registration=plugin_registration,
                validation_result=validation_result,
                preprocessing_operation=preprocessing_operation,
                prepared_data_artifact=prepared_data_artifact,
            )
        except (ValueError, TypeError) as exc:
            raise ProvenanceIntegrityError(
                f"Review decision provenance lineage consistency error: {exc}"
            ) from exc
