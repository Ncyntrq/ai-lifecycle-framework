"""Public command and query services for append-only AuditEvent persistence."""

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.errors import AuditEventNotFoundError
from ai_lifecycle.audit_provenance.models import AuditEvent
from ai_lifecycle.audit_provenance.repository import AuditEventRepository
from ai_lifecycle.audit_provenance.schemas import (
    AuditEventSnapshot,
    AuditEventType,
    RecordAuditEventCommand,
)
from ai_lifecycle.common.immutable_json import json_object_value


def _to_audit_event_snapshot(event: AuditEvent) -> AuditEventSnapshot:
    return AuditEventSnapshot(
        id=event.id,
        event_type=event.event_type,
        actor_id=event.actor_id,
        occurred_at=event.occurred_at,
        target_type=event.target_type,
        target_id=event.target_id,
        details=event.details,
        metadata=event.metadata_,
    )


class AuditCommandService:
    """Flush-only append command service for AuditEvent; callers own commit/rollback."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._repository = AuditEventRepository(session)

    def record_event(self, command: RecordAuditEventCommand) -> AuditEventSnapshot:
        checked = RecordAuditEventCommand.model_validate(command)
        occurred_at = checked.occurred_at if checked.occurred_at is not None else datetime.now(UTC)
        event = AuditEvent(
            id=uuid.uuid4(),
            event_type=checked.event_type.value,
            actor_id=checked.actor_id,
            occurred_at=occurred_at,
            target_type=checked.target_type,
            target_id=checked.target_id,
            details=json_object_value(checked.details),
            metadata_=json_object_value(checked.metadata),
        )
        snapshot = _to_audit_event_snapshot(event)
        self._repository.add(event)
        self._session.flush()
        return snapshot


class AuditQueryService:
    """Read-only queries for persisted AuditEvent records."""

    def __init__(self, session: Session) -> None:
        self._repository = AuditEventRepository(session)

    def get_event(self, event_id: uuid.UUID) -> AuditEventSnapshot | None:
        row = self._repository.get(event_id)
        return None if row is None else _to_audit_event_snapshot(row)

    def require_event(self, event_id: uuid.UUID) -> AuditEventSnapshot:
        snapshot = self.get_event(event_id)
        if snapshot is None:
            raise AuditEventNotFoundError(event_id)
        return snapshot

    def list_events_by_target(
        self,
        target_type: str,
        target_id: uuid.UUID,
    ) -> tuple[AuditEventSnapshot, ...]:
        normalized_type = target_type.strip()
        if not normalized_type:
            raise ValueError("target_type must be non-blank")
        rows = self._repository.list_by_target(normalized_type, target_id)
        return tuple(_to_audit_event_snapshot(row) for row in rows)

    def list_events(
        self,
        limit: int = 100,
        *,
        target_type: str | None = None,
        event_type: AuditEventType | str | None = None,
        actor_id: uuid.UUID | None = None,
    ) -> tuple[AuditEventSnapshot, ...]:
        if type(limit) is not int or limit < 1:
            raise ValueError("limit must be a positive integer")
        normalized_target_type: str | None = None
        if target_type is not None:
            normalized_target_type = target_type.strip()
            if not normalized_target_type:
                raise ValueError("target_type filter must be non-blank when provided")
        normalized_event_type: str | None = None
        if event_type is not None:
            normalized_event_type = (
                event_type.value if isinstance(event_type, AuditEventType) else event_type.strip()
            )
            if not normalized_event_type:
                raise ValueError("event_type filter must be non-blank when provided")
        rows = self._repository.list_events(
            limit=limit,
            target_type=normalized_target_type,
            event_type=normalized_event_type,
            actor_id=actor_id,
        )
        return tuple(_to_audit_event_snapshot(row) for row in rows)
