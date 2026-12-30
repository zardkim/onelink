"""stop posting to GitHub automatically

Revision ID: 0018
Revises: 0017
"""

import sqlalchemy as sa
from alembic import op

revision = '0018'
down_revision = '0017'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DELETE FROM settings WHERE key = 'github_token'")
    op.drop_column('app_reports', 'issue')


def downgrade() -> None:
    op.add_column('app_reports', sa.Column('issue', sa.Text(), server_default='', nullable=False))
