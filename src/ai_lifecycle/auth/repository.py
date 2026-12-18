"""SQLAlchemy persistence repository for User entities."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ai_lifecycle.auth.models import User


class UserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, user: User) -> None:
        self._session.add(user)

    def get(self, user_id: uuid.UUID) -> User | None:
        return self._session.get(User, user_id)

    def get_for_update(self, user_id: uuid.UUID) -> User | None:
        stmt = select(User).where(User.id == user_id).with_for_update()
        return self._session.scalars(stmt).first()

    def find_by_username(self, username: str) -> User | None:
        stmt = select(User).where(User.username == username)
        return self._session.scalars(stmt).first()

    def find_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return self._session.scalars(stmt).first()

    def list_users(self, *, limit: int = 100, offset: int = 0) -> list[User]:
        stmt = (
            select(User).order_by(User.created_at.asc(), User.id.asc()).limit(limit).offset(offset)
        )
        return list(self._session.scalars(stmt).all())

    def count_users(self) -> int:
        stmt = select(func.count()).select_from(User)
        return int(self._session.scalar(stmt) or 0)
