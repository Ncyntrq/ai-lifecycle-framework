import uuid
from collections.abc import Iterator

import pytest
from database_target_guard import create_test_engine
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, Role
from ai_lifecycle.domain_contract import (
    EvaluationCapability,
    PluginCapability,
    TrainingCapability,
)
from ai_lifecycle.plugin_management.artifact_integrity import (
    LocalPluginArtifactHasher,
)
from ai_lifecycle.plugin_management.errors import (
    PluginArtifactIntegrityError,
    PluginResolutionError,
    PluginVersionNotFoundError,
)
from ai_lifecycle.plugin_management.models import PluginRegistration
from ai_lifecycle.plugin_management.resolver import PluginResolver
from ai_lifecycle.plugin_management.schemas import (
    RegisterPluginCommand,
    ResolvePluginCapabilityCommand,
)
from ai_lifecycle.plugin_management.service import (
    PluginRegistryCommandService,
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


def make_admin() -> ActorContext:
    return ActorContext(
        actor_id=uuid.uuid4(),
        roles=frozenset({Role.ADMIN}),
    )


def make_command() -> RegisterPluginCommand:
    return RegisterPluginCommand(
        plugin_id="fake-demo",
        version="1.0.0",
        name="Deterministic Fake Demo Plugin",
        domain_type="test",
        capabilities=CAPABILITIES,
        artifact_ref=ARTIFACT_REF,
        artifact_hash=LocalPluginArtifactHasher().hash_reference(ARTIFACT_REF),
        registration_metadata={
            "purpose": "resolver-integration-test",
        },
    )


def test_exact_active_plugin_capability_resolves(
    session: Session,
) -> None:
    registry = PluginRegistryCommandService(session)
    registration = registry.register_plugin(
        make_command(),
        make_admin(),
    )

    resolver = PluginResolver(session)

    resolved = resolver.resolve_exact(
        ResolvePluginCapabilityCommand(
            plugin_id="fake-demo",
            version="1.0.0",
            required_capability=PluginCapability.TRAINING,
        )
    )

    assert resolved.plugin_registration_id == registration.id
    assert resolved.plugin_id == "fake-demo"
    assert resolved.version == "1.0.0"
    assert resolved.capability_type is PluginCapability.TRAINING
    assert isinstance(resolved.handle, TrainingCapability)
    assert not isinstance(resolved.handle, EvaluationCapability)
    assert not hasattr(resolved.handle, "evaluate")


def test_missing_exact_version_is_rejected(
    session: Session,
) -> None:
    registry = PluginRegistryCommandService(session)

    registry.register_plugin(
        make_command(),
        make_admin(),
    )

    resolver = PluginResolver(session)

    with pytest.raises(PluginVersionNotFoundError):
        resolver.resolve_exact(
            ResolvePluginCapabilityCommand(
                plugin_id="fake-demo",
                version="9.9.9",
                required_capability=PluginCapability.TRAINING,
            )
        )


def test_disabled_plugin_cannot_start_new_capability(
    session: Session,
) -> None:
    admin = make_admin()
    registry = PluginRegistryCommandService(session)

    registration = registry.register_plugin(
        make_command(),
        admin,
    )

    registry.disable_plugin(
        registration.id,
        admin,
    )

    resolver = PluginResolver(session)

    with pytest.raises(
        PluginResolutionError,
        match="DISABLED",
    ):
        resolver.resolve_exact(
            ResolvePluginCapabilityCommand(
                plugin_id="fake-demo",
                version="1.0.0",
                required_capability=PluginCapability.TRAINING,
            )
        )


def test_undeclared_capability_is_rejected(
    session: Session,
) -> None:
    artifact_ref = "python://ai_lifecycle_plugins.validation_only_demo:plugin"

    command = RegisterPluginCommand(
        plugin_id="validation-only-demo",
        version="1.0.0",
        name="Validation Only Demo Plugin",
        domain_type="test",
        capabilities=frozenset(
            {
                PluginCapability.VALIDATION,
            }
        ),
        artifact_ref=artifact_ref,
        artifact_hash=LocalPluginArtifactHasher().hash_reference(artifact_ref),
        registration_metadata={
            "purpose": "resolver-capability-test",
        },
    )

    registry = PluginRegistryCommandService(session)

    registry.register_plugin(
        command,
        make_admin(),
    )

    resolver = PluginResolver(session)

    with pytest.raises(
        PluginResolutionError,
        match="TRAINING",
    ):
        resolver.resolve_exact(
            ResolvePluginCapabilityCommand(
                plugin_id="validation-only-demo",
                version="1.0.0",
                required_capability=PluginCapability.TRAINING,
            )
        )


def test_artifact_integrity_is_rechecked_during_resolution(
    session: Session,
) -> None:
    registry = PluginRegistryCommandService(session)

    registration = registry.register_plugin(
        make_command(),
        make_admin(),
    )

    persisted = session.get(
        PluginRegistration,
        registration.id,
    )

    assert persisted is not None

    persisted.artifact_hash = "sha256:" + "0" * 64
    session.flush()

    resolver = PluginResolver(session)

    with pytest.raises(PluginArtifactIntegrityError):
        resolver.resolve_exact(
            ResolvePluginCapabilityCommand(
                plugin_id="fake-demo",
                version="1.0.0",
                required_capability=PluginCapability.TRAINING,
            )
        )


def test_reenabled_plugin_can_start_new_capability_again(
    session: Session,
) -> None:
    admin = make_admin()
    registry = PluginRegistryCommandService(session)

    registration = registry.register_plugin(
        make_command(),
        admin,
    )

    registry.disable_plugin(
        registration.id,
        admin,
    )

    resolver = PluginResolver(session)

    with pytest.raises(
        PluginResolutionError,
        match="DISABLED",
    ):
        resolver.resolve_exact(
            ResolvePluginCapabilityCommand(
                plugin_id="fake-demo",
                version="1.0.0",
                required_capability=PluginCapability.TRAINING,
            )
        )

    registry.enable_plugin(
        registration.id,
        admin,
    )

    resolved = resolver.resolve_exact(
        ResolvePluginCapabilityCommand(
            plugin_id="fake-demo",
            version="1.0.0",
            required_capability=PluginCapability.TRAINING,
        )
    )

    assert resolved.plugin_registration_id == registration.id
    assert isinstance(resolved.handle, TrainingCapability)
    assert not isinstance(resolved.handle, EvaluationCapability)
    assert not hasattr(resolved.handle, "evaluate")
