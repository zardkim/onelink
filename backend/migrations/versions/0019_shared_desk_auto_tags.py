"""keep one icon arrangement per account, tag bookmarks automatically

Revision ID: 0019
Revises: 0018
"""

import json

import sqlalchemy as sa
from alembic import op

revision = '0019'
down_revision = '0018'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('users', sa.Column('icon_spots', sa.Text(), server_default='{}', nullable=False))
    op.add_column('users', sa.Column('desk_favorites', sa.Boolean(), server_default='1', nullable=False))
    op.add_column('users', sa.Column('auto_tags', sa.Boolean(), server_default='1', nullable=False))
    op.add_column('bookmarks', sa.Column('tags_wanted', sa.Boolean(), server_default='0', nullable=False))
    # PC마다 따로 있던 배치 가운데 가장 최근에 쓴 것을 모두가 함께 쓴다. 아이콘을 옮겨 둔 것이 먼저다.
    conn = op.get_bind()
    best = {}
    for user, data in conn.execute(sa.text("SELECT user_id, data FROM layouts WHERE kind = 'desk' ORDER BY updated_at DESC")):
        try:
            saved = json.loads(data)
            spots = {k: {'x': float(s['x']), 'y': float(s['y'])} for k, s in (saved.get('icons') or {}).items()}
            favorites = (saved.get('view') or {}).get('favorites') is not False
        except (ValueError, TypeError, KeyError, AttributeError):
            continue
        if user not in best or (spots and not best[user][0]):
            best[user] = (spots, favorites)
    for user, (spots, favorites) in best.items():
        conn.execute(sa.text("UPDATE users SET icon_spots = :spots, desk_favorites = :favorites WHERE id = :id"),
                     {'spots': json.dumps(spots), 'favorites': favorites, 'id': user})


def downgrade() -> None:
    op.drop_column('bookmarks', 'tags_wanted')
    for name in ('auto_tags', 'desk_favorites', 'icon_spots'):
        op.drop_column('users', name)
