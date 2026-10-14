import uuid

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ai_lifecycle.common.authorization import (
    ActorContext,
    AuthorizationError,
    Role,
)
from ai_lifecycle.dataset.errors import (
    DatasetNotFoundError,
    DatasetVersionNotFoundError,
)
from ai_lifecycle.dataset.models import DatasetVersion
from ai_lifecycle.dataset.schemas import (
    CreateDatasetVersionCommand,
    RegisterDatasetCommand,
)
from ai_lifecycle.dataset.service import (
    DatasetCommandService,
    DatasetQueryService,
)


def make_ml_engineer() -> ActorContext:
    return ActorContext(
        actor_id=uuid.uuid4(),
        roles=frozenset({Role.ML_ENGINEER}),
    )


def make_reviewer() -> ActorContext:
    return ActorContext(
        actor_id=uuid.uuid4(),
        roles=frozenset({Role.REVIEWER}),
    )


def register_dataset(
    session: Session,
    actor: ActorContext,
) -> tuple[DatasetCommandService, uuid.UUID]:
    service = DatasetCommandService(session)

    dataset = service.register_dataset(
        RegisterDatasetCommand(
            name="tn-mammo",
            description="Breast imaging dataset",
            metadata={"domain": "medical-imaging"},
        ),
        actor,
    )

    return service, dataset.id


def test_register_dataset_and_query_exact_dataset(
    db_session: Session,
) -> None:
    actor = make_ml_engineer()
    command_service = DatasetCommandService(db_session)
    query_service = DatasetQueryService(db_session)

    created = command_service.register_dataset(
        RegisterDatasetCommand(
            name="tn-mammo",
            description="Breast imaging dataset",
            metadata={"domain": "medical-imaging"},
        ),
        actor,
    )

    loaded = query_service.get_dataset(created.id)

    assert loaded == created
    assert loaded.created_by == actor.actor_id
    assert loaded.metadata == {"domain": "medical-imaging"}


def test_dataset_versions_increment_and_exact_lookup(
    db_session: Session,
) -> None:
    actor = make_ml_engineer()
    command_service, dataset_id = register_dataset(db_session, actor)
    query_service = DatasetQueryService(db_session)

    version_1 = command_service.create_dataset_version(
        CreateDatasetVersionCommand(
            dataset_id=dataset_id,
            manifest_ref="manifests/tn-mammo-v1.json",
            content_identity="sha256:v1",
            metadata={"split": "initial"},
        ),
        actor,
    )

    version_2 = command_service.create_dataset_version(
        CreateDatasetVersionCommand(
            dataset_id=dataset_id,
            manifest_ref="manifests/tn-mammo-v2.json",
            content_identity="sha256:v2",
            metadata={"split": "revised"},
        ),
        actor,
    )

    assert version_1.version == 1
    assert version_2.version == 2

    loaded_v1 = query_service.require_dataset_version(version_1.id)
    loaded_v2 = query_service.require_dataset_version(version_2.id)

    assert loaded_v1.id == version_1.id
    assert loaded_v1.version == 1
    assert loaded_v1.content_identity == "sha256:v1"

    assert loaded_v2.id == version_2.id
    assert loaded_v2.version == 2
    assert loaded_v2.content_identity == "sha256:v2"


def test_create_dataset_version_requires_existing_dataset(
    db_session: Session,
) -> None:
    service = DatasetCommandService(db_session)
    actor = make_ml_engineer()
    missing_dataset_id = uuid.uuid4()

    with pytest.raises(DatasetNotFoundError):
        service.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=missing_dataset_id,
                manifest_ref="manifests/missing.json",
                content_identity="sha256:missing",
            ),
            actor,
        )


def test_require_dataset_version_rejects_missing_exact_version(
    db_session: Session,
) -> None:
    query_service = DatasetQueryService(db_session)
    missing_version_id = uuid.uuid4()

    assert query_service.get_dataset_version(missing_version_id) is None

    with pytest.raises(DatasetVersionNotFoundError):
        query_service.require_dataset_version(missing_version_id)


def test_dataset_commands_require_ml_engineer_role(
    db_session: Session,
) -> None:
    reviewer = make_reviewer()
    command_service = DatasetCommandService(db_session)

    with pytest.raises(AuthorizationError):
        command_service.register_dataset(
            RegisterDatasetCommand(
                name="unauthorized",
                description="Must not be registered",
            ),
            reviewer,
        )

    engineer = make_ml_engineer()
    _, dataset_id = register_dataset(db_session, engineer)

    with pytest.raises(AuthorizationError):
        command_service.create_dataset_version(
            CreateDatasetVersionCommand(
                dataset_id=dataset_id,
                manifest_ref="manifests/unauthorized.json",
                content_identity="sha256:unauthorized",
            ),
            reviewer,
        )


def test_database_rejects_duplicate_dataset_version_number(
    db_session: Session,
) -> None:
    actor = make_ml_engineer()
    command_service, dataset_id = register_dataset(db_session, actor)

    version_1 = command_service.create_dataset_version(
        CreateDatasetVersionCommand(
            dataset_id=dataset_id,
            manifest_ref="manifests/v1.json",
            content_identity="sha256:v1",
        ),
        actor,
    )

    duplicate = DatasetVersion(
        dataset_id=dataset_id,
        version=version_1.version,
        manifest_ref="manifests/duplicate.json",
        content_identity="sha256:duplicate",
        created_by=actor.actor_id,
        metadata_={},
    )

    with pytest.raises(IntegrityError):
        with db_session.begin_nested():
            db_session.add(duplicate)
            db_session.flush()
