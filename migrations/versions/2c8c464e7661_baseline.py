"""baseline

Revision ID: 2c8c464e7661
Revises:
Create Date: 2026-10-06 23:47:38.946967

"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "2c8c464e7661"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
