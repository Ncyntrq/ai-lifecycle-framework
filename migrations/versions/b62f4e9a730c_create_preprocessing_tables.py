"""create preprocessing tables

Revision ID: b62f4e9a730c
Revises: e72a9c418b06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "b62f4e9a730c"
down_revision: str | Sequence[str] | None = "e72a9c418b06"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "preprocessing_operations",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workflow_id", sa.UUID(), nullable=False),
        sa.Column("source_dataset_version_id", sa.UUID(), nullable=False),
        sa.Column("plugin_registration_id", sa.UUID(), nullable=False),
        sa.Column("preprocessing_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "CREATED",
                "RUNNING",
                "SUCCEEDED",
                "FAILED",
                name="preprocessing_status",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_info", postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["workflow_id"], ["workflows.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["source_dataset_version_id"], ["dataset_versions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["plugin_registration_id"], ["plugin_registrations.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workflow_id", name="uq_preprocessing_operations_workflow_id"),
    )
    op.create_table(
        "prepared_data_artifacts",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("preprocessing_operation_id", sa.UUID(), nullable=False),
        sa.Column("artifact_ref", sa.Text(), nullable=False),
        sa.Column("artifact_hash", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["preprocessing_operation_id"], ["preprocessing_operations.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "preprocessing_operation_id",
            name="uq_prepared_data_artifacts_preprocessing_operation_id",
        ),
    )


def downgrade() -> None:
    """Disposable-only roundtrips: this loses ALL new preprocessing evidence."""
    op.drop_table("prepared_data_artifacts")
    op.drop_table("preprocessing_operations")
