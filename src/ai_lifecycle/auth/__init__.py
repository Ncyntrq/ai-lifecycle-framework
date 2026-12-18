"""Public Auth interfaces; persistence models stay module-local."""

from ai_lifecycle.auth.errors import (
    AuthenticationRequiredError,
    AuthError,
    DuplicateUserError,
    InvalidAuthConfigError,
    InvalidCredentialsError,
    SelfModificationForbiddenError,
    UserInactiveError,
    UserNotFoundError,
)
from ai_lifecycle.auth.schemas import (
    CreateUserCommand,
    LoginCommand,
    TokenPayload,
    UpdateUserCommand,
    UserSnapshot,
)
from ai_lifecycle.auth.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    validate_jwt_secret,
    verify_password,
)
from ai_lifecycle.auth.service import AuthCommandService, AuthQueryService

__all__ = [
    "AuthCommandService",
    "AuthError",
    "AuthQueryService",
    "AuthenticationRequiredError",
    "CreateUserCommand",
    "DuplicateUserError",
    "InvalidAuthConfigError",
    "InvalidCredentialsError",
    "LoginCommand",
    "SelfModificationForbiddenError",
    "TokenPayload",
    "UpdateUserCommand",
    "UserInactiveError",
    "UserNotFoundError",
    "UserSnapshot",
    "create_access_token",
    "decode_access_token",
    "hash_password",
    "validate_jwt_secret",
    "verify_password",
]
