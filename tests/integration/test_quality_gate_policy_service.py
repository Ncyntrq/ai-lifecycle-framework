import uuid
from typing import Any

import pytest
from pydantic import ValidationError
from sqlalchemy import delete, select
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import ActorContext, AuthorizationError, Role
from ai_lifecycle.domain_contract import (
    CombinationRule,
    ComparisonOperator,
    PluginCapability,
    QualityGateCondition,
)
from ai_lifecycle.evaluation import (
    DuplicateQualityGatePolicyError,
    QualityGatePolicyCommandService,
    QualityGatePolicyDisabledError,
    QualityGatePolicyNotFoundError,
    QualityGatePolicyQueryService,
    QualityGatePolicyStatus,
    RegisterQualityGatePolicyCommand,
)
from ai_lifecycle.evaluation.models import QualityGatePolicy
from database_target_guard import get_test_engine as get_engine
from ai_lifecycle.plugin_management.artifact_integrity import LocalPluginArtifactHasher
from ai_lifecycle.plugin_management.errors import PluginRegistrationNotFoundError
from ai_lifecycle.plugin_management.models import PluginRegistration
from ai_lifecycle.plugin_management.schemas import RegisterPluginCommand
from ai_lifecycle.plugin_management.service import PluginRegistryCommandService


def make_actor(role: Role = Role.ADMIN) -> ActorContext:
    return ActorContext(actor_id=uuid.uuid4(), roles=frozenset({role}))


def make_command(
    *, version: str = "1.0", threshold: float = 0.9, source_id: uuid.UUID | None = None
) -> RegisterQualityGatePolicyCommand:
    return RegisterQualityGatePolicyCommand(
        policy_key="demo-default",
        version=version,
        source_plugin_registration_id=source_id,
        conditions=(
            QualityGateCondition(
                metric="accuracy",
                operator=ComparisonOperator.GREATER_THAN_OR_EQUAL,
                threshold=threshold,
            ),
        ),
        metadata={"domain": {"name": "demo"}},
    )


def register_source_plugin(session: Session, actor: ActorContext) -> uuid.UUID:
    artifact_ref = "python://ai_lifecycle_plugins.fake_demo:plugin"
    registered = PluginRegistryCommandService(session).register_plugin(
        RegisterPluginCommand(
            plugin_id="fake-demo",
            version="1.0.0",
            name="Deterministic Fake Demo Plugin",
            domain_type="test",
            capabilities=frozenset(PluginCapability),
            artifact_ref=artifact_ref,
            artifact_hash=LocalPluginArtifactHasher().hash_reference(artifact_ref),
        ),
        actor,
    )
    return registered.id


def test_active_registration_and_exact_lookup(db_session: Session) -> None:
    actor = make_actor()
    command = make_command()
    registered = QualityGatePolicyCommandService(db_session).register_policy(command, actor)
    query = QualityGatePolicyQueryService(db_session)

    assert registered.status is QualityGatePolicyStatus.ACTIVE
    assert registered.created_by == actor.actor_id
    assert registered.created_at.tzinfo is not None
    assert registered.source_plugin_registration_id is None
    assert registered.conditions == command.conditions
    assert registered.combination_rule is CombinationRule.ALL
    assert registered.metadata == command.metadata
    assert query.get_policy(registered.id) == registered
    assert query.require_policy(registered.id) == registered
    assert query.require_active_policy(registered.id) == registered
    assert query.find_exact(command.policy_key, command.version) == registered
    assert query.find_exact(command.policy_key, "missing-version") is None


def test_duplicate_identity_rejected_even_when_disabled(db_session: Session) -> None:
    actor = make_actor()
    service = QualityGatePolicyCommandService(db_session)
    command = make_command()
    registered = service.register_policy(command, actor)
    service.disable_policy(registered.id, actor)

    with pytest.raises(DuplicateQualityGatePolicyError):
        service.register_policy(command, actor)
    assert QualityGatePolicyQueryService(db_session).require_policy(registered.id).conditions == (
        command.conditions
    )


def test_versions_remain_independent_and_do_not_overwrite_rules(db_session: Session) -> None:
    actor = make_actor()
    service = QualityGatePolicyCommandService(db_session)
    query = QualityGatePolicyQueryService(db_session)
    first = service.register_policy(make_command(), actor)
    second = service.register_policy(make_command(version="2.0", threshold=0.95), actor)

    assert first.id != second.id
    assert query.find_exact(first.policy_key, "1.0") == first
    assert query.find_exact(second.policy_key, "2.0") == second
    assert query.require_policy(first.id).conditions[0].threshold == 0.9
    assert query.require_policy(second.id).conditions[0].threshold == 0.95


@pytest.mark.parametrize("role", [Role.ML_ENGINEER, Role.REVIEWER])
def test_non_admin_cannot_register_or_disable(db_session: Session, role: Role) -> None:
    service = QualityGatePolicyCommandService(db_session)
    query = QualityGatePolicyQueryService(db_session)
    actor = make_actor(role)
    with pytest.raises(AuthorizationError):
        service.register_policy(make_command(), actor)
    assert query.find_exact("demo-default", "1.0") is None

    registered = service.register_policy(make_command(), make_actor())
    with pytest.raises(AuthorizationError):
        service.disable_policy(registered.id, actor)
    assert query.require_active_policy(registered.id) == registered


def test_disabled_policy_keeps_history_and_is_ineligible(db_session: Session) -> None:
    actor = make_actor()
    service = QualityGatePolicyCommandService(db_session)
    query = QualityGatePolicyQueryService(db_session)
    registered = service.register_policy(make_command(), actor)
    disabled = service.disable_policy(registered.id, actor)

    assert disabled.status is QualityGatePolicyStatus.DISABLED
    assert disabled.model_dump(exclude={"status"}) == registered.model_dump(exclude={"status"})
    assert query.get_policy(registered.id) == disabled
    assert query.require_policy(registered.id) == disabled
    assert query.find_exact(registered.policy_key, registered.version) == disabled
    with pytest.raises(QualityGatePolicyDisabledError):
        query.require_active_policy(registered.id)
    assert service.disable_policy(registered.id, actor) == disabled


def test_missing_policy_queries_and_disable(db_session: Session) -> None:
    missing_id = uuid.uuid4()
    query = QualityGatePolicyQueryService(db_session)
    assert query.get_policy(missing_id) is None
    for require in [query.require_policy, query.require_active_policy]:
        with pytest.raises(QualityGatePolicyNotFoundError):
            require(missing_id)
    with pytest.raises(QualityGatePolicyNotFoundError):
        QualityGatePolicyCommandService(db_session).disable_policy(missing_id, make_actor())


@pytest.mark.parametrize(
    "update",
    [
        {"policy_key": " "},
        {"version": ""},
        {"conditions": ()},
        {
            "conditions": (
                QualityGateCondition(metric=" ", operator=ComparisonOperator.EQUAL, threshold=1),
            )
        },
        {
            "conditions": (
                QualityGateCondition(
                    metric="accuracy", operator=ComparisonOperator.EQUAL, threshold=float("nan")
                ),
            )
        },
        {
            "conditions": (
                QualityGateCondition(
                    metric="accuracy", operator=ComparisonOperator.EQUAL, threshold=float("inf")
                ),
            )
        },
        {
            "conditions": (
                QualityGateCondition(
                    metric="accuracy", operator=ComparisonOperator.EQUAL, threshold=float("-inf")
                ),
            )
        },
        {"combination_rule": "ANY"},
    ],
)
def test_invalid_commands_cannot_bypass_core_validation(
    db_session: Session, update: dict[str, Any]
) -> None:
    # Pydantic model_copy deliberately bypasses validation; the service must still reject it.
    command = make_command().model_copy(update=update)
    with pytest.raises(ValidationError):
        QualityGatePolicyCommandService(db_session).register_policy(command, make_actor())
    assert db_session.scalar(select(QualityGatePolicy.id)) is None


def test_optional_source_plugin_reference_is_validated(db_session: Session) -> None:
    actor = make_actor()
    service = QualityGatePolicyCommandService(db_session)
    missing_id = uuid.uuid4()
    with pytest.raises(PluginRegistrationNotFoundError):
        service.register_policy(make_command(source_id=missing_id), actor)
    assert QualityGatePolicyQueryService(db_session).find_exact("demo-default", "1.0") is None

    source_id = register_source_plugin(db_session, actor)
    registered = service.register_policy(make_command(source_id=source_id), actor)
    assert registered.source_plugin_registration_id == source_id
    assert QualityGatePolicyQueryService(db_session).require_policy(registered.id) == registered


def test_source_plugin_status_does_not_change_policy_provenance(db_session: Session) -> None:
    actor = make_actor()
    source_id = register_source_plugin(db_session, actor)
    PluginRegistryCommandService(db_session).disable_plugin(source_id, actor)
    registered = QualityGatePolicyCommandService(db_session).register_policy(
        make_command(source_id=source_id), actor
    )
    assert registered.source_plugin_registration_id == source_id
    assert (
        QualityGatePolicyQueryService(db_session).require_active_policy(registered.id) == registered
    )


def test_database_rejects_duplicate_policy_identity(db_session: Session) -> None:
    registered = QualityGatePolicyCommandService(db_session).register_policy(
        make_command(), make_actor()
    )
    duplicate = QualityGatePolicy(
        policy_key=registered.policy_key,
        version=registered.version,
        conditions=[condition.model_dump(mode="json") for condition in registered.conditions],
        combination_rule=registered.combination_rule,
        status=registered.status,
        created_by=registered.created_by,
        metadata_={},
    )
    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(duplicate)
            db_session.flush()


def test_database_rejects_dangling_source_plugin_reference(db_session: Session) -> None:
    command = make_command()
    invalid = QualityGatePolicy(
        policy_key=command.policy_key,
        version=command.version,
        source_plugin_registration_id=uuid.uuid4(),
        conditions=[condition.model_dump(mode="json") for condition in command.conditions],
        combination_rule=command.combination_rule,
        status=QualityGatePolicyStatus.ACTIVE,
        created_by=uuid.uuid4(),
        metadata_={},
    )
    with pytest.raises(DBAPIError) as failure:
        with db_session.begin_nested():
            db_session.add(invalid)
            db_session.flush()
    # pg8000 classifies foreign-key violations as ProgrammingError; verify SQLSTATE.
    assert failure.value.orig is not None
    response = failure.value.orig.args[0]
    assert isinstance(response, dict)
    assert response["C"] == "23503"


def test_source_plugin_deletion_is_restricted(db_session: Session) -> None:
    actor = make_actor()
    source_id = register_source_plugin(db_session, actor)
    registered = QualityGatePolicyCommandService(db_session).register_policy(
        make_command(source_id=source_id), actor
    )
    with pytest.raises(DBAPIError) as failure:
        with db_session.begin_nested():
            db_session.execute(delete(PluginRegistration).where(PluginRegistration.id == source_id))
    assert failure.value.orig is not None
    response = failure.value.orig.args[0]
    assert isinstance(response, dict)
    assert response["C"] == "23503"
    assert QualityGatePolicyQueryService(db_session).require_policy(registered.id) == registered


def test_registration_remains_uncommitted_until_caller_decides(db_session: Session) -> None:
    registered = QualityGatePolicyCommandService(db_session).register_policy(
        make_command(), make_actor()
    )
    with Session(get_engine()) as observer:
        assert QualityGatePolicyQueryService(observer).get_policy(registered.id) is None

    db_session.rollback()
    assert QualityGatePolicyQueryService(db_session).get_policy(registered.id) is None


def test_caller_can_rollback_disable_without_losing_policy(db_session: Session) -> None:
    actor = make_actor()
    service = QualityGatePolicyCommandService(db_session)
    registered = service.register_policy(make_command(), actor)
    savepoint = db_session.begin_nested()
    service.disable_policy(registered.id, actor)
    savepoint.rollback()
    assert (
        QualityGatePolicyQueryService(db_session).require_active_policy(registered.id) == registered
    )


def test_metadata_snapshots_do_not_alias_persisted_policy(db_session: Session) -> None:
    command = make_command()
    service = QualityGatePolicyCommandService(db_session)
    registered = service.register_policy(command, make_actor())
    with pytest.raises(TypeError):
        command.metadata["domain"]["name"] = "changed-command"
    with pytest.raises(TypeError):
        registered.metadata["domain"]["name"] = "changed-snapshot"

    historical = QualityGatePolicyQueryService(db_session).require_policy(registered.id)
    assert historical.metadata == {"domain": {"name": "demo"}}
