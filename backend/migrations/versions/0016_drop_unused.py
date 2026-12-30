"""drop columns the old main screen used

Revision ID: 0016
Revises: 0015
"""

import sqlalchemy as sa
from alembic import op

revision = '0016'
down_revision = '0015'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column('users', 'layout')
    op.drop_column('categories', 'is_collapsed')


def downgrade() -> None:
    op.add_column('categories', sa.Column('is_collapsed', sa.Boolean(), server_default='0', nullable=False))
    op.add_column('users', sa.Column('layout', sa.String(length=8), server_default='basic', nullable=False))
