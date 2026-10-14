"""create quality gate policies

Revision ID: 8bd742c93e10
Revises: 41ca12d774db
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "8bd742c93e10"
down_revision: str | Sequence[str] | None = "41ca12d774db"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "quality_gate_policies",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("policy_key", sa.String(length=255), nullable=False),
        sa.Column("version", sa.String(length=100), nullable=False),
        sa.Column("source_plugin_registration_id", sa.UUID(), nullable=True),
        sa.Column("conditions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "combination_rule",
            sa.Enum(
                "ALL",
                name="quality_gate_combination_rule",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "ACTIVE",
                "DISABLED",
                name="quality_gate_policy_status",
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
        sa.Column("created_by", sa.UUID(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["source_plugin_registration_id"], ["plugin_registrations.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "policy_key", "version", name="uq_quality_gate_policies_policy_key_version"
        ),
    )


def downgrade() -> None:
    op.drop_table("quality_gate_policies")
