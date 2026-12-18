"""FastAPI dependency providers for auth, database sessions, and services.

Preserves the architecture rule:
API routers and dependencies NEVER import .models or .repository.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterator
from functools import lru_cache
from http import HTTPStatus
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session

from ai_lifecycle.audit_provenance.provenance import ProvenanceQueryService
from ai_lifecycle.audit_provenance.service import AuditCommandService, AuditQueryService
from ai_lifecycle.auth import (
    AuthCommandService,
    AuthenticationRequiredError,
    AuthQueryService,
    UserInactiveError,
    UserSnapshot,
    decode_access_token,
    validate_jwt_secret,
)
from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.dataset.service import DatasetCommandService, DatasetQueryService
from ai_lifecycle.domain_contract import QualityGatePolicySpec
from ai_lifecycle.evaluation.service import (
    QualityGatePolicyCommandService,
    QualityGatePolicyQueryService,
)
from ai_lifecycle.human_review.service import (
    HumanReviewCommandService,
    HumanReviewQueryService,
)
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.infrastructure.database import (
    DatabaseReadinessResult,
    check_database_readiness,
    get_session_factory,
)
from ai_lifecycle.infrastructure.local_artifact_store import LocalArtifactStore
from ai_lifecycle.plugin_management.discovery import PluginDiscoveryService
from ai_lifecycle.plugin_management.resolver import resolve_recommended_policy
from ai_lifecycle.plugin_management.schemas import PluginRegistrationSnapshot
from ai_lifecycle.plugin_management.service import (
    PluginRegistryCommandService,
    PluginRegistryQueryService,
)
from ai_lifecycle.workflow.evaluation import ModelEvaluationCoordinator
from ai_lifecycle.workflow.jobs import WorkflowJobService
from ai_lifecycle.workflow.orchestrator import WorkflowOrchestrator
from ai_lifecycle.workflow.preprocessing import SourcePreprocessingCoordinator
from ai_lifecycle.workflow.review import HumanReviewCoordinator
from ai_lifecycle.workflow.service import (
    WorkflowCommandService,
    WorkflowQueryService,
)
from ai_lifecycle.workflow.training import ModelTrainingCoordinator
from ai_lifecycle.workflow.validation import DomainValidationCoordinator


def get_jwt_user_lookup() -> Callable[[uuid.UUID], UserSnapshot | None]:
    """Provide lazy single-user lookup for JWT authentication mode."""

    def _lookup(user_id: uuid.UUID) -> UserSnapshot | None:
        with get_session_factory()() as session:
            try:
                return AuthQueryService(session).get_user(user_id)
            finally:
                session.rollback()

    return _lookup


def _extract_jwt_token(request: Request, cookie_name: str) -> str | None:
    cookie_token = request.cookies.get(cookie_name)
    if cookie_token and cookie_token.strip():
        return cookie_token.strip()
    auth_header = request.headers.get("Authorization")
    if auth_header:
        scheme, _, value = auth_header.strip().partition(" ")
        if scheme.lower() == "bearer" and value.strip():
            return value.strip()
    return None


def get_current_actor(
    request: Request,
    user_lookup: Annotated[
        Callable[[uuid.UUID], UserSnapshot | None], Depends(get_jwt_user_lookup)
    ],
    x_actor_id: Annotated[str | None, Header(alias="X-Actor-Id")] = None,
    x_actor_roles: Annotated[str | None, Header(alias="X-Actor-Roles")] = None,
) -> ActorContext:
    """Resolve authenticated actor via gateway headers (P0) or signed JWT cookie/bearer."""
    settings = get_settings()
    if settings.auth_mode == "jwt":
        secret = validate_jwt_secret(settings.auth_jwt_secret)
        token = _extract_jwt_token(request, settings.auth_cookie_name)
        if not token:
            raise AuthenticationRequiredError("Authentication required")
        payload = decode_access_token(token, secret=secret)
        user = user_lookup(payload.user_id)
        if user is None:
            raise AuthenticationRequiredError("Authenticated user no longer exists")
        if not user.is_active:
            raise UserInactiveError(f"User account {user.username!r} is inactive")
        return ActorContext(actor_id=user.id, roles=user.roles)

    if not x_actor_id or not x_actor_roles:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail="Missing required authentication headers: X-Actor-Id, X-Actor-Roles",
        )

    try:
        actor_uuid = uuid.UUID(x_actor_id.strip())
    except ValueError as exc:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail=f"Invalid UUID in X-Actor-Id header: {x_actor_id}",
        ) from exc

    roles: set[Role] = set()
    for role_name in x_actor_roles.split(","):
        normalized = role_name.strip()
        if not normalized:
            continue
        try:
            roles.add(Role(normalized))
        except ValueError as exc:
            raise HTTPException(
                status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
                detail=f"Invalid role in X-Actor-Roles header: {role_name}",
            ) from exc

    if not roles:
        raise HTTPException(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            detail="At least one valid Role is required in X-Actor-Roles",
        )

    return ActorContext(actor_id=actor_uuid, roles=frozenset(roles))


def get_db_session(request: Request) -> Iterator[Session]:
    """Yield one DB session per request; commit only on mutating HTTP methods."""
    session_factory = get_session_factory()
    session = session_factory()
    try:
        yield session
        if request.method in ("GET", "HEAD", "OPTIONS"):
            session.rollback()
        else:
            session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_readiness_checker() -> Callable[[], DatabaseReadinessResult]:
    """Provide the injectable database/Alembic readiness check callable."""
    return check_database_readiness


@lru_cache
def get_artifact_store() -> LocalArtifactStore:
    """Provide the configured LocalArtifactStore singleton."""
    settings = get_settings()
    return LocalArtifactStore(settings.artifact_root)


def get_orchestrator() -> WorkflowOrchestrator:
    """Construct a WorkflowOrchestrator with all 5 coordinators."""
    factory = get_session_factory()
    store = get_artifact_store()

    validation_coord = DomainValidationCoordinator(factory)
    preprocessing_coord = SourcePreprocessingCoordinator(factory, store)
    training_coord = ModelTrainingCoordinator(factory, store)
    evaluation_coord = ModelEvaluationCoordinator(factory, store)
    review_coord = HumanReviewCoordinator(factory)

    return WorkflowOrchestrator(
        session_factory=factory,
        validation_coordinator=validation_coord,
        preprocessing_coordinator=preprocessing_coord,
        training_coordinator=training_coord,
        evaluation_coordinator=evaluation_coord,
        human_review_coordinator=review_coord,
        audit_service=AuditCommandService,
    )


# ---------------------------------------------------------------------------
# Service Factory Dependencies
# ---------------------------------------------------------------------------


def get_dataset_command_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> DatasetCommandService:
    return DatasetCommandService(session)


def get_dataset_query_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> DatasetQueryService:
    return DatasetQueryService(session)


def get_plugin_command_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> PluginRegistryCommandService:
    return PluginRegistryCommandService(session)


def get_plugin_query_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> PluginRegistryQueryService:
    return PluginRegistryQueryService(session)


def get_recommended_policy_resolver() -> Callable[
    [PluginRegistrationSnapshot], QualityGatePolicySpec
]:
    """Provide the plugin recommended quality-gate policy resolver."""
    return resolve_recommended_policy


def get_plugin_discovery_service() -> PluginDiscoveryService:
    """Provide the local plugin discovery & inspection service."""
    return PluginDiscoveryService()


def get_quality_gate_policy_command_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> QualityGatePolicyCommandService:
    return QualityGatePolicyCommandService(session)


def get_quality_gate_policy_query_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> QualityGatePolicyQueryService:
    return QualityGatePolicyQueryService(session)


def get_workflow_command_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> WorkflowCommandService:
    return WorkflowCommandService(session)


def get_workflow_query_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> WorkflowQueryService:
    return WorkflowQueryService(session)


def get_human_review_command_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> HumanReviewCommandService:
    return HumanReviewCommandService(session)


def get_human_review_query_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> HumanReviewQueryService:
    return HumanReviewQueryService(session)


def get_provenance_query_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> ProvenanceQueryService:
    return ProvenanceQueryService(session)


def get_audit_command_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> AuditCommandService:
    return AuditCommandService(session)


def get_audit_query_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> AuditQueryService:
    return AuditQueryService(session)


def get_auth_command_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> AuthCommandService:
    return AuthCommandService(session)


def get_auth_query_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> AuthQueryService:
    return AuthQueryService(session)


def get_workflow_job_service(
    session: Annotated[Session, Depends(get_db_session)],
) -> WorkflowJobService:
    return WorkflowJobService(session)
