import uuid

from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.events import AuditEventType, RecordAuditEventCommand
from ai_lifecycle.audit_provenance.service import AuditCommandService
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.common.immutable_json import json_object_value
from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.plugin_management.errors import (
    DuplicatePluginVersionError,
    InvalidPluginStatusTransitionError,
    PluginRegistrationNotFoundError,
)
from ai_lifecycle.plugin_management.models import (
    PluginRegistration,
    PluginStatus,
    PluginValidationStatus,
)
from ai_lifecycle.plugin_management.registration_validation import (
    PluginRegistrationValidator,
)
from ai_lifecycle.plugin_management.repository import (
    PluginRegistrationRepository,
)
from ai_lifecycle.plugin_management.schemas import (
    PluginRegistrationSnapshot,
    RegisterPluginCommand,
)


def _to_snapshot(
    registration: PluginRegistration,
) -> PluginRegistrationSnapshot:
    return PluginRegistrationSnapshot(
        id=registration.id,
        plugin_id=registration.plugin_id,
        version=registration.version,
        name=registration.name,
        domain_type=registration.domain_type,
        capabilities=frozenset(
            PluginCapability(capability) for capability in registration.capabilities
        ),
        artifact_ref=registration.artifact_ref,
        artifact_hash=registration.artifact_hash,
        registration_metadata=json_object_value(registration.registration_metadata),
        validation_status=registration.validation_status,
        status=registration.status,
        registered_at=registration.registered_at,
        registered_by=registration.registered_by,
    )


class PluginRegistryCommandService:
    def __init__(
        self,
        session: Session,
        validator: PluginRegistrationValidator | None = None,
    ) -> None:
        self._session = session
        self._repository = PluginRegistrationRepository(session)
        self._validator = validator or PluginRegistrationValidator()

    def register_plugin(
        self,
        command: RegisterPluginCommand,
        actor: ActorContext,
    ) -> PluginRegistrationSnapshot:
        require_role(actor, Role.ADMIN)

        if self._repository.exists_exact(
            command.plugin_id,
            command.version,
        ):
            raise DuplicatePluginVersionError(
                command.plugin_id,
                command.version,
            )

        self._validator.validate(command)

        registration = PluginRegistration(
            plugin_id=command.plugin_id,
            version=command.version,
            name=command.name,
            domain_type=command.domain_type,
            capabilities=sorted(capability.value for capability in command.capabilities),
            artifact_ref=command.artifact_ref,
            artifact_hash=command.artifact_hash,
            registration_metadata=json_object_value(command.registration_metadata),
            validation_status=PluginValidationStatus.VALID,
            status=PluginStatus.ACTIVE,
            registered_by=actor.actor_id,
        )

        self._repository.add(registration)
        self._session.flush()
        AuditCommandService(self._session).record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.PLUGIN_REGISTERED,
                actor_id=actor.actor_id,
                target_type="plugin_registration",
                target_id=registration.id,
                details={
                    "plugin_id": registration.plugin_id,
                    "version": registration.version,
                    "domain_type": registration.domain_type,
                    "artifact_hash": registration.artifact_hash,
                },
            )
        )

        return _to_snapshot(registration)

    def disable_plugin(
        self,
        plugin_registration_id: uuid.UUID,
        actor: ActorContext,
    ) -> PluginRegistrationSnapshot:
        require_role(actor, Role.ADMIN)

        registration = self._repository.get_for_update(plugin_registration_id)

        if registration is None:
            raise PluginRegistrationNotFoundError(plugin_registration_id)

        if registration.status is PluginStatus.INVALID:
            raise InvalidPluginStatusTransitionError(
                plugin_registration_id,
                "an INVALID registration may not be disabled",
            )

        previous_status = registration.status
        registration.status = PluginStatus.DISABLED
        self._session.flush()
        AuditCommandService(self._session).record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.PLUGIN_DISABLED,
                actor_id=actor.actor_id,
                target_type="plugin_registration",
                target_id=registration.id,
                details={
                    "plugin_id": registration.plugin_id,
                    "version": registration.version,
                    "previous_status": previous_status.value,
                    "status": registration.status.value,
                },
            )
        )

        return _to_snapshot(registration)

    def enable_plugin(
        self,
        plugin_registration_id: uuid.UUID,
        actor: ActorContext,
    ) -> PluginRegistrationSnapshot:
        require_role(actor, Role.ADMIN)

        registration = self._repository.get_for_update(plugin_registration_id)

        if registration is None:
            raise PluginRegistrationNotFoundError(plugin_registration_id)

        if registration.validation_status is not PluginValidationStatus.VALID:
            raise InvalidPluginStatusTransitionError(
                plugin_registration_id,
                "only a VALID registration may be enabled",
            )

        if registration.status is PluginStatus.INVALID:
            raise InvalidPluginStatusTransitionError(
                plugin_registration_id,
                "an INVALID registration may not be enabled",
            )

        previous_status = registration.status
        registration.status = PluginStatus.ACTIVE
        self._session.flush()
        AuditCommandService(self._session).record_event(
            RecordAuditEventCommand(
                event_type=AuditEventType.PLUGIN_ENABLED,
                actor_id=actor.actor_id,
                target_type="plugin_registration",
                target_id=registration.id,
                details={
                    "plugin_id": registration.plugin_id,
                    "version": registration.version,
                    "previous_status": previous_status.value,
                    "status": registration.status.value,
                },
            )
        )

        return _to_snapshot(registration)


class PluginRegistryQueryService:
    def __init__(self, session: Session) -> None:
        self._repository = PluginRegistrationRepository(session)

    def get_registration(
        self,
        plugin_registration_id: uuid.UUID,
    ) -> PluginRegistrationSnapshot | None:
        registration = self._repository.get(plugin_registration_id)

        if registration is None:
            return None

        return _to_snapshot(registration)

    def require_registration(
        self,
        plugin_registration_id: uuid.UUID,
    ) -> PluginRegistrationSnapshot:
        registration = self.get_registration(plugin_registration_id)

        if registration is None:
            raise PluginRegistrationNotFoundError(plugin_registration_id)

        return registration

    def find_exact(
        self,
        plugin_id: str,
        version: str,
    ) -> PluginRegistrationSnapshot | None:
        registration = self._repository.find_exact(
            plugin_id,
            version,
        )

        if registration is None:
            return None

        return _to_snapshot(registration)

    def list_registrations(
        self,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> tuple[PluginRegistrationSnapshot, ...]:
        if type(limit) is not int or not (1 <= limit <= 1000):
            raise ValueError("limit must be an integer between 1 and 1000")
        if type(offset) is not int or not (0 <= offset <= 2_147_483_647):
            raise ValueError("offset must be an integer between 0 and 2147483647")
        rows = self._repository.list_registrations(limit=limit, offset=offset)
        return tuple(_to_snapshot(row) for row in rows)
