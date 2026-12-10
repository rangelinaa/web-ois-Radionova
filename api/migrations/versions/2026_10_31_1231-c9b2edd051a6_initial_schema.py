"""initial schema

Revision ID: c9b2edd051a6
Revises: 
Create Date: 2026-10-31 12:31:11.544845

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'c9b2edd051a6'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # Дописано руками: autogenerate не знает о расширениях. Нужно для EXCLUDE в trainings (BR-6).
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")

    op.create_table('users',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('email', sa.Text(), nullable=False),
    sa.Column('full_name', sa.Text(), nullable=False),
    sa.Column('password_hash', sa.Text(), nullable=False),
    sa.Column('role', sa.Text(), server_default='client', nullable=False),
    sa.Column('is_active', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("role IN ('client', 'trainer', 'admin')", name=op.f('users_role_check')),
    sa.PrimaryKeyConstraint('id', name=op.f('users_pkey'))
    )
    op.create_index('users_email_key', 'users', [sa.literal_column('lower(email)')], unique=True)
    op.create_table('halls',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('capacity', sa.Integer(), nullable=False),
    sa.CheckConstraint('capacity > 0', name=op.f('halls_capacity_check')),
    sa.PrimaryKeyConstraint('id', name=op.f('halls_pkey')),
    sa.UniqueConstraint('name', name=op.f('halls_name_key'))
    )
    op.create_table('workout_types',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('title', sa.Text(), nullable=False),
    sa.Column('description', sa.Text(), server_default='', nullable=False),
    sa.Column('level', sa.Text(), server_default='any', nullable=False),
    sa.CheckConstraint("level IN ('beginner', 'any', 'advanced')", name=op.f('workout_types_level_check')),
    sa.PrimaryKeyConstraint('id', name=op.f('workout_types_pkey')),
    sa.UniqueConstraint('title', name=op.f('workout_types_title_key'))
    )
    op.create_table('trainings',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('workout_type_id', sa.BigInteger(), nullable=False),
    sa.Column('trainer_id', sa.BigInteger(), nullable=False),
    sa.Column('hall_id', sa.BigInteger(), nullable=False),
    sa.Column('starts_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('ends_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('capacity', sa.Integer(), nullable=False),
    sa.Column('status', sa.Text(), server_default='draft', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    postgresql.ExcludeConstraint((sa.column('hall_id'), '='), (sa.text('tstzrange(starts_at, ends_at)'), '&&'), where=sa.text("status <> 'cancelled'"), using='gist', name='trainings_hall_no_overlap'),
    postgresql.ExcludeConstraint((sa.column('trainer_id'), '='), (sa.text('tstzrange(starts_at, ends_at)'), '&&'), where=sa.text("status <> 'cancelled'"), using='gist', name='trainings_trainer_no_overlap'),
    sa.CheckConstraint("status IN ('draft', 'published', 'cancelled', 'completed')", name=op.f('trainings_status_check')),
    sa.CheckConstraint('capacity > 0', name=op.f('trainings_capacity_check')),
    sa.CheckConstraint('ends_at > starts_at', name=op.f('trainings_time_order')),
    sa.ForeignKeyConstraint(['hall_id'], ['halls.id'], name=op.f('trainings_hall_id_fkey')),
    sa.ForeignKeyConstraint(['trainer_id'], ['users.id'], name=op.f('trainings_trainer_id_fkey')),
    sa.ForeignKeyConstraint(['workout_type_id'], ['workout_types.id'], name=op.f('trainings_workout_type_id_fkey')),
    sa.PrimaryKeyConstraint('id', name=op.f('trainings_pkey'))
    )
    op.create_index(op.f('trainings_starts_at_idx'), 'trainings', ['starts_at'], unique=False)
    op.create_index(op.f('trainings_workout_type_id_idx'), 'trainings', ['workout_type_id'], unique=False)
    op.create_table('bookings',
    sa.Column('id', sa.BigInteger(), sa.Identity(always=True), nullable=False),
    sa.Column('training_id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('status', sa.Text(), server_default='confirmed', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('cancelled_by', sa.BigInteger(), nullable=True),
    sa.CheckConstraint("status IN ('confirmed', 'cancelled', 'attended', 'missed')", name=op.f('bookings_status_check')),
    sa.ForeignKeyConstraint(['cancelled_by'], ['users.id'], name=op.f('bookings_cancelled_by_fkey')),
    sa.ForeignKeyConstraint(['training_id'], ['trainings.id'], name=op.f('bookings_training_id_fkey'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('bookings_user_id_fkey'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('bookings_pkey'))
    )
    op.create_index('bookings_one_active', 'bookings', ['training_id', 'user_id'], unique=True, postgresql_where=sa.text("status IN ('confirmed', 'attended', 'missed')"))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('bookings_one_active', table_name='bookings', postgresql_where=sa.text("status IN ('confirmed', 'attended', 'missed')"))
    op.drop_table('bookings')
    op.drop_index(op.f('trainings_workout_type_id_idx'), table_name='trainings')
    op.drop_index(op.f('trainings_starts_at_idx'), table_name='trainings')
    op.drop_table('trainings')
    op.drop_table('workout_types')
    op.drop_table('halls')
    op.drop_index('users_email_key', table_name='users')
    op.drop_table('users')
