import json
from collections import defaultdict

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from .. import schemas, visits
from ..auth import DB, CurrentUser
from ..db import utcnow
from ..models import Bookmark, DuplicateIgnore, User
from ..urls import loose
from .board import _categories

router = APIRouter()


def _tag(b: Bookmark) -> str:
    # 지운 번호를 새 북마크가 다시 쓸 수 있어 등록 시각을 함께 둔다.
    return f"{b.id}@{b.created_at.isoformat()}"


def _groups(db, user: User) -> list[tuple[str, str, str, list[Bookmark]]]:
    """(묶음 이름, 종류, 공간, 북마크들). 개인과 업무에 하나씩 있는 것은 중복이 아니다."""
    spaces = {c.id: c.space for c in _categories(db, user)}
    rows = db.scalars(select(Bookmark).where(Bookmark.user_id == user.id, Bookmark.category_id.in_(spaces))
                      .order_by(Bookmark.created_at, Bookmark.id))
    near: dict[tuple[str, str], dict[str, list[Bookmark]]] = defaultdict(lambda: defaultdict(list))
    for b in rows:
        near[spaces[b.category_id], loose(b.normalized_url)][b.normalized_url].append(b)
    ignored = {(i.space, i.group_key): set(json.loads(i.members))
               for i in db.scalars(select(DuplicateIgnore).where(DuplicateIgnore.user_id == user.id))}

    def visible(space: str, key: str, members: list[Bookmark]) -> bool:
        return len(members) > 1 and not {_tag(b) for b in members} <= ignored.get((space, key), set())

    found = []
    for (space, rough), exact in near.items():
        same = [(f"same:{url}", "same", space, members) for url, members in exact.items()
                if visible(space, f"same:{url}", members)]
        found += same
        # 같은 주소부터 정리한 뒤에 비슷한 주소를 제안한다. 한 번에 섞어 지우지 않게 하기 위해서다.
        members = sorted((b for group in exact.values() for b in group), key=lambda b: (b.created_at, b.id))
        if not same and len(exact) > 1 and visible(space, f"similar:{rough}", members):
            found.append((f"similar:{rough}", "similar", space, members))
    return sorted(found, key=lambda g: g[1])


@router.get("/duplicates", response_model=list[schemas.DuplicateGroup])
def duplicates(user: CurrentUser, db: DB):
    return [{"key": key, "kind": kind, "space": space, "items": [{"id": b.id, "created_at": b.created_at} for b in items]}
            for key, kind, space, items in _groups(db, user)]


@router.post("/duplicates/merge", status_code=204)
def merge(body: schemas.Merge, user: CurrentUser, db: DB):
    """remove를 지우고 keep을 남긴다. 화면을 연 뒤 주소나 공간이 바뀐 항목이 섞이면 아무것도 지우지 않는다."""
    ids = {body.keep, *body.remove}
    if body.keep in body.remove:
        raise HTTPException(422, "남길 항목은 지울 수 없습니다.")
    spaces = {c.id: c.space for c in _categories(db, user)}
    rows = {b.id: b for b in db.scalars(select(Bookmark).where(
        Bookmark.user_id == user.id, Bookmark.id.in_(ids), Bookmark.category_id.in_(spaces)))}
    if rows.keys() != ids:
        raise HTTPException(404, "북마크를 찾을 수 없습니다. 목록을 새로 고쳐 주세요.")
    if len({(spaces[b.category_id], loose(b.normalized_url)) for b in rows.values()}) > 1:
        raise HTTPException(409, "그 사이 주소가 바뀐 북마크가 있습니다. 목록을 새로 고쳐 주세요.")
    keep = rows.pop(body.keep)
    now = utcnow()
    for b in rows.values():
        keep.is_favorite = keep.is_favorite or b.is_favorite
        keep.favicon_id = keep.favicon_id or b.favicon_id
        visits.join(keep, b, now)
        db.delete(b)
    db.commit()


@router.post("/duplicates/keep-all", status_code=204)
def keep_all(body: schemas.KeepAll, user: CurrentUser, db: DB):
    """화면에서 본 항목만 기록한다. 그 사이 늘어난 항목이 있으면 다음에 다시 보인다."""
    group = next((g for g in _groups(db, user) if g[0] == body.key and g[2] == body.space), None)
    if not group:
        return
    seen = [_tag(b) for b in group[3] if b.id in body.ids]
    db.merge(DuplicateIgnore(user_id=user.id, space=body.space, group_key=body.key, members=json.dumps(seen)))
    db.commit()
