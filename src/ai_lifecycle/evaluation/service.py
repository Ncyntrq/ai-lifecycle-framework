import uuid
from copy import deepcopy
from datetime import UTC, datetime

from pydantic import ValidationError
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.events import AuditEventType, RecordAuditEventCommand
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.dataset import PreprocessingStatus
from ai_lifecycle.dataset.service import DatasetQueryService
from ai_lifecycle.evaluation.contracts import (
    CompleteEvaluationCommand,
    CreateEvaluationRunCommand,
    EvaluateQualityGateCommand,
    EvaluationCompletion,
    EvaluationFailureCode,
    EvaluationResultSnapshot,
    EvaluationRunSnapshot,
    EvaluationRunStatus,
    FailEvaluationCommand,
    MarkEvaluationRunningCommand,
    QualityGateEvaluation,
    QualityGateResultSnapshot,
)
from ai_lifecycle.evaluation.errors import (
    DuplicateQualityGatePolicyError,
    DuplicateQualityGateResultError,
    EvaluationConflictError,
    EvaluationInputProvenanceError,
    EvaluationResultNotFoundError,
    EvaluationRunNotFoundError,
    QualityGatePolicyDisabledError,
    QualityGatePolicyNotFoundError,
    QualityGateResultNotFoundError,
    QualityGateTechnicalError,
)
from ai_lifecycle.evaluation.evaluator import QualityGateEvaluator
from ai_lifecycle.evaluation.models import (
    EvaluationResult,
    EvaluationRun,
    QualityGatePolicy,
    QualityGatePolicyStatus,
    QualityGateResult,
)
from ai_lifecycle.evaluation.repository import (
    EvaluationResultRepository,
    EvaluationRunRepository,
    QualityGatePolicyRepository,
    QualityGateResultRepository,
)
from ai_lifecycle.evaluation.schemas import (
    QualityGatePolicySnapshot,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.snapshots import (
    to_evaluation_result_snapshot,
    to_evaluation_run_snapshot,
    to_quality_gate_result_snapshot,
)
from ai_lifecycle.model_lifecycle.service import ModelLifecycleQueryService
from ai_lifecycle.plugin_management.service import PluginRegistryQueryService


def _to_snapshot(policy: QualityGatePolicy) -> QualityGatePolicySnapshot:
    return QualityGatePolicySnapshot.model_validate(
        {
            "id": policy.id,
            "policy_key": policy.policy_key,
            "version": policy.version,
            "source_plugin_registration_id": policy.source_plugin_registration_id,
            "conditions": deepcopy(policy.conditions),
            "combination_rule": policy.combination_rule,
            "status": policy.status,
            "created_at": policy.created_at,
            "created_by": policy.created_by,
            "metadata": deepcopy(policy.metadata_),
        }
    )


class QualityGatePolicyCommandService:
    """ADMIN policy administration; the caller owns commit and rollback."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._repository = QualityGatePolicyRepository(session)
        self._plugin_query = PluginRegistryQueryService(session)

    def register_policy(
        self, command: RegisterQualityGatePolicyCommand, actor: ActorContext
    ) -> QualityGatePolicySnapshot:
        require_role(actor, Role.ADMIN)
        command = RegisterQualityGatePolicyCommand.model_validate(
            command.model_dump(warnings=False)
        )

        if self._repository.find_exact(command.policy_key, command.version) is not None:
            raise DuplicateQualityGatePolicyError(command.policy_key, command.version)

        if command.source_plugin_registration_id is not None:
            # This is a provenance reference, not permission to execute the plugin.
            self._plugin_query.require_registration(command.source_plugin_registration_id)

        policy = QualityGatePolicy(
            policy_key=command.policy_key,
            version=command.version,
            source_plugin_registration_id=command.source_plugin_registration_id,
            conditions=[condition.model_dump(mode="json") for condition in command.conditions],
            combination_rule=command.combination_rule,
            status=QualityGatePolicyStatus.ACTIVE,
            created_by=actor.actor_id,
            metadata_=command.model_dump(mode="json")["metadata"],
        )
        self._repository.add(policy)
        self._session.flush()
        AuditCommandService(self._session).record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.QUALITY_GATE_POLICY_REGISTERED,
                actor_id=actor.actor_id,
                target_type="quality_gate_policy",
                target_id=policy.id,
                details={
                    "policy_key": policy.policy_key,
                    "version": policy.version,
                    "combination_rule": policy.combination_rule.value,
                },
            )
        )
        return _to_snapshot(policy)

    def disable_policy(
        self, policy_id: uuid.UUID, actor: ActorContext
    ) -> QualityGatePolicySnapshot:
        require_role(actor, Role.ADMIN)
        policy = self._repository.get_for_update(policy_id)
        if policy is None:
            raise QualityGatePolicyNotFoundError(policy_id)

        previous_status = policy.status
        policy.status = QualityGatePolicyStatus.DISABLED
        self._session.flush()
        AuditCommandService(self._session).record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.QUALITY_GATE_POLICY_DISABLED,
                actor_id=actor.actor_id,
                target_type="quality_gate_policy",
                target_id=policy.id,
                details={
                    "policy_key": policy.policy_key,
                    "version": policy.version,
                    "previous_status": previous_status.value,
                    "status": policy.status.value,
                },
            )
        )
        return _to_snapshot(policy)


class QualityGatePolicyQueryService:
    def __init__(self, session: Session) -> None:
        self._repository = QualityGatePolicyRepository(session)

    def get_policy(self, policy_id: uuid.UUID) -> QualityGatePolicySnapshot | None:
        policy = self._repository.get(policy_id)
        return None if policy is None else _to_snapshot(policy)

    def require_policy(self, policy_id: uuid.UUID) -> QualityGatePolicySnapshot:
        policy = self.get_policy(policy_id)
        if policy is None:
            raise QualityGatePolicyNotFoundError(policy_id)
        return policy

    def require_active_policy(self, policy_id: uuid.UUID) -> QualityGatePolicySnapshot:
        policy = self.require_policy(policy_id)
        if policy.status is not QualityGatePolicyStatus.ACTIVE:
            raise QualityGatePolicyDisabledError(policy_id)
        return policy

    def find_exact(self, policy_key: str, version: str) -> QualityGatePolicySnapshot | None:
        policy = self._repository.find_exact(policy_key, version)
        return None if policy is None else _to_snapshot(policy)

    def list_policies(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[QualityGatePolicySnapshot, ...]:
        if type(limit) is not int or not (1 <= limit <= 1000):
            raise ValueError("limit must be an integer between 1 and 1000")
        if type(offset) is not int or not (0 <= offset <= 2_147_483_647):
            raise ValueError("offset must be an integer between 0 and 2147483647")
        rows = self._repository.list_policies(limit=limit, offset=offset)
        return tuple(_to_snapshot(row) for row in rows)


class EvaluationCommandService:
    """Flush-only evaluation and Quality Gate commands; callers own commit/rollback.

    Callers (such as ModelEvaluationCoordinator) own Workflow state checks, actor
    authorization, Workflow-before-EvaluationRun lock ordering, and detached plugin
    and LocalArtifactStore execution outside ordinary database transactions.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._run_repo = EvaluationRunRepository(session)
        self._result_repo = EvaluationResultRepository(session)
        self._gate_result_repo = QualityGateResultRepository(session)
        self._policy_commands = QualityGatePolicyCommandService(session)
        self._policy_query = QualityGatePolicyQueryService(session)
        self._dataset_query = DatasetQueryService(session)
        self._model_query = ModelLifecycleQueryService(session)
        self._plugin_query = PluginRegistryQueryService(session)

    def create_evaluation_run(self, command: CreateEvaluationRunCommand) -> EvaluationRunSnapshot:
        command = CreateEvaluationRunCommand.model_validate(command)
        if self._run_repo.find_by_workflow(command.workflow_id) is not None:
            raise EvaluationConflictError(
                f"Workflow already has an EvaluationRun: {command.workflow_id}"
            )

        self._model_query.require_model_version(command.model_version_id)
        self._dataset_query.require_dataset_version(command.evaluation_dataset_version_id)
        self._plugin_query.require_registration(command.plugin_registration_id)

        if command.prepared_data_artifact_id is not None:
            artifact = self._dataset_query.get_prepared_data_artifact(
                command.prepared_data_artifact_id
            )
            if artifact is None:
                raise EvaluationInputProvenanceError(
                    f"PreparedDataArtifact not found: {command.prepared_data_artifact_id}"
                )
            operation = self._dataset_query.get_preprocessing_operation(
                artifact.preprocessing_operation_id
            )
            if (
                operation is None
                or operation.status is not PreprocessingStatus.SUCCEEDED
                or operation.source_dataset_version_id != command.evaluation_dataset_version_id
            ):
                raise EvaluationInputProvenanceError(
                    "PreparedDataArtifact does not trace to a SUCCEEDED operation on "
                    "the exact evaluation_dataset_version_id"
                )

        run = EvaluationRun(
            id=uuid.uuid4(),
            workflow_id=command.workflow_id,
            model_version_id=command.model_version_id,
            evaluation_dataset_version_id=command.evaluation_dataset_version_id,
            prepared_data_artifact_id=command.prepared_data_artifact_id,
            plugin_registration_id=command.plugin_registration_id,
            evaluation_config=json_object_value(command.evaluation_config),
            status=EvaluationRunStatus.CREATED,
            started_at=None,
            completed_at=None,
            error_info=None,
            metadata_=json_object_value(command.metadata),
        )
        self._run_repo.add(run)
        self._session.flush()
        return to_evaluation_run_snapshot(run)

    def _locked_evaluation_run(
        self, evaluation_run_id: uuid.UUID, allowed: set[EvaluationRunStatus]
    ) -> EvaluationRun:
        run = self._run_repo.get_for_update(evaluation_run_id)
        if run is None:
            raise EvaluationRunNotFoundError(evaluation_run_id)
        if run.status not in allowed:
            raise EvaluationConflictError("EvaluationRun transition conflicts with current status")
        to_evaluation_run_snapshot(run)
        if self._result_repo.find_by_run(evaluation_run_id) is not None:
            raise ValueError("Unfinished EvaluationRun cannot already have an EvaluationResult")
        return run

    def mark_evaluation_running(
        self, command: MarkEvaluationRunningCommand | uuid.UUID
    ) -> EvaluationRunSnapshot:
        checked = (
            MarkEvaluationRunningCommand(evaluation_run_id=command)
            if isinstance(command, uuid.UUID)
            else MarkEvaluationRunningCommand.model_validate(command)
        )
        run = self._locked_evaluation_run(checked.evaluation_run_id, {EvaluationRunStatus.CREATED})
        run.status = EvaluationRunStatus.RUNNING
        run.started_at = datetime.now(UTC)
        self._session.flush()
        return to_evaluation_run_snapshot(run)

    def complete_evaluation(self, command: CompleteEvaluationCommand) -> EvaluationCompletion:
        command = CompleteEvaluationCommand.model_validate(command)
        run = self._locked_evaluation_run(command.evaluation_run_id, {EvaluationRunStatus.RUNNING})
        now = datetime.now(UTC)
        completed_at = max(now, run.started_at) if run.started_at is not None else now

        candidate_run = EvaluationRunSnapshot.model_validate(
            to_evaluation_run_snapshot(run).model_copy(
                update={
                    "status": EvaluationRunStatus.SUCCEEDED,
                    "completed_at": completed_at,
                }
            )
        )
        result_row = EvaluationResult(
            id=uuid.uuid4(),
            evaluation_run_id=run.id,
            metrics={str(key): float(value) for key, value in command.metrics.items()},
            summary=command.summary,
            artifact_refs=[item.model_dump(mode="json") for item in command.artifact_refs],
            created_at=completed_at,
            metadata_=json_object_value(command.output_metadata),
        )
        EvaluationCompletion(
            evaluation_run=candidate_run,
            evaluation_result=to_evaluation_result_snapshot(result_row),
        )

        run.status = EvaluationRunStatus.SUCCEEDED
        run.completed_at = completed_at
        self._result_repo.add(result_row)
        self._session.flush()
        return EvaluationCompletion(
            evaluation_run=to_evaluation_run_snapshot(run),
            evaluation_result=to_evaluation_result_snapshot(result_row),
        )

    def fail_evaluation(self, command: FailEvaluationCommand) -> EvaluationRunSnapshot:
        command = FailEvaluationCommand.model_validate(command)
        run = self._locked_evaluation_run(
            command.evaluation_run_id,
            {EvaluationRunStatus.CREATED, EvaluationRunStatus.RUNNING},
        )
        preparation_codes = {
            EvaluationFailureCode.INPUT_UNAVAILABLE,
            EvaluationFailureCode.MODEL_UNAVAILABLE,
            EvaluationFailureCode.PLUGIN_UNAVAILABLE,
            EvaluationFailureCode.CONTEXT_INVALID,
            EvaluationFailureCode.PREPARATION_FAILED,
        }
        if (
            run.status is EvaluationRunStatus.CREATED
            and command.error_info.code not in preparation_codes
        ):
            raise EvaluationConflictError(
                "Unadmitted EvaluationRun requires a preparation failure code"
            )
        now = datetime.now(UTC)
        completed_at = max(now, run.started_at) if run.started_at is not None else now
        EvaluationRunSnapshot.model_validate(
            to_evaluation_run_snapshot(run).model_copy(
                update={
                    "status": EvaluationRunStatus.FAILED,
                    "completed_at": completed_at,
                    "error_info": command.error_info,
                }
            )
        )
        run.status = EvaluationRunStatus.FAILED
        run.completed_at = completed_at
        run.error_info = command.error_info.model_dump(mode="json")
        self._session.flush()
        return to_evaluation_run_snapshot(run)

    def evaluate_quality_gate(self, command: EvaluateQualityGateCommand) -> QualityGateEvaluation:
        command = EvaluateQualityGateCommand.model_validate(command)
        result_row = self._result_repo.get_for_update(command.evaluation_result_id)
        if result_row is None:
            raise EvaluationResultNotFoundError(command.evaluation_result_id)

        run_row = self._run_repo.get(result_row.evaluation_run_id)
        if run_row is None:
            raise QualityGateTechnicalError(
                "EvaluationResult is missing its producing EvaluationRun"
            )
        try:
            run_snapshot = to_evaluation_run_snapshot(run_row)
            result_snapshot = to_evaluation_result_snapshot(result_row)
            EvaluationCompletion(
                evaluation_run=run_snapshot,
                evaluation_result=result_snapshot,
            )
        except (ValidationError, ValueError, TypeError) as exc:
            raise QualityGateTechnicalError(
                "Persisted EvaluationResult evidence is invalid"
            ) from exc

        if self._gate_result_repo.find_by_evaluation_result(result_snapshot.id) is not None:
            raise DuplicateQualityGateResultError(result_snapshot.id)

        try:
            policy = self._policy_query.require_active_policy(command.quality_gate_policy_id)
        except (QualityGatePolicyNotFoundError, QualityGatePolicyDisabledError):
            raise
        except (ValidationError, ValueError, TypeError) as exc:
            raise QualityGateTechnicalError(
                "Persisted QualityGatePolicy definition is invalid"
            ) from exc

        decision, evaluated_conditions = QualityGateEvaluator.evaluate(
            result_snapshot.metrics, policy
        )
        gate_row = QualityGateResult(
            id=uuid.uuid4(),
            evaluation_result_id=result_snapshot.id,
            quality_gate_policy_id=policy.id,
            decision=decision,
            evaluated_conditions=[item.model_dump(mode="json") for item in evaluated_conditions],
            created_at=datetime.now(UTC),
            metadata_=json_object_value(command.metadata),
        )
        gate_snapshot = to_quality_gate_result_snapshot(gate_row)
        evaluation = QualityGateEvaluation(quality_gate_result=gate_snapshot)
        self._gate_result_repo.add(gate_row)
        self._session.flush()
        return evaluation

    def register_quality_gate_policy(
        self, command: RegisterQualityGatePolicyCommand, actor: ActorContext
    ) -> QualityGatePolicySnapshot:
        return self._policy_commands.register_policy(command, actor)

    def disable_quality_gate_policy(
        self, policy_id: uuid.UUID, actor: ActorContext
    ) -> QualityGatePolicySnapshot:
        return self._policy_commands.disable_policy(policy_id, actor)


class EvaluationQueryService:
    def __init__(self, session: Session) -> None:
        self._run_repo = EvaluationRunRepository(session)
        self._gate_result_repo = QualityGateResultRepository(session)
        self._policy_query = QualityGatePolicyQueryService(session)

    @staticmethod
    def _validated_pair(
        run_row: EvaluationRun, result_row: EvaluationResult | None
    ) -> tuple[EvaluationRunSnapshot, EvaluationResultSnapshot | None]:
        run_snapshot = to_evaluation_run_snapshot(run_row)
        if result_row is None:
            if run_snapshot.status is EvaluationRunStatus.SUCCEEDED:
                raise ValueError("SUCCEEDED EvaluationRun is missing its EvaluationResult")
            return run_snapshot, None
        result_snapshot = to_evaluation_result_snapshot(result_row)
        EvaluationCompletion(
            evaluation_run=run_snapshot,
            evaluation_result=result_snapshot,
        )
        return run_snapshot, result_snapshot

    def get_evaluation_run(self, evaluation_run_id: uuid.UUID) -> EvaluationRunSnapshot | None:
        pair = self._run_repo.get_evaluation_evidence(evaluation_run_id=evaluation_run_id)
        return None if pair is None else self._validated_pair(*pair)[0]

    def require_evaluation_run(self, evaluation_run_id: uuid.UUID) -> EvaluationRunSnapshot:
        snapshot = self.get_evaluation_run(evaluation_run_id)
        if snapshot is None:
            raise EvaluationRunNotFoundError(evaluation_run_id)
        return snapshot

    def find_evaluation_run_by_workflow(
        self, workflow_id: uuid.UUID
    ) -> EvaluationRunSnapshot | None:
        pair = self._run_repo.get_evaluation_evidence(workflow_id=workflow_id)
        return None if pair is None else self._validated_pair(*pair)[0]

    def get_evaluation_result(
        self, evaluation_result_id: uuid.UUID
    ) -> EvaluationResultSnapshot | None:
        pair = self._run_repo.get_evaluation_evidence(evaluation_result_id=evaluation_result_id)
        return None if pair is None else self._validated_pair(*pair)[1]

    def require_evaluation_result(
        self, evaluation_result_id: uuid.UUID
    ) -> EvaluationResultSnapshot:
        snapshot = self.get_evaluation_result(evaluation_result_id)
        if snapshot is None:
            raise EvaluationResultNotFoundError(evaluation_result_id)
        return snapshot

    def find_evaluation_result_by_run(
        self, evaluation_run_id: uuid.UUID
    ) -> EvaluationResultSnapshot | None:
        pair = self._run_repo.get_evaluation_evidence(evaluation_run_id=evaluation_run_id)
        return None if pair is None else self._validated_pair(*pair)[1]

    def get_quality_gate_result(
        self, quality_gate_result_id: uuid.UUID
    ) -> QualityGateResultSnapshot | None:
        row = self._gate_result_repo.get(quality_gate_result_id)
        return None if row is None else to_quality_gate_result_snapshot(row)

    def require_quality_gate_result(
        self, quality_gate_result_id: uuid.UUID
    ) -> QualityGateResultSnapshot:
        snapshot = self.get_quality_gate_result(quality_gate_result_id)
        if snapshot is None:
            raise QualityGateResultNotFoundError(quality_gate_result_id)
        return snapshot

    def find_quality_gate_result_by_evaluation_result(
        self, evaluation_result_id: uuid.UUID
    ) -> QualityGateResultSnapshot | None:
        row = self._gate_result_repo.find_by_evaluation_result(evaluation_result_id)
        return None if row is None else to_quality_gate_result_snapshot(row)

    def get_quality_gate_policy(self, policy_id: uuid.UUID) -> QualityGatePolicySnapshot | None:
        return self._policy_query.get_policy(policy_id)

    def require_quality_gate_policy(self, policy_id: uuid.UUID) -> QualityGatePolicySnapshot:
        return self._policy_query.require_policy(policy_id)

    def require_active_quality_gate_policy(self, policy_id: uuid.UUID) -> QualityGatePolicySnapshot:
        return self._policy_query.require_active_policy(policy_id)
