"""이미 담긴 북마크를 다시 분류한다. 추천만 하고, 사용자가 고른 것만 옮긴다."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from .. import ai, classify, favicons, i18n, schemas
from ..auth import DB, CurrentUser, organize_limit
from ..models import Bookmark, Category
from ..settings import get_bool
from .board import _bookmark, _categories, _category, _check_space, _host_title, _next

router = APIRouter()


@router.get("/organize", response_model=schemas.Organizer)
def organizer(_: CurrentUser, db: DB):
    provider = ai.current(db)
    # 개인 장비의 LLM은 한 번에 하나씩 처리하므로 여러 개를 보내면 뒤의 것이 시간을 넘긴다.
    return {"ai": i18n.t(ai.PROVIDERS[provider].name) if ai.enabled(db) else None, "parallel": 1 if provider == "local" else 3}


@router.post("/bookmarks/{bookmark_id}/suggest", response_model=schemas.Suggestion)
def review(bookmark_id: int, body: schemas.ReviewRequest, user: CurrentUser, db: DB):
    """어울리는 카테고리. 지금 카테고리가 맞으면 그 번호를 그대로 돌려준다."""
    organize_limit.hit(str(user.id))
    row = _bookmark(db, user, bookmark_id)
    now, url, title = row.category_id, row.url, row.title
    space = _category(db, user, now).space
    categories = {c.id: c.name for c in _categories(db, user) if c.space == space}
    host = classify.host_of(url)
    if classify.is_private(host) or not ai.enabled(db):
        return _by_rules(db, user, bookmark_id, url, now, categories)

    # 정리하지 않은 것을 모아 둔 곳은 고르지 않게 뺀다. 그대로 두면 작은 모델은 대부분 거기에 남긴다.
    if classify.is_vague(categories[now]):
        del categories[now]
    target, allow_lan = ai.target(db), get_bool(db, "allow_lan")
    db.commit()  # 답을 기다리는 동안 DB 연결을 붙잡지 않는다
    description = ""
    if title == _host_title(url):  # 제목을 아직 모른다
        try:
            title, description = favicons.describe(url, allow_lan)
        except HTTPException:
            pass
    site = {"address": classify.public_part(url), "title": title[:200], "description": description[:300]}
    known = {name.casefold() for name in categories.values()}
    fresh = {-n: name for n, name in enumerate(body.names, 1) if name.casefold() not in known}
    try:
        chosen, name = ai.choose(target, site, categories | fresh, now)
    except ai.AiError as exc:
        raise HTTPException(400, str(exc)) from exc
    if chosen in fresh:
        chosen, name = None, fresh[chosen]
    if name:
        same = next((i for i, n in (categories | fresh).items() if n.casefold() == name.casefold()), None)
        chosen, name = (same, None) if same in categories else (None, fresh.get(same, name))
    return {"category_id": chosen, "new_name": name, "source": "ai"}


def _by_rules(db, user, bookmark_id: int, url: str, now: int, categories: dict[int, str]):
    host = classify.host_of(url)
    others = db.execute(select(Bookmark.url, Bookmark.category_id).where(
        Bookmark.user_id == user.id, Bookmark.id != bookmark_id, Bookmark.category_id.in_(categories),
        Bookmark.url.contains(host, autoescape=True)))
    choice = classify.by_rules(url, categories, [c for other, c in others if classify.host_of(other) == host])
    # 지금 카테고리의 이름도 주제에 맞으면 옮기지 않는다.
    if choice.source == "rule" and classify.fits(url, categories[now]):
        return {"category_id": now, "new_name": None, "source": "rule"}
    return choice._replace(new_name=choice.new_name and i18n.t(choice.new_name))._asdict()


@router.post("/organize/move", response_model=schemas.Moved)
def move(body: schemas.Moves, user: CurrentUser, db: DB):
    """한꺼번에 옮긴다. 그 사이 지워졌거나 다른 공간으로 간 북마크는 건너뛴다."""
    _check_space(user, body.space)
    categories = {c.id: c for c in _categories(db, user) if c.space == body.space}
    rows = {b.id: b for b in db.scalars(select(Bookmark).where(
        Bookmark.user_id == user.id, Bookmark.category_id.in_(categories)))}
    moved = 0
    for group in body.moves:
        found = [rows[i] for i in dict.fromkeys(group.ids) if i in rows]
        if group.category_id is not None:
            target = categories.get(group.category_id)
            if not target:
                raise HTTPException(404, "카테고리를 찾을 수 없습니다.")
        elif group.name:
            target = next((c for c in categories.values() if c.name.casefold() == group.name.casefold()), None)
            if not target and found:
                position = _next(db, Category.position, Category.user_id == user.id, Category.space == body.space)
                target = Category(user_id=user.id, space=body.space, name=group.name, color=group.color,
                                  is_collapsed=False, position=position)
                db.add(target)
                db.flush()
                categories[target.id] = target
        else:
            raise HTTPException(422, "옮길 카테고리를 골라 주세요.")
        found = [b for b in found if b.category_id != target.id]
        if not found:
            continue
        start = _next(db, Bookmark.position, Bookmark.category_id == target.id)
        for offset, row in enumerate(found):
            row.category_id, row.position = target.id, start + offset
        db.flush()
        moved += len(found)
    db.commit()
    return {"moved": moved}
