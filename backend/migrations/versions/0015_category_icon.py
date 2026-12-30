"""category icons and bookmark tags

Revision ID: 0015
Revises: 0014
"""

import sqlalchemy as sa
from alembic import op

revision = '0015'
down_revision = '0014'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('categories', sa.Column('icon', sa.String(length=80), server_default='', nullable=False))
    op.add_column('bookmarks', sa.Column('tags', sa.Text(), server_default='', nullable=False))
    op.create_table(
        'icon_images',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('digest', sa.String(length=64), nullable=False),
        sa.Column('png', sa.LargeBinary(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_icon_images_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'digest', name=op.f('pk_icon_images')),
    )


def downgrade() -> None:
    op.drop_table('icon_images')
    op.drop_column('bookmarks', 'tags')
    op.drop_column('categories', 'icon')
