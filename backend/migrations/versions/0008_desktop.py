"""desktop layout

Revision ID: 0008
Revises: 0007
"""

import sqlalchemy as sa
from alembic import op

revision = '0008'
down_revision = '0007'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('layout', sa.String(length=8), server_default='basic', nullable=False))
        batch_op.add_column(sa.Column('wallpaper', sa.String(length=32), server_default='hills', nullable=False))
        batch_op.add_column(sa.Column('photo', sa.String(length=64), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('photo')
        batch_op.drop_column('wallpaper')
        batch_op.drop_column('layout')
