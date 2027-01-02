import base64
from collections import defaultdict
from functools import lru_cache
from typing import Annotated, Literal

from fastapi import APIRouter, Body, HTTPException, Response
from sqlalchemy import select

from .. import config, favicons, i18n, schemas, status, tagging, transfer
from ..auth import DB, CurrentUser
from ..db import utcnow
from ..models import Bookmark, Category, Favicon
from ..urls import InvalidUrl, clean, normalize
from .board import _categories, _check_space, _host_title, _next

router = APIRouter()
MAX_LINKS = 10_000
COLORS = ["#2f6fde", "#6d4bd1", "#be185d", "#c62f2f", "#c2410c", "#a16207", "#15803d", "#0f766e"]


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp949", "replace")


@router.post("/import", response_model=schemas.ImportResult)
def import_bookmarks(data: Annotated[bytes, Body(media_type="text/html")], user: CurrentUser, db: DB,
                     space: Literal["personal", "work"] = "personal", move: bool = False):
    """move면 이미 있는 북마크도 파일의 폴더로 옮기고, 카테고리와 북마크의 순서를 파일에 맞춘다."""
    _check_space(user, space)
    links = transfer.parse(_decode(data))
    if not links:
        raise HTTPException(422, "북마크를 찾지 못했습니다. 브라우저에서 내보낸 HTML 파일인지 확인해 주세요.")
    if len(links) > MAX_LINKS:
        raise HTTPException(422, f"한 번에 {MAX_LINKS:,}개까지 가져올 수 있습니다.")

    categories = {c.name: c for c in _categories(db, user) if c.space == space}
    known = defaultdict(list)
    for row in db.scalars(select(Bookmark).join(Category, Category.id == Bookmark.category_id)
                          .where(Bookmark.user_id == user.id, Category.space == space, Category.hidden.is_(False))
                          .order_by(Bookmark.position, Bookmark.id)):
        known[row.normalized_url].append(row)
    ready, seen, placed, duplicates, skipped = [], set(), [], 0, 0
    for link in links:
        try:
            # clean()은 'nas:8080' 같은 입력도 받아 주므로 'javascript:1'을 주소로 오해하지 않게 먼저 거른다.
            url = clean(link.url) if link.url.strip().lower().startswith(("http://", "https://")) else None
        except InvalidUrl:
            url = None
        if not url:  # 북마클릿이나 브라우저 내부 주소
            skipped += 1
            continue
        key = normalize(url)
        if key in seen or (key in known and not (move and not link.loose)):
            duplicates += 1
            continue
        seen.add(key)
        if key in known:
            placed.append((link.folder, known[key]))
        else:
            ready.append((link, url, key))
            placed.append((link.folder, key))

    # 이미지 변환은 오래 걸릴 수 있어, 다른 사용자의 저장을 막지 않도록 DB에 쓰기 전에 끝낸다.
    @lru_cache(maxsize=2048)
    def to_png(icon: str) -> bytes | None:
        raw = transfer.icon_bytes(icon)
        try:
            return favicons.to_png(raw) if raw else None
        except favicons.BAD_IMAGE:
            return None

    pngs = [to_png(link.icon) for link, _, _ in ready]
    icon_ids = {png: favicons.store(db, png) for png in set(pngs) if png}
    before, positions, rows = len(categories), {}, []
    for folder in dict.fromkeys(folder for folder, _ in placed):
        if folder not in categories:
            categories[folder] = Category(
                user_id=user.id, space=space, name=folder, color=COLORS[len(categories) % len(COLORS)],
                position=_next(db, Category.position, Category.hidden.is_(False), Category.user_id == user.id, Category.space == space),
            )
            db.add(categories[folder])
            db.flush()
    created = len(categories) - before
    for (link, url, key), png in zip(ready, pngs):
        category = categories[link.folder]
        if category.id not in positions:
            positions[category.id] = _next(db, Bookmark.position, Bookmark.category_id == category.id)
        row = Bookmark(
            user_id=user.id, category_id=category.id, url=url, normalized_url=key,
            title=link.title or _host_title(url), title_auto=not link.title, is_favorite=link.favorite, tags=",".join(schemas.tidy_tags([link.tags]) or (tagging.by_topic(url) if user.auto_tags else [])),
            favicon_id=icon_ids.get(png), position=positions[category.id],
            # 파일에 아이콘이 들어 있으면 사이트에 다시 접속할 필요가 없다.
            site_checked_at=utcnow() if png and link.title else None, created_at=min(link.added or utcnow(), utcnow()),
        )
        positions[category.id] += 1
        db.add(row)
        rows.append(row)
    moved, removed = _arrange(db, user, categories, placed, {r.normalized_url: r for r in rows}) if move else (0, 0)
    db.commit()
    for row in rows:
        if row.site_checked_at is None:
            favicons.enqueue(row.id)
    status.wake()
    return {"added": len(rows), "duplicates": duplicates, "skipped": skipped, "categories": created,
            "moved": moved, "removed": removed}


def _arrange(db, user, categories: dict[str, Category], placed: list, added: dict[str, Bookmark]) -> tuple[int, int]:
    """파일의 폴더와 순서대로 놓는다. 파일에 없는 카테고리와 북마크는 그 뒤에 그대로 둔다."""
    inside, moved, left = defaultdict(list), 0, set()
    for folder, item in placed:
        target = categories[folder].id
        for row in [added[item]] if isinstance(item, str) else item:
            if row.category_id != target:
                left.add(row.category_id)
                row.category_id = target
                moved += 1
            inside[target].append(row)
    db.flush()
    for target, first in inside.items():
        done = {row.id for row in first}
        rest = db.scalars(select(Bookmark).where(Bookmark.category_id == target).order_by(Bookmark.position, Bookmark.id))
        for position, row in enumerate([*first, *(row for row in rest if row.id not in done)]):
            row.position = position
    db.flush()
    used = set(db.scalars(select(Bookmark.category_id).where(Bookmark.user_id == user.id)))
    ordered = sorted(categories.values(), key=lambda c: (c.position, c.id))
    empty = [c for c in ordered if c.id in left - used]  # 이번에 옮겨서 빈 것만 지운다
    for category in empty:
        db.delete(category)
    front = [categories[folder] for folder in dict.fromkeys(folder for folder, _ in placed)]
    keep = [c for c in ordered if c not in front and c not in empty]
    for position, category in enumerate([*front, *keep]):
        category.position = position
    return moved, len(empty)


@router.get("/export")
def export(user: CurrentUser, db: DB):
    @lru_cache(maxsize=None)
    def icon(digest: str) -> str:
        path = config.FAVICON_DIR / f"{digest}.png"
        return f"data:image/png;base64,{base64.b64encode(path.read_bytes()).decode()}" if path.is_file() else ""

    folders = []
    for category in _categories(db, user):
        rows = db.execute(
            select(Bookmark, Favicon.content_hash).outerjoin(Favicon, Favicon.id == Bookmark.favicon_id)
            .where(Bookmark.category_id == category.id).order_by(Bookmark.position, Bookmark.id)
        )
        name = f"{i18n.t('업무')} / {category.name}" if category.space == "work" else category.name
        folders.append((name, [
            transfer.Link(name, b.url, b.title, icon(digest) if digest else "", b.created_at, b.is_favorite, b.tags)
            for b, digest in rows
        ]))
    return Response(transfer.render(folders), media_type="text/html; charset=utf-8", headers={
        "Content-Disposition": f'attachment; filename="onelink-bookmarks-{utcnow():%Y%m%d}.html"'})
