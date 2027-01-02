from concurrent.futures import ThreadPoolExecutor

from fastapi import APIRouter
from sqlalchemy import select

from .. import ai, changes, schemas, tagging
from ..auth import DB, CurrentUser, ai_limit, organize_limit
from ..models import Bookmark
from ..settings import get_bool
from .board import _categories

router = APIRouter()


@router.post("/tags/suggest", response_model=schemas.TagList)
def suggest(body: schemas.TagSuggest, user: CurrentUser, db: DB):
    """북마크를 추가하거나 고치는 창에서 쓴다. 저장하지 않는다."""
    mine, allow_lan = tagging.vocabulary(db, user.id), get_bool(db, "allow_lan")
    target = ai.target(db) if ai.enabled(db) else None
    db.commit()  # 답을 기다리는 동안 DB 연결을 붙잡지 않는다
    ai_limit.hit(str(user.id))
    (made,), _ = tagging.make([tagging.look(body.url, body.title, allow_lan)], mine, target)
    return {"tags": made}


def _mine(db, user, ids: list[int]) -> dict[int, Bookmark]:
    """히든 카테고리의 것은 사이트에 접속하거나 AI에 보내지 않도록 뺀다."""
    return {b.id: b for b in db.scalars(select(Bookmark).where(
        Bookmark.id.in_(ids), Bookmark.user_id == user.id, Bookmark.category_id.in_([c.id for c in _categories(db, user)])))}


@router.post("/tags/run", response_model=schemas.Tagged)
def run(body: schemas.TagRun, user: CurrentUser, db: DB):
    """이미 있는 북마크에 태그를 더한다. 화면이 조금씩 나누어 부른다."""
    organize_limit.hit(str(user.id))
    rows = list(_mine(db, user, body.ids).values())
    before = {b.id: b.tags for b in rows}
    facts = [(b.url, "" if b.title_auto else b.title) for b in rows]
    mine, allow_lan = tagging.vocabulary(db, user.id), get_bool(db, "allow_lan")
    target = ai.target(db) if body.ask and ai.enabled(db) else None
    db.commit()
    with ThreadPoolExecutor(5) as pool:
        sites = list(pool.map(lambda f: tagging.look(*f, allow_lan), facts))
    made, error = tagging.make(sites, mine, target, 60)
    done = tagging.add(db, user.id, before, dict(zip(before, made)))
    db.commit()
    if done:
        changes.bump(user.id)
    return {"items": [{"id": i, "tags": tags} for i, tags in done.items()], "error": error}


@router.put("/tags", status_code=204)
def put_back(body: schemas.TagItems, user: CurrentUser, db: DB):
    """방금 더한 태그를 되돌린다."""
    rows = _mine(db, user, [item.id for item in body.items])
    for item in body.items:
        if row := rows.get(item.id):  # 그 사이 지워진 것은 건너뛴다
            row.tags = ",".join(item.tags)
    db.commit()
    changes.bump(user.id)
