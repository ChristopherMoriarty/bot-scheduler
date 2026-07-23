"""add master name to master_contacts

Revision ID: 20260723_0006
Revises: 20260723_0005
Create Date: 2026-07-23

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260723_0006"
down_revision: str | None = "20260723_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("master_contacts") as batch_op:
        batch_op.add_column(sa.Column("name", sa.String(length=255), nullable=True))
    op.execute(
        sa.text(
            """
            UPDATE master_contacts
            SET name = 'Валерія'
            WHERE singleton_key = 1 AND name IS NULL
            """,
        ),
    )


def downgrade() -> None:
    with op.batch_alter_table("master_contacts") as batch_op:
        batch_op.drop_column("name")
