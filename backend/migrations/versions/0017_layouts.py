"""screen layout of each device, reports of app addresses that do not open

Revision ID: 0017
Revises: 0016
"""

import sqlalchemy as sa
from alembic import op

revision = '0017'
down_revision = '0016'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'layouts',
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('device', sa.String(length=32), nullable=False),
        sa.Column('kind', sa.String(length=8), nullable=False),
        sa.Column('data', sa.Text(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_layouts_user_id_users'), ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id', 'device', name=op.f('pk_layouts')),
    )
    op.create_table(
        'app_reports',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('address', sa.String(length=200), nullable=False),
        sa.Column('name', sa.String(length=60), nullable=False),
        sa.Column('device', sa.String(length=80), nullable=False),
        sa.Column('count', sa.Integer(), nullable=False),
        sa.Column('last_at', sa.DateTime(), nullable=False),
        sa.Column('issue', sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_app_reports')),
        sa.UniqueConstraint('address', name=op.f('uq_app_reports_address')),
    )
    # 열리지 않는다고 확인된 주소. 앱 스토어 화면으로 바꾼다.
    op.execute("UPDATE bookmarks SET app_url = 'itms-apps://apps.apple.com/kr/app/id429865523' WHERE app_url = 'synologydsfinder://'")


def downgrade() -> None:
    op.drop_table('app_reports')
    op.drop_table('layouts')
