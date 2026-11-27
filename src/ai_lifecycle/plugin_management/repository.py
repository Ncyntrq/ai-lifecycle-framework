import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_lifecycle.plugin_management.models import PluginRegistration


class PluginRegistrationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, registration: PluginRegistration) -> None:
        self._session.add(registration)

    def get(
        self,
        plugin_registration_id: uuid.UUID,
    ) -> PluginRegistration | None:
        return self._session.get(
            PluginRegistration,
            plugin_registration_id,
            populate_existing=True,
        )

    def get_for_update(
        self,
        plugin_registration_id: uuid.UUID,
    ) -> PluginRegistration | None:
        statement = (
            select(PluginRegistration)
            .where(
                PluginRegistration.id == plugin_registration_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        return self._session.scalar(statement)

    def find_exact(
        self,
        plugin_id: str,
        version: str,
    ) -> PluginRegistration | None:
        statement = (
            select(PluginRegistration)
            .where(
                PluginRegistration.plugin_id == plugin_id,
                PluginRegistration.version == version,
            )
            .execution_options(populate_existing=True)
        )

        return self._session.scalar(statement)

    def exists_exact(
        self,
        plugin_id: str,
        version: str,
    ) -> bool:
        return self.find_exact(plugin_id, version) is not None

    def list_registrations(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[PluginRegistration]:
        statement = (
            select(PluginRegistration)
            .order_by(PluginRegistration.registered_at.asc(), PluginRegistration.id.asc())
            .limit(limit)
            .offset(offset)
            .execution_options(populate_existing=True)
        )
        return list(self._session.scalars(statement).all())
