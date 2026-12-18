"""Authentication and user-management domain errors."""

from __future__ import annotations

import uuid


class AuthError(Exception):
    """Base error for the Auth module."""


class AuthenticationRequiredError(AuthError):
    """Caller did not provide valid authentication credentials."""


class InvalidCredentialsError(AuthError):
    """Provided username/password or JWT token is invalid or expired."""


class UserInactiveError(AuthError):
    """Authenticated user account has been deactivated."""


class SelfModificationForbiddenError(AuthError):
    """Administrators cannot deactivate or demote their own account."""


class UserNotFoundError(AuthError):
    def __init__(self, target: uuid.UUID | str) -> None:
        super().__init__(f"User not found: {target}")


class DuplicateUserError(AuthError):
    def __init__(self, field: str, value: str) -> None:
        super().__init__(f"User with {field} {value!r} already exists")


class InvalidAuthConfigError(AuthError):
    """Authentication configuration is incomplete or insecure for the active mode."""
