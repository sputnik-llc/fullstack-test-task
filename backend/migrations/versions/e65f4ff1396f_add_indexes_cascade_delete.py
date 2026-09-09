"""cascade, indexes, jsonb, scan_status not null

Revision ID: e65f4ff1396f
Revises: 0d6439d2e79f
Create Date: 2026-09-09 14:21:36.505963

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = 'e65f4ff1396f'
down_revision: Union[str, Sequence[str], None] = '0d6439d2e79f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Алерты удаляются вместе с файлом: без этого DELETE /files/{id}
    #    падал с ForeignKeyViolationError для любого обработанного файла.
    op.drop_constraint("alerts_file_id_fkey", "alerts", type_="foreignkey")
    op.create_foreign_key(
        "alerts_file_id_fkey", "alerts", "files", ["file_id"], ["id"], ondelete="CASCADE"
    )

    # 2. NULL больше не означает "скана ещё не было" — для этого есть 'pending'.
    op.execute("UPDATE files SET scan_status = 'pending' WHERE scan_status IS NULL")
    op.alter_column(
        "files",
        "scan_status",
        existing_type=sa.String(50),
        nullable=False,
        server_default="pending",
    )

    # 3. Индексов не было ни одного. DESC-варианты не нужны:
    #    btree в PostgreSQL сканируется в обе стороны.
    op.create_index("ix_files_created_at", "files", ["created_at"])
    op.create_index("ix_alerts_file_id", "alerts", ["file_id"])
    op.create_index("ix_alerts_created_at", "alerts", ["created_at"])

    # 4. JSON -> JSONB: бинарное хранение, компактнее и индексируемо.
    op.alter_column(
        "files",
        "metadata_json",
        existing_type=sa.JSON(),
        type_=postgresql.JSONB(astext_type=sa.Text()),
        postgresql_using="metadata_json::jsonb",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        "files",
        "metadata_json",
        existing_type=postgresql.JSONB(astext_type=sa.Text()),
        type_=sa.JSON(),
        postgresql_using="metadata_json::json",
    )

    op.drop_index("ix_alerts_created_at", table_name="alerts")
    op.drop_index("ix_alerts_file_id", table_name="alerts")
    op.drop_index("ix_files_created_at", table_name="files")

    op.alter_column(
        "files",
        "scan_status",
        existing_type=sa.String(50),
        nullable=True,
        server_default=None,
    )

    op.drop_constraint("alerts_file_id_fkey", "alerts", type_="foreignkey")
    op.create_foreign_key("alerts_file_id_fkey", "alerts", "files", ["file_id"], ["id"])
