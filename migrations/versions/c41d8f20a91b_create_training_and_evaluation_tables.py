"""create training and evaluation tables

Revision ID: c41d8f20a91b
Revises: b62f4e9a730c
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c41d8f20a91b"
down_revision: str | Sequence[str] | None = "b62f4e9a730c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "training_runs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workflow_id", sa.UUID(), nullable=False),
        sa.Column("source_dataset_version_id", sa.UUID(), nullable=False),
        sa.Column("prepared_data_artifact_id", sa.UUID(), nullable=True),
        sa.Column("plugin_registration_id", sa.UUID(), nullable=False),
        sa.Column("training_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "CREATED",
                "RUNNING",
                "SUCCEEDED",
                "FAILED",
                name="training_run_status",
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
            ["prepared_data_artifact_id"], ["prepared_data_artifacts.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["plugin_registration_id"], ["plugin_registrations.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workflow_id", name="uq_training_runs_workflow_id"),
    )
    op.create_table(
        "model_versions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("training_run_id", sa.UUID(), nullable=False),
        sa.Column("model_artifact_ref", sa.Text(), nullable=False),
        sa.Column("model_artifact_hash", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["training_run_id"], ["training_runs.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("training_run_id", name="uq_model_versions_training_run_id"),
    )
    op.create_table(
        "evaluation_runs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("workflow_id", sa.UUID(), nullable=False),
        sa.Column("model_version_id", sa.UUID(), nullable=False),
        sa.Column("evaluation_dataset_version_id", sa.UUID(), nullable=False),
        sa.Column("prepared_data_artifact_id", sa.UUID(), nullable=True),
        sa.Column("plugin_registration_id", sa.UUID(), nullable=False),
        sa.Column("evaluation_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "status",
            sa.Enum(
                "CREATED",
                "RUNNING",
                "SUCCEEDED",
                "FAILED",
                name="evaluation_run_status",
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
        sa.ForeignKeyConstraint(["model_version_id"], ["model_versions.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["evaluation_dataset_version_id"], ["dataset_versions.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["prepared_data_artifact_id"], ["prepared_data_artifacts.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["plugin_registration_id"], ["plugin_registrations.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("workflow_id", name="uq_evaluation_runs_workflow_id"),
    )
    op.create_table(
        "evaluation_results",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("evaluation_run_id", sa.UUID(), nullable=False),
        sa.Column("metrics", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("artifact_refs", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(["evaluation_run_id"], ["evaluation_runs.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("evaluation_run_id", name="uq_evaluation_results_evaluation_run_id"),
    )
    op.create_table(
        "quality_gate_results",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("evaluation_result_id", sa.UUID(), nullable=False),
        sa.Column("quality_gate_policy_id", sa.UUID(), nullable=False),
        sa.Column(
            "decision",
            sa.Enum(
                "PASS",
                "FAIL",
                name="quality_gate_decision",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("evaluated_conditions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.ForeignKeyConstraint(
            ["evaluation_result_id"], ["evaluation_results.id"], ondelete="RESTRICT"
        ),
        sa.ForeignKeyConstraint(
            ["quality_gate_policy_id"], ["quality_gate_policies.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "evaluation_result_id", name="uq_quality_gate_results_evaluation_result_id"
        ),
    )


def downgrade() -> None:
    """Disposable-only roundtrips: this loses ALL training, model, evaluation, and gate evidence."""
    op.drop_table("quality_gate_results")
    op.drop_table("evaluation_results")
    op.drop_table("evaluation_runs")
    op.drop_table("model_versions")
    op.drop_table("training_runs")
