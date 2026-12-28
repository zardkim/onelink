"""how a bookmark opens on phones

Revision ID: 0013
Revises: 0012
"""

import sqlalchemy as sa
from alembic import op

revision = '0013'
down_revision = '0012'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('bookmarks', schema=None) as batch_op:
        batch_op.add_column(sa.Column('open_in', sa.String(length=8), server_default='ask', nullable=False))
    op.execute("update bookmarks set open_in = 'app' where app_first")
    with op.batch_alter_table('bookmarks', schema=None) as batch_op:
        batch_op.drop_column('app_first')


def downgrade() -> None:
    with op.batch_alter_table('bookmarks', schema=None) as batch_op:
        batch_op.add_column(sa.Column('app_first', sa.Boolean(), server_default='0', nullable=False))
    op.execute("update bookmarks set app_first = 1 where open_in = 'app'")
    with op.batch_alter_table('bookmarks', schema=None) as batch_op:
        batch_op.drop_column('open_in')
