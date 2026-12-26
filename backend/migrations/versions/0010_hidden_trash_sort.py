"""hidden categories, trash and sort direction

Revision ID: 0010
Revises: 0009
"""

import sqlalchemy as sa
from alembic import op

revision = '0010'
down_revision = '0009'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('categories', schema=None) as batch_op:
        batch_op.add_column(sa.Column('descending', sa.Boolean(), server_default='0', nullable=False))
        batch_op.add_column(sa.Column('pin_hash', sa.Text(), nullable=True))
    # 지금까지 최근 추가순과 자주 찾는 순은 큰 것부터 보여 주었다.
    op.execute("update categories set descending = 1 where sort in ('newest', 'visits')")
    op.create_table(
        'trash',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('kind', sa.String(length=8), nullable=False),
        sa.Column('name', sa.String(length=300), nullable=False),
        sa.Column('hidden', sa.Boolean(), nullable=False),
        sa.Column('data', sa.Text(), nullable=False),
        sa.Column('deleted_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_trash_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_trash')),
    )
    with op.batch_alter_table('trash', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_trash_user_id'), ['user_id'], unique=False)
        batch_op.create_index(batch_op.f('ix_trash_deleted_at'), ['deleted_at'], unique=False)


def downgrade() -> None:
    op.drop_table('trash')
    with op.batch_alter_table('categories', schema=None) as batch_op:
        batch_op.drop_column('pin_hash')
        batch_op.drop_column('descending')
