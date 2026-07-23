"""create master_contacts table with stub data

Revision ID: 20260723_0005
Revises: 20260723_0004
Create Date: 2026-07-23

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260723_0005"
down_revision: str | None = "20260723_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "master_contacts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("singleton_key", sa.Integer(), server_default="1", nullable=False),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("address", sa.String(length=512), nullable=True),
        sa.Column("instagram", sa.String(length=255), nullable=True),
        sa.Column("viber", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("(CURRENT_TIMESTAMP)"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("singleton_key", name="uq_master_contacts_singleton"),
    )
    op.execute(
        sa.text(
            """
            INSERT INTO master_contacts (
                singleton_key, phone, address, instagram, viber
            ) VALUES (
                1,
                '+380501112233',
                'м. Київ, вул. Хрещатик, 1',
                'https://instagram.com/valeria.nails',
                '+380501112233'
            )
            """,
        ),
    )


def downgrade() -> None:
    op.drop_table("master_contacts")
