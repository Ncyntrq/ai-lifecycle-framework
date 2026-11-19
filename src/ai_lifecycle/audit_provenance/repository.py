"""Private persistence repository for AuditEvent records."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.models import AuditEvent


class AuditEventRepository:
    """Append-and-read persistence access for audit_events."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, event: AuditEvent) -> None:
        self._session.add(event)

    def get(self, event_id: uuid.UUID) -> AuditEvent | None:
        return self._session.get(AuditEvent, event_id, populate_existing=True)

    def list_by_target(self, target_type: str, target_id: uuid.UUID) -> list[AuditEvent]:
        statement = (
            select(AuditEvent)
            .where(
                AuditEvent.target_type == target_type,
                AuditEvent.target_id == target_id,
            )
            .order_by(AuditEvent.occurred_at.asc(), AuditEvent.id.asc())
            .execution_options(populate_existing=True)
        )
        return list(self._session.scalars(statement))

    def list_events(
        self,
        *,
        limit: int = 100,
        target_type: str | None = None,
        event_type: str | None = None,
        actor_id: uuid.UUID | None = None,
    ) -> list[AuditEvent]:
        statement = select(AuditEvent)
        if target_type is not None:
            statement = statement.where(AuditEvent.target_type == target_type)
        if event_type is not None:
            statement = statement.where(AuditEvent.event_type == event_type)
        if actor_id is not None:
            statement = statement.where(AuditEvent.actor_id == actor_id)
        statement = (
            statement.order_by(AuditEvent.occurred_at.asc(), AuditEvent.id.asc())
            .limit(limit)
            .execution_options(populate_existing=True)
        )
        return list(self._session.scalars(statement))
