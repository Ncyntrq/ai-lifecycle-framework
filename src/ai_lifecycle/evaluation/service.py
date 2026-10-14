import uuid
from copy import deepcopy

from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.evaluation.errors import (
    DuplicateQualityGatePolicyError,
    QualityGatePolicyDisabledError,
    QualityGatePolicyNotFoundError,
)
from ai_lifecycle.evaluation.models import QualityGatePolicy, QualityGatePolicyStatus
from ai_lifecycle.evaluation.repository import QualityGatePolicyRepository
from ai_lifecycle.evaluation.schemas import (
    QualityGatePolicySnapshot,
    RegisterQualityGatePolicyCommand,
)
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
        return _to_snapshot(policy)

    def disable_policy(
        self, policy_id: uuid.UUID, actor: ActorContext
    ) -> QualityGatePolicySnapshot:
        require_role(actor, Role.ADMIN)
        policy = self._repository.get_for_update(policy_id)
        if policy is None:
            raise QualityGatePolicyNotFoundError(policy_id)

        policy.status = QualityGatePolicyStatus.DISABLED
        self._session.flush()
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
