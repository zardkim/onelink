"""새 계정의 바탕화면에 처음부터 놓아 두는 사이트. 지우거나 옮기는 것은 보통 북마크와 같다."""

from . import favicons, i18n, status
from .models import Bookmark, Category, User
from .urls import normalize

SITES = [("서버포럼", "https://svrforum.com/"), ("OneLink", "https://github.com/zardkim/onelink")]


def finish(db, user: User) -> None:
    """create_user로 만든 계정에 사이트를 넣고 커밋한다."""
    rows = []
    if SITES:
        category = Category(user_id=user.id, name=i18n.t("추천 사이트"), color="#2f6fde")
        db.add(category)
        db.flush()
        rows = [
            Bookmark(user_id=user.id, category_id=category.id, title=i18n.t(title), url=url, normalized_url=normalize(url), is_favorite=True, position=i)
            for i, (title, url) in enumerate(SITES)
        ]
        db.add_all(rows)
    db.commit()
    for row in rows:
        favicons.enqueue(row.id)
    if rows:
        status.wake()
