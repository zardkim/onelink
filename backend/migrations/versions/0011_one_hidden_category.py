"""one built-in hidden category per user

Revision ID: 0011
Revises: 0010
"""

import sqlalchemy as sa
from alembic import op

revision = '0011'
down_revision = '0010'
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table('categories', schema=None) as batch_op:
        batch_op.add_column(sa.Column('hidden', sa.Boolean(), server_default='0', nullable=False))
    db = op.get_bind()
    run = lambda text, **values: db.execute(sa.text(text), values)  # noqa: E731
    for user_id, language in run('select id, language from users').all():
        # 0.25.0에서는 여러 개를 숨길 수 있었다. 숨긴 것이 드러나지 않게 하나로 모은다.
        old = [r[0] for r in run("select id from categories where user_id = :u and pin_hash is not null order by space, id", u=user_id)]
        if not old:
            run("insert into categories (user_id, space, name, color, position, is_collapsed, sort, descending, hidden) "
                "values (:u, 'personal', :n, '#475569', 1000000, 0, 'manual', 0, 1)", u=user_id, n='Hidden' if language == 'en' else '히든')
            continue
        keep, *others = old
        run("update categories set hidden = 1, space = 'personal', position = 1000000 where id = :k", k=keep)
        for other in others:
            start = run('select coalesce(max(position) + 1, 0) from bookmarks where category_id = :k', k=keep).scalar()
            run('update bookmarks set category_id = :k, position = position + :s where category_id = :o', k=keep, s=start, o=other)
            run('delete from categories where id = :o', o=other)
    op.create_index('ux_categories_hidden', 'categories', ['user_id'], unique=True, sqlite_where=sa.text('hidden'))


def downgrade() -> None:
    op.drop_index('ux_categories_hidden', table_name='categories')
    with op.batch_alter_table('categories', schema=None) as batch_op:
        batch_op.drop_column('hidden')
