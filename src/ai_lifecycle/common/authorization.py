import uuid
from dataclasses import dataclass
from enum import StrEnum


class Role(StrEnum):
    ML_ENGINEER = "ML_ENGINEER"
    REVIEWER = "REVIEWER"
    ADMIN = "ADMIN"


@dataclass(frozen=True, slots=True)
class ActorContext:
    actor_id: uuid.UUID
    roles: frozenset[Role]


class AuthorizationError(Exception):
    def __init__(self, required_role: Role) -> None:
        super().__init__(f"Required role: {required_role}")


def require_role(actor: ActorContext, required_role: Role) -> None:
    if required_role not in actor.roles:
        raise AuthorizationError(required_role)
