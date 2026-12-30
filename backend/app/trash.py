"""휴지통. 지운 북마크와 카테고리를 그대로 적어 두었다가 되돌린다. 관리자만 볼 수 있다."""

import json
from datetime import datetime, timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from . import config, folder_icon
from .db import utcnow
from .models import Bookmark, Category, Favicon, Trash

KEEP = timedelta(days=30)
BOOKMARK = ("title", "title_auto", "url", "normalized_url", "favicon_id", "icon_hint", "check_enabled", "limited_ok",
            "is_favorite", "tags", "position", "visit_score", "app_url", "open_in")
TIMES = ("created_at", "last_visited_at", "site_checked_at")
CATEGORY = ("id", "space", "name", "color", "icon", "position", "is_collapsed", "sort", "descending")


def _pack(b: Bookmark) -> dict:
    return {**{k: getattr(b, k) for k in BOOKMARK}, **{k: v and v.isoformat() for k in TIMES for v in [getattr(b, k)]}}


def _put(db: Session, kind: str, name: str, category: Category, rows: list[Bookmark]) -> None:
    data = {"category": {k: getattr(category, k) for k in CATEGORY}, "bookmarks": [_pack(b) for b in rows]}
    db.add(Trash(user_id=category.user_id, kind=kind, name=name, hidden=category.hidden,
                 data=json.dumps(data, ensure_ascii=False)))


def drop_bookmark(db: Session, row: Bookmark) -> None:
    _put(db, "bookmark", row.title, db.get(Category, row.category_id), [row])
    db.delete(row)


def drop_category(db: Session, category: Category) -> None:
    rows = db.scalars(select(Bookmark).where(Bookmark.category_id == category.id).order_by(Bookmark.position, Bookmark.id))
    _put(db, "category", category.name, category, list(rows))
    db.delete(category)


def _home(db: Session, item: Trash, saved: dict) -> Category:
    """되돌릴 카테고리. 히든 카테고리에서 지운 것은 언제나 그 주인의 히든 카테고리로 간다."""
    if item.hidden:
        return db.scalars(select(Category).where(Category.user_id == item.user_id, Category.hidden)).one()
    if item.kind == "bookmark":
        same = list(db.scalars(select(Category).where(
            Category.user_id == item.user_id, Category.space == saved["space"], Category.name == saved["name"], Category.hidden.is_(False)
        ).order_by(Category.id)))
        found = next((c for c in same if c.id == saved["id"]), None) or next(iter(same), None)
        if not found:  # 지운 뒤에 이름을 바꿨을 수 있다
            row = db.get(Category, saved["id"])
            found = row if row and (row.user_id, row.space, row.color, row.hidden) == (
                item.user_id, saved["space"], saved["color"], False) else None
        if found:
            return found
    category = Category(user_id=item.user_id, **{k: saved[k] for k in CATEGORY if k != "id" and k in saved})
    if category.icon and not folder_icon.exists(db, item.user_id, category.icon):
        category.icon = ""
    db.add(category)
    db.flush()
    return category


def restore(db: Session, item: Trash) -> list[int]:
    """되돌리고, 아이콘을 다시 가져와야 하는 북마크의 번호를 돌려준다. 커밋은 부른 쪽에서 한다."""
    data, again = json.loads(item.data), []
    home = _home(db, item, data["category"])
    last = db.scalar(select(func.max(Bookmark.position)).where(Bookmark.category_id == home.id))
    for saved in data["bookmarks"]:
        if saved.get("app_first"):  # 0.29.0에서 지운 것
            saved["open_in"] = "app"
        row = Bookmark(user_id=item.user_id, category_id=home.id, **{k: saved[k] for k in BOOKMARK if k in saved},
                       **{k: saved[k] and datetime.fromisoformat(saved[k]) for k in TIMES})
        if item.kind == "category" and item.hidden and last is not None:
            row.position += last + 1
        elif item.kind == "bookmark" and last is not None:
            row.position = min(row.position, last + 1)
        icon = db.get(Favicon, row.favicon_id) if row.favicon_id else None
        if not icon or not (config.FAVICON_DIR / f"{icon.content_hash}.png").is_file():
            row.favicon_id = row.site_checked_at = None
        db.add(row)
        db.flush()
        if row.site_checked_at is None:
            again.append(row.id)
    db.delete(item)
    return again


def tidy(db: Session) -> None:
    db.execute(delete(Trash).where(Trash.deleted_at < utcnow() - KEEP))
