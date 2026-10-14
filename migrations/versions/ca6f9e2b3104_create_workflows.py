"""create workflows

Revision ID: ca6f9e2b3104
Revises: 8bd742c93e10
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "ca6f9e2b3104"
down_revision: str | Sequence[str] | None = "8bd742c93e10"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "workflows",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("source_dataset_version_id", sa.UUID(), nullable=False),
        sa.Column("evaluation_dataset_version_id", sa.UUID(), nullable=False),
        sa.Column("plugin_registration_id", sa.UUID(), nullable=False),
        sa.Column("quality_gate_policy_id", sa.UUID(), nullable=False),
        sa.Column("lifecycle_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("initiated_by", sa.UUID(), nullable=False),
        sa.Column(
            "state",
            sa.Enum(
                "CREATED",
                "IN_PROGRESS",
                "WAITING_FOR_REVIEW",
                "VALIDATION_FAILED",
                "GATE_FAILED",
                "APPROVED",
                "REJECTED",
                "FAILED",
                name="workflow_state",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("failure_reason", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_dataset_version_id"], ["dataset_versions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["evaluation_dataset_version_id"], ["dataset_versions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["plugin_registration_id"], ["plugin_registrations.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["quality_gate_policy_id"], ["quality_gate_policies.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("workflows")
