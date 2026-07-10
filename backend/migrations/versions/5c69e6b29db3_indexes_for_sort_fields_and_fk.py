"""indexes for sort fields and fk

Revision ID: 5c69e6b29db3
Revises: 0d6439d2e79f
Create Date: 2026-07-10 12:29:57.660778

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5c69e6b29db3'
down_revision: Union[str, Sequence[str], None] = '0d6439d2e79f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add indexes for the columns used in sorting and FK lookups."""
    op.create_index("ix_files_created_at", "files", ["created_at"])
    op.create_index("ix_alerts_file_id", "alerts", ["file_id"])
    op.create_index("ix_alerts_created_at", "alerts", ["created_at"])


def downgrade() -> None:
    """Drop the indexes."""
    op.drop_index("ix_alerts_created_at", table_name="alerts")
    op.drop_index("ix_alerts_file_id", table_name="alerts")
    op.drop_index("ix_files_created_at", table_name="files")
