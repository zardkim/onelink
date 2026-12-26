"""이미 담긴 북마크를 다시 분류한다. 추천만 하고, 사용자가 고른 것만 옮긴다.

같은 사이트의 북마크가 여럿이면 그 주소의 카테고리(aa.com)로 모으는 것이 먼저다.
남은 사이트만 넓은 주제로 나누고 내 카테고리와 맞춘다.
"""

from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from .. import ai, classify, favicons, i18n, schemas
from ..auth import DB, CurrentUser, organize_limit
from ..models import Bookmark, Category
from ..settings import get_bool
from .board import _categories, _category, _check_space, _host_title, _next

router = APIRouter()


@router.get("/organize", response_model=schemas.Organizer)
def organizer(_: CurrentUser, db: DB):
    provider = ai.current(db)
    # 개인 장비의 LLM은 한 번에 하나씩 처리하고, 작은 모델은 여러 곳을 함께 물으면 덜 정확하다.
    local = provider == "local"
    return {"ai": i18n.t(ai.PROVIDERS[provider].name) if ai.enabled(db) else None,
            "parallel": 1 if local else 3, "batch": 1 if local else 20}


def _load(db, user, space: str) -> tuple[dict[int, str], list[Bookmark], Counter]:
    categories = {c.id: c.name for c in _categories(db, user) if c.space == space}
    rows = list(db.scalars(select(Bookmark).where(Bookmark.user_id == user.id, Bookmark.category_id.in_(categories))
                           .order_by(Bookmark.position, Bookmark.id)))
    return categories, rows, Counter(b.category_id for b in rows)


def _placed(choice: classify.Choice) -> dict:
    return {"category_id": choice.category_id, "new_name": choice.new_name and i18n.t(choice.new_name)}


@router.post("/organize/plan", response_model=schemas.Plan)
def plan(body: schemas.PlanRequest, user: CurrentUser, db: DB):
    """사이트별로 묶고, AI 없이 알 수 있는 것은 바로 정한다."""
    _check_space(user, body.space)
    categories, rows, counts = _load(db, user, body.space)
    if body.category_id is not None and _category(db, user, body.category_id).id not in categories:
        raise HTTPException(404, "카테고리를 찾을 수 없습니다.")
    inside = defaultdict(set)
    for row in rows:
        inside[row.category_id].add(classify.site_of(row.url))
    kept = [] if body.category_id else [i for i in classify.own(categories) if counts[i]]
    groups, elsewhere = defaultdict(list), defaultdict(list)
    for row in rows:
        chosen = row.category_id == body.category_id if body.category_id else row.category_id not in kept
        (groups if chosen else elsewhere)[classify.site_of(row.url)].append(row)
    use_ai = ai.enabled(db)
    result = []
    for site, found in groups.items():
        others = elsewhere[site] if body.category_id else []
        choice = _by_site(site, found, others, categories, inside, body.together)
        by_site = bool(choice.source)
        # 한 카테고리만 정리할 때는 같은 사이트가 이미 모여 있는 곳으로 보낸다.
        home = classify.majority([b.category_id for b in others], categories)
        topic = classify.group_topic(site, [b.url for b in found])
        if by_site:
            pass
        elif home:
            known = classify.topic_of(categories[home])
            choice = classify.place(known.name if known else categories[home], categories, counts, "history")
        elif topic:
            choice = classify.place(topic.name, categories, counts, "rule")
        else:
            choice = classify.Choice() if use_ai else _fallback(found, categories, counts)
        result.append({"site": site, "ids": [b.id for b in found], "ask": use_ai and not choice.source, "by_site": by_site, **_placed(choice)})
    taken = {t.name for n in categories.values() if (t := classify.topic_of(n))}
    return {"groups": result, "kept": kept, "names": [i18n.t(t.name) for t in classify.TOPICS if t.name not in taken]}


def _by_site(site: str, found: list, others: list, categories: dict[int, str], inside: dict, together: int) -> classify.Choice:
    """주소 묶음. 주제보다 먼저다. 내부망은 장비마다 주소가 달라 묶지 않고 서버·NAS에 모은다."""
    if not together or classify.is_private(site):
        return classify.Choice()
    if home := classify.site_category(site, categories, inside):
        return classify.Choice(home, None, "site")
    return classify.Choice(None, site[:60], "site") if len(found) + len(others) >= together else classify.Choice()


def _fallback(rows: list[Bookmark], categories: dict[int, str], counts: Counter) -> classify.Choice:
    """정하지 못했을 때. 지금 카테고리의 주제가 분명하면 그 주제로 두고, 아니면 사용자에게 맡긴다."""
    now = classify.majority([b.category_id for b in rows], categories)
    if not now:
        return classify.Choice()
    topic = classify.topic_of(categories[now])
    return classify.place(topic.name if topic else categories[now], categories, counts, "history")


@router.post("/organize/ask", response_model=list[schemas.Placed])
def ask(body: schemas.AskRequest, user: CurrentUser, db: DB):
    """사이트 묶음마다 AI가 고른 카테고리"""
    _check_space(user, body.space)
    organize_limit.hit(str(user.id))
    if not ai.enabled(db):
        raise HTTPException(409, "AI가 꺼져 있습니다.")
    categories, rows, counts = _load(db, user, body.space)
    by_id = {b.id: b for b in rows}
    groups = [[by_id[i] for i in ids if i in by_id] for ids in body.groups]
    # 내부망 주소는 보내지 않는다
    sent = [n for n, g in enumerate(groups) if g and not classify.is_private(classify.host_of(g[0].url))]
    facts = [(g[0].url, [b.title for b in g if not _bland(b)][:5]) for g in (groups[n] for n in sent)]
    spare = [_fallback(g, categories, counts) for g in groups]
    target, allow_lan = ai.target(db), get_bool(db, "allow_lan")
    db.commit()  # 답을 기다리는 동안 DB 연결을 붙잡지 않는다

    def describe(fact) -> dict:
        url, titles = fact
        site = {"address": classify.site_of(url), "titles": [t[:200] for t in titles]}
        if not titles:
            title, about = favicons.describe(url, allow_lan)
            site |= {"titles": [title[:200]] if title else [], "description": about[:300]}
        return site

    answers = {}
    if facts:
        with ThreadPoolExecutor(5) as pool:
            sites = list(pool.map(describe, facts))
        try:
            answers = dict(zip(sent, ai.choose(target, sites, classify.options(categories), tries=2, seconds=60)))
        except ai.AiError as exc:
            raise HTTPException(400, str(exc)) from exc
    result = []
    for n in range(len(groups)):
        name = answers.get(n)
        choice = classify.place(name, categories, counts, "ai") if name and name != classify.OTHER else classify.Choice()
        result.append(_placed(choice if choice.source else spare[n]))
    return result


def _bland(row: Bookmark) -> bool:
    return row.title == _host_title(row.url) or classify.is_bland(row.title)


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
                position = _next(db, Category.position, Category.hidden.is_(False), Category.user_id == user.id, Category.space == body.space)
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
    # 옮기고 나서 빈 카테고리만 지운다. 그 사이 북마크가 더해졌으면 남긴다.
    left = set(db.scalars(select(Bookmark.category_id).where(Bookmark.user_id == user.id)))
    removed = [categories[i] for i in dict.fromkeys(body.remove) if i in categories and i not in left]
    for category in removed:
        db.delete(category)
    db.commit()
    return {"moved": moved, "removed": len(removed)}
