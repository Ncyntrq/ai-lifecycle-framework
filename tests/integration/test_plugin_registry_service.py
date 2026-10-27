import uuid
from collections.abc import Iterator

import pytest
from database_target_guard import create_test_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import (
    ActorContext,
    AuthorizationError,
    Role,
)
from ai_lifecycle.domain_contract import PluginCapability
from ai_lifecycle.plugin_management.artifact_integrity import (
    LocalPluginArtifactHasher,
)
from ai_lifecycle.plugin_management.errors import (
    DuplicatePluginVersionError,
)
from ai_lifecycle.plugin_management.models import (
    PluginRegistration,
    PluginStatus,
    PluginValidationStatus,
)
from ai_lifecycle.plugin_management.schemas import RegisterPluginCommand
from ai_lifecycle.plugin_management.service import (
    PluginRegistryCommandService,
    PluginRegistryQueryService,
)

ARTIFACT_REF = "python://ai_lifecycle_plugins.fake_demo:plugin"

CAPABILITIES = frozenset(
    {
        PluginCapability.VALIDATION,
        PluginCapability.PREPROCESSING,
        PluginCapability.TRAINING,
        PluginCapability.EVALUATION,
        PluginCapability.QUALITY_GATE_POLICY,
    }
)


@pytest.fixture
def session() -> Iterator[Session]:
    engine = create_test_engine(pool_pre_ping=True)
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection)

    try:
        yield session
    finally:
        session.close()

        if transaction.is_active:
            transaction.rollback()

        connection.close()
        engine.dispose()


def make_actor(role: Role) -> ActorContext:
    return ActorContext(
        actor_id=uuid.uuid4(),
        roles=frozenset({role}),
    )


def make_command() -> RegisterPluginCommand:
    artifact_hash = LocalPluginArtifactHasher().hash_reference(ARTIFACT_REF)

    return RegisterPluginCommand(
        plugin_id="fake-demo",
        version="1.0.0",
        name="Deterministic Fake Demo Plugin",
        domain_type="test",
        capabilities=CAPABILITIES,
        artifact_ref=ARTIFACT_REF,
        artifact_hash=artifact_hash,
        registration_metadata={
            "purpose": "integration-test",
        },
    )


def test_admin_registers_valid_active_plugin(
    session: Session,
) -> None:
    actor = make_actor(Role.ADMIN)
    command_service = PluginRegistryCommandService(session)
    query_service = PluginRegistryQueryService(session)

    registered = command_service.register_plugin(
        make_command(),
        actor,
    )

    assert registered.plugin_id == "fake-demo"
    assert registered.version == "1.0.0"
    assert registered.validation_status is PluginValidationStatus.VALID
    assert registered.status is PluginStatus.ACTIVE
    assert registered.registered_by == actor.actor_id

    exact = query_service.find_exact(
        "fake-demo",
        "1.0.0",
    )

    assert exact is not None
    assert exact.id == registered.id
    assert exact.plugin_id == registered.plugin_id
    assert exact.version == registered.version


def test_duplicate_exact_plugin_version_is_rejected(
    session: Session,
) -> None:
    actor = make_actor(Role.ADMIN)
    service = PluginRegistryCommandService(session)
    command = make_command()

    service.register_plugin(command, actor)

    with pytest.raises(DuplicatePluginVersionError):
        service.register_plugin(command, actor)


def test_non_admin_cannot_register_plugin(
    session: Session,
) -> None:
    actor = make_actor(Role.ML_ENGINEER)
    command_service = PluginRegistryCommandService(session)
    query_service = PluginRegistryQueryService(session)

    with pytest.raises(AuthorizationError):
        command_service.register_plugin(
            make_command(),
            actor,
        )

    assert (
        query_service.find_exact(
            "fake-demo",
            "1.0.0",
        )
        is None
    )


def test_non_admin_cannot_change_plugin_status(
    session: Session,
) -> None:
    admin = make_actor(Role.ADMIN)
    non_admin = make_actor(Role.ML_ENGINEER)
    command_service = PluginRegistryCommandService(session)
    query_service = PluginRegistryQueryService(session)

    registered = command_service.register_plugin(
        make_command(),
        admin,
    )

    with pytest.raises(AuthorizationError):
        command_service.disable_plugin(
            registered.id,
            non_admin,
        )

    still_active = query_service.require_registration(registered.id)

    assert still_active.status is PluginStatus.ACTIVE

    command_service.disable_plugin(
        registered.id,
        admin,
    )

    with pytest.raises(AuthorizationError):
        command_service.enable_plugin(
            registered.id,
            non_admin,
        )

    still_disabled = query_service.require_registration(registered.id)

    assert still_disabled.status is PluginStatus.DISABLED


def test_disabled_plugin_remains_historically_queryable_and_can_be_reenabled(
    session: Session,
) -> None:
    actor = make_actor(Role.ADMIN)
    command_service = PluginRegistryCommandService(session)
    query_service = PluginRegistryQueryService(session)

    registered = command_service.register_plugin(
        make_command(),
        actor,
    )

    disabled = command_service.disable_plugin(
        registered.id,
        actor,
    )

    assert disabled.status is PluginStatus.DISABLED

    historical = query_service.require_registration(registered.id)

    assert historical.id == registered.id
    assert historical.status is PluginStatus.DISABLED

    exact = query_service.find_exact(
        "fake-demo",
        "1.0.0",
    )

    assert exact is not None
    assert exact.id == registered.id
    assert exact.status is PluginStatus.DISABLED

    enabled = command_service.enable_plugin(
        registered.id,
        actor,
    )

    assert enabled.status is PluginStatus.ACTIVE


def test_database_rejects_duplicate_release_identity(
    session: Session,
) -> None:
    actor = make_actor(Role.ADMIN)
    service = PluginRegistryCommandService(session)

    registered = service.register_plugin(
        make_command(),
        actor,
    )

    duplicate = PluginRegistration(
        plugin_id=registered.plugin_id,
        version=registered.version,
        name=registered.name,
        domain_type=registered.domain_type,
        capabilities=sorted(capability.value for capability in registered.capabilities),
        artifact_ref=registered.artifact_ref,
        artifact_hash=registered.artifact_hash,
        registration_metadata=dict(registered.registration_metadata),
        validation_status=PluginValidationStatus.VALID,
        status=PluginStatus.ACTIVE,
        registered_by=actor.actor_id,
    )

    session.add(duplicate)

    with pytest.raises(IntegrityError):
        session.flush()
