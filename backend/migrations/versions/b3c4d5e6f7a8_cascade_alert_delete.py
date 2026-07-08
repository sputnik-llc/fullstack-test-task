"""cascade alert delete

Revision ID: b3c4d5e6f7a8
Revises: a1b2c3d4e5f6
Create Date: 2026-07-08 16:50:00.000000

Deleting a file that has alerts raised an IntegrityError (the FK had no ON
DELETE action), so the DELETE endpoint returned 500 for any scanned file. Make
the foreign key ON DELETE CASCADE so a file's alerts are removed with it.
"""

from collections.abc import Sequence

from alembic import op

revision: str = "b3c4d5e6f7a8"
down_revision: str | Sequence[str] | None = "a1b2c3d4e5f6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint("alerts_file_id_fkey", "alerts", type_="foreignkey")
    op.create_foreign_key(
        "alerts_file_id_fkey", "alerts", "files", ["file_id"], ["id"], ondelete="CASCADE"
    )


def downgrade() -> None:
    op.drop_constraint("alerts_file_id_fkey", "alerts", type_="foreignkey")
    op.create_foreign_key("alerts_file_id_fkey", "alerts", "files", ["file_id"], ["id"])
