"""Public authentication and user administration services."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from ai_lifecycle.auth.errors import (
    DuplicateUserError,
    InvalidCredentialsError,
    SelfModificationForbiddenError,
    UserInactiveError,
    UserNotFoundError,
)
from ai_lifecycle.auth.models import User
from ai_lifecycle.auth.repository import UserRepository
from ai_lifecycle.auth.schemas import CreateUserCommand, UpdateUserCommand, UserSnapshot
from ai_lifecycle.auth.security import hash_password, verify_password
from ai_lifecycle.common.authorization import ActorContext, Role, require_role


def _to_snapshot(user: User) -> UserSnapshot:
    return UserSnapshot(
        id=user.id,
        username=user.username,
        email=user.email,
        display_name=user.display_name,
        roles=frozenset(Role(r) for r in user.roles),
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


class AuthCommandService:
    """Flush-only user management and authentication commands; caller owns commit."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._repository = UserRepository(session)

    def _create_user_internal(self, command: CreateUserCommand) -> UserSnapshot:
        normalized_username = command.username.strip().lower()
        normalized_email = command.email.strip().lower()

        if self._repository.find_by_username(normalized_username) is not None:
            raise DuplicateUserError("username", normalized_username)
        if self._repository.find_by_email(normalized_email) is not None:
            raise DuplicateUserError("email", normalized_email)

        now = datetime.now(UTC)
        user = User(
            id=uuid.uuid4(),
            username=normalized_username,
            email=normalized_email,
            display_name=command.display_name.strip(),
            password_hash=hash_password(command.password),
            roles=sorted(role.value for role in command.roles),
            is_active=command.is_active,
            created_at=now,
            updated_at=now,
        )
        self._repository.add(user)
        self._session.flush()
        return _to_snapshot(user)

    def bootstrap_admin(
        self,
        *,
        username: str,
        email: str,
        display_name: str,
        password: str,
    ) -> UserSnapshot:
        """Create an initial ADMIN account via CLI bootstrap."""
        command = CreateUserCommand(
            username=username,
            email=email,
            display_name=display_name,
            password=password,
            roles=frozenset({Role.ADMIN}),
            is_active=True,
        )
        return self._create_user_internal(command)

    def create_user(self, command: CreateUserCommand, actor: ActorContext) -> UserSnapshot:
        require_role(actor, Role.ADMIN)
        validated = CreateUserCommand.model_validate(command)
        return self._create_user_internal(validated)

    def update_user(
        self,
        user_id: uuid.UUID,
        command: UpdateUserCommand,
        actor: ActorContext,
    ) -> UserSnapshot:
        require_role(actor, Role.ADMIN)
        validated = UpdateUserCommand.model_validate(command)
        user = self._repository.get_for_update(user_id)
        if user is None:
            raise UserNotFoundError(user_id)

        if user.id == actor.actor_id:
            if validated.is_active is False:
                raise SelfModificationForbiddenError(
                    "Administrators cannot deactivate their own account"
                )
            if validated.roles is not None and Role.ADMIN not in validated.roles:
                raise SelfModificationForbiddenError(
                    "Administrators cannot remove ADMIN from their own account"
                )

        if validated.display_name is not None:
            user.display_name = validated.display_name
        if validated.roles is not None:
            user.roles = sorted(role.value for role in validated.roles)
        if validated.is_active is not None:
            user.is_active = validated.is_active
        if validated.password is not None:
            user.password_hash = hash_password(validated.password)
        user.updated_at = datetime.now(UTC)

        self._session.flush()
        return _to_snapshot(user)

    def authenticate(self, username: str, password: str) -> UserSnapshot:
        normalized = username.strip().lower()
        if not normalized or not password:
            raise InvalidCredentialsError("Invalid username or password")
        user = self._repository.find_by_username(normalized)
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsError("Invalid username or password")
        if not user.is_active:
            raise UserInactiveError(f"User account {normalized!r} is inactive")
        return _to_snapshot(user)


class AuthQueryService:
    """Read-only user lookup service."""

    def __init__(self, session: Session) -> None:
        self._repository = UserRepository(session)

    def get_user(self, user_id: uuid.UUID) -> UserSnapshot | None:
        user = self._repository.get(user_id)
        return None if user is None else _to_snapshot(user)

    def require_user(self, user_id: uuid.UUID) -> UserSnapshot:
        snap = self.get_user(user_id)
        if snap is None:
            raise UserNotFoundError(user_id)
        return snap

    def list_users(self, *, limit: int = 100, offset: int = 0) -> tuple[UserSnapshot, ...]:
        if type(limit) is not int or not (1 <= limit <= 1000):
            raise ValueError("limit must be an integer between 1 and 1000")
        if type(offset) is not int or not (0 <= offset <= 2_147_483_647):
            raise ValueError("offset must be an integer between 0 and 2147483647")
        return tuple(
            _to_snapshot(u) for u in self._repository.list_users(limit=limit, offset=offset)
        )
