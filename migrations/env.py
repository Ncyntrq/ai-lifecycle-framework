from logging.config import fileConfig
from typing import Any

from alembic import context
from sqlalchemy import create_engine, pool

from ai_lifecycle.audit_provenance import models as audit_models  # noqa: F401
from ai_lifecycle.auth import models as auth_models  # noqa: F401
from ai_lifecycle.dataset import models as dataset_models  # noqa: F401
from ai_lifecycle.evaluation import models as evaluation_models  # noqa: F401
from ai_lifecycle.human_review import models as human_review_models  # noqa: F401
from ai_lifecycle.infrastructure.config import get_settings
from ai_lifecycle.infrastructure.database import Base
from ai_lifecycle.model_lifecycle import models as model_lifecycle_models  # noqa: F401
from ai_lifecycle.plugin_management import models as plugin_models  # noqa: F401
from ai_lifecycle.workflow import models as workflow_models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = Base.metadata


def get_database_url() -> str:
    database_url = get_settings().database_url

    if database_url is None:
        raise RuntimeError("DATABASE_URL is required for Alembic")

    return database_url


def run_migrations_offline() -> None:
    database_url = get_settings().database_url
    configure_kwargs: dict[str, Any] = {
        "target_metadata": target_metadata,
        "literal_binds": True,
        "dialect_opts": {"paramstyle": "named"},
        "compare_type": True,
    }
    if database_url is not None:
        configure_kwargs["url"] = database_url
    else:
        configure_kwargs["dialect_name"] = "postgresql"
    context.configure(**configure_kwargs)

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(
        get_database_url(),
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
