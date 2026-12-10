"""add tags

Revision ID: d1e2f3a4b5c6
Revises: 7222c5e25ea9
Create Date: 2026-12-05 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd1e2f3a4b5c6'
down_revision: Union[str, Sequence[str], None] = '7222c5e25ea9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('tags',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('tags_pkey')),
    sa.UniqueConstraint('name', name=op.f('tags_name_key'))
    )
    op.create_table('training_tags',
    sa.Column('training_id', sa.BigInteger(), nullable=False),
    sa.Column('tag_id', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['tag_id'], ['tags.id'], name=op.f('training_tags_tag_id_fkey'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['training_id'], ['trainings.id'], name=op.f('training_tags_training_id_fkey'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('training_id', 'tag_id', name=op.f('training_tags_pkey'))
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('training_tags')
    op.drop_table('tags')
