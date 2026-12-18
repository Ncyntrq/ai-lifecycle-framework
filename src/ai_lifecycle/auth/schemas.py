"""Frozen Pydantic DTOs for authentication and user administration."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from ai_lifecycle.common.authorization import Role

NonBlankUserStr = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
NonBlankEmailStr = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=3, max_length=255)
]
NonBlankNameStr = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)
]


class UserSnapshot(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: uuid.UUID
    username: str
    email: str
    display_name: str
    roles: frozenset[Role]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class CreateUserCommand(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    username: NonBlankUserStr
    email: NonBlankEmailStr
    display_name: NonBlankNameStr
    password: str = Field(min_length=8, max_length=256)
    roles: frozenset[Role] = Field(min_length=1)
    is_active: bool = True


class UpdateUserCommand(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    display_name: NonBlankNameStr | None = None
    roles: frozenset[Role] | None = Field(default=None, min_length=1)
    is_active: bool | None = None
    password: str | None = Field(default=None, min_length=8, max_length=256)


class LoginCommand(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    username: NonBlankUserStr
    password: str = Field(min_length=1, max_length=256)


class TokenPayload(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    user_id: uuid.UUID
    username: str
    roles: tuple[Role, ...]
    iat: int
    exp: int
