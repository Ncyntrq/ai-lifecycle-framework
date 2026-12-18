"""FastAPI router for authentication and user administration.

Preserves the architecture rule:
API routers NEVER import .models, .repository, or sqlalchemy.
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status

from ai_lifecycle.api.dependencies import (
    get_auth_command_service,
    get_auth_query_service,
    get_current_actor,
)
from ai_lifecycle.api.schemas import (
    CreateUserRequest,
    LoginRequest,
    LoginResponse,
    UpdateUserRequest,
    UserResponse,
)
from ai_lifecycle.auth import (
    AuthCommandService,
    AuthQueryService,
    CreateUserCommand,
    UpdateUserCommand,
    UserSnapshot,
    create_access_token,
    validate_jwt_secret,
)
from ai_lifecycle.common.authorization import ActorContext, Role, require_role
from ai_lifecycle.infrastructure.config import get_settings

auth_router = APIRouter(prefix="/auth", tags=["auth"])
users_router = APIRouter(prefix="/users", tags=["users"])


def _to_user_response(user: UserSnapshot) -> UserResponse:
    return UserResponse(
        id=user.id,
        username=user.username,
        email=user.email,
        display_name=user.display_name,
        roles=sorted(user.roles, key=lambda r: r.value),
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@auth_router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    response_model=LoginResponse,
)
def login(
    request: LoginRequest,
    response: Response,
    auth_commands: Annotated[AuthCommandService, Depends(get_auth_command_service)],
) -> LoginResponse:
    """Authenticate username/password and issue signed JWT cookie + bearer token."""
    settings = get_settings()
    secret = validate_jwt_secret(settings.auth_jwt_secret)
    user = auth_commands.authenticate(request.username, request.password)
    token = create_access_token(
        user_id=user.id,
        username=user.username,
        roles=user.roles,
        secret=secret,
        ttl_minutes=settings.auth_token_ttl_minutes,
    )
    response.set_cookie(
        key=settings.auth_cookie_name,
        value=token,
        max_age=settings.auth_token_ttl_minutes * 60,
        httponly=True,
        samesite="lax",
        secure=settings.auth_cookie_secure,
        path="/",
    )
    return LoginResponse(user=_to_user_response(user), access_token=token)


@auth_router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
)
def logout(response: Response) -> dict[str, str]:
    """Clear the authentication cookie."""
    settings = get_settings()
    response.delete_cookie(key=settings.auth_cookie_name, path="/")
    return {"status": "logged_out"}


@auth_router.get(
    "/me",
    status_code=status.HTTP_200_OK,
    response_model=UserResponse,
)
def get_me(
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    auth_queries: Annotated[AuthQueryService, Depends(get_auth_query_service)],
) -> UserResponse:
    """Return the currently authenticated user profile."""
    settings = get_settings()
    if settings.auth_mode == "gateway_headers":
        user = auth_queries.get_user(actor.actor_id)
        if user is not None:
            return _to_user_response(user)
        return UserResponse(
            id=actor.actor_id,
            username=f"gateway-{str(actor.actor_id)[:8]}",
            email=f"{actor.actor_id}@gateway.local",
            display_name="Gateway Actor",
            roles=sorted(actor.roles, key=lambda r: r.value),
            is_active=True,
        )
    return _to_user_response(auth_queries.require_user(actor.actor_id))


@users_router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=list[UserResponse],
)
def list_users(
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    auth_queries: Annotated[AuthQueryService, Depends(get_auth_query_service)],
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
) -> list[UserResponse]:
    """List user accounts (ADMIN only)."""
    require_role(actor, Role.ADMIN)
    return [_to_user_response(u) for u in auth_queries.list_users(limit=limit, offset=offset)]


@users_router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=UserResponse,
)
def create_user(
    request: CreateUserRequest,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    auth_commands: Annotated[AuthCommandService, Depends(get_auth_command_service)],
) -> UserResponse:
    """Create a new user account with assigned roles (ADMIN only)."""
    command = CreateUserCommand(
        username=request.username,
        email=request.email,
        display_name=request.display_name,
        password=request.password,
        roles=frozenset(request.roles),
        is_active=request.is_active,
    )
    return _to_user_response(auth_commands.create_user(command, actor))


@users_router.patch(
    "/{user_id}",
    status_code=status.HTTP_200_OK,
    response_model=UserResponse,
)
def update_user(
    user_id: uuid.UUID,
    request: UpdateUserRequest,
    actor: Annotated[ActorContext, Depends(get_current_actor)],
    auth_commands: Annotated[AuthCommandService, Depends(get_auth_command_service)],
) -> UserResponse:
    """Update a user's display name, roles, password, or active status (ADMIN only)."""
    command = UpdateUserCommand(
        display_name=request.display_name,
        roles=frozenset(request.roles) if request.roles is not None else None,
        is_active=request.is_active,
        password=request.password,
    )
    return _to_user_response(auth_commands.update_user(user_id, command, actor))
