"""v1.23.0 #2-#3

Revision ID: 4a1484f7762e
Revises: 8c4484aea718, cd530fdd28de
Create Date: 2026-12-27 13:07:43.335568

"""

from collections.abc import Sequence


# revision identifiers, used by Alembic.
revision: str = "4a1484f7762e"
down_revision: str | Sequence[str] | None = ("8c4484aea718", "cd530fdd28de")
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
