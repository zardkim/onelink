"""visits

Revision ID: 0007
Revises: 0006
"""

import sqlalchemy as sa
from alembic import op

revision = '0007'
down_revision = '0006'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('bookmarks', schema=None) as batch_op:
        batch_op.add_column(sa.Column('last_visited_at', sa.DateTime(), nullable=True))
        batch_op.add_column(sa.Column('visit_score', sa.Float(), server_default='0', nullable=False))
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.add_column(sa.Column('track_visits', sa.Boolean(), server_default='1', nullable=False))


def downgrade() -> None:
    with op.batch_alter_table('users', schema=None) as batch_op:
        batch_op.drop_column('track_visits')
    with op.batch_alter_table('bookmarks', schema=None) as batch_op:
        batch_op.drop_column('visit_score')
        batch_op.drop_column('last_visited_at')
