"""add workout_types.slug

Revision ID: f3a4b5c6d7e8
Revises: e2f3a4b5c6d7
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "f3a4b5c6d7e8"
down_revision: Union[str, Sequence[str], None] = "e2f3a4b5c6d7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

KNOWN = {"Здоровая спина": "back", "Йога": "yoga", "Пилатес": "pilates"}


def upgrade() -> None:
    op.add_column("workout_types", sa.Column("slug", sa.String(), nullable=True))
    conn = op.get_bind()
    for title, slug in KNOWN.items():
        conn.execute(sa.text("UPDATE workout_types SET slug = :s WHERE title = :t"), {"s": slug, "t": title})
    # остальные виды: slug по id, чтобы NOT NULL не упал
    conn.execute(sa.text("UPDATE workout_types SET slug = 'type-' || id WHERE slug IS NULL"))
    op.alter_column("workout_types", "slug", nullable=False)
    op.create_unique_constraint("workout_types_slug_key", "workout_types", ["slug"])


def downgrade() -> None:
    op.drop_constraint("workout_types_slug_key", "workout_types", type_="unique")
    op.drop_column("workout_types", "slug")
