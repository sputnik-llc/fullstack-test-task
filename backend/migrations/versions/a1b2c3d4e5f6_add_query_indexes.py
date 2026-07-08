"""add query indexes

Revision ID: a1b2c3d4e5f6
Revises: 0d6439d2e79f
Create Date: 2026-07-08 16:40:00.000000

The list endpoints order by ``created_at`` and alerts are looked up by
``file_id``; add covering indexes so those queries stay fast as the tables grow.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: str | Sequence[str] | None = "0d6439d2e79f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index("ix_files_created_at", "files", ["created_at"])
    op.create_index("ix_alerts_created_at", "alerts", ["created_at"])
    op.create_index("ix_alerts_file_id", "alerts", ["file_id"])


def downgrade() -> None:
    op.drop_index("ix_alerts_file_id", table_name="alerts")
    op.drop_index("ix_alerts_created_at", table_name="alerts")
    op.drop_index("ix_files_created_at", table_name="files")
