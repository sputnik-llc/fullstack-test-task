"""add cascade delete on alerts.file_id

Revision ID: a1b2c3d4e5f6
Revises: 0d6439d2e79f
Create Date: 2026-09-03 14:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = '0d6439d2e79f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Drop existing FK and recreate with ON DELETE CASCADE."""
    op.drop_constraint('alerts_file_id_fkey', 'alerts', type_='foreignkey')
    op.create_foreign_key(
        'alerts_file_id_fkey',
        'alerts',
        'files',
        ['file_id'],
        ['id'],
        ondelete='CASCADE',
    )


def downgrade() -> None:
    """Revert to FK without ON DELETE CASCADE."""
    op.drop_constraint('alerts_file_id_fkey', 'alerts', type_='foreignkey')
    op.create_foreign_key(
        'alerts_file_id_fkey',
        'alerts',
        'files',
        ['file_id'],
        ['id'],
    )
