import json
from collections import Counter, defaultdict

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, select

from .. import classify, schemas, trash, visits
from ..auth import DB, CurrentUser
from ..db import utcnow
from ..models import Bookmark, DuplicateIgnore, User
from ..urls import loose
from .board import _categories
from .organize import _bland

router = APIRouter()


def _tag(b: Bookmark) -> str:
    # 지운 번호를 새 북마크가 다시 쓸 수 있어 등록 시각을 함께 둔다.
    return f"{b.id}@{b.created_at.isoformat()}"


def _named(b: Bookmark) -> str:
    """같은 사이트에서 이름까지 같으면 같은 값. 이름이 주소 그대로이거나 흔한 말이면 빈 값"""
    host = classify.host_of(b.url)
    # 공유기와 NAS는 포트마다 다른 서비스다.
    site = b.normalized_url.split("/")[2] if classify.is_private(host) else classify.site_of(b.url)
    return "" if _bland(b) else f"{site}|{' '.join(b.title.casefold().split())}"


def _groups(db, user: User, kept: Counter | None = None) -> list[tuple[str, str, str, list[Bookmark]]]:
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
        if len(members) < 2:
            return False
        known = {_tag(b) for b in members} <= ignored.get((space, key), set())
        if known and kept is not None:
            kept[space] += 1
        return not known

    found = []
    for (space, rough), exact in near.items():
        same = [(f"same:{url}", "same", space, members) for url, members in exact.items()
                if visible(space, f"same:{url}", members)]
        found += same
        # 같은 주소부터 정리한 뒤에 비슷한 주소를 제안한다. 한 번에 섞어 지우지 않게 하기 위해서다.
        members = sorted((b for group in exact.values() for b in group), key=lambda b: (b.created_at, b.id))
        if not same and len(exact) > 1 and visible(space, f"similar:{rough}", members):
            found.append((f"similar:{rough}", "similar", space, members))
    busy = {b.id for *_, members in found for b in members}
    alike: dict[tuple[str, str], list[Bookmark]] = defaultdict(list)
    for space, rough in near:
        for b in (b for group in near[space, rough].values() for b in group):
            if name := _named(b):
                alike[space, name].append(b)
    for (space, name), members in alike.items():
        members.sort(key=lambda b: (b.created_at, b.id))
        if len({loose(b.normalized_url) for b in members}) > 1 and not busy & {b.id for b in members} \
                and visible(space, f"title:{name}", members):
            found.append((f"title:{name}", "title", space, members))
    return sorted(found, key=lambda g: g[1])


@router.get("/duplicates", response_model=schemas.Duplicates)
def duplicates(user: CurrentUser, db: DB):
    kept = Counter()
    found = [{"key": key, "kind": kind, "space": space, "items": [{"id": b.id, "created_at": b.created_at} for b in items]}
             for key, kind, space, items in _groups(db, user, kept)]
    return {"groups": found, "kept": {space: kept[space] for space in ("personal", "work")}}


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
    ways = (lambda b: loose(b.normalized_url)), _named
    if not any(all(marks) and len({(spaces[b.category_id], m) for b, m in zip(rows.values(), marks)}) == 1
               for marks in ([way(b) for b in rows.values()] for way in ways)):
        raise HTTPException(409, "그 사이 주소가 바뀐 북마크가 있습니다. 목록을 새로 고쳐 주세요.")
    keep = rows.pop(body.keep)
    now = utcnow()
    for b in rows.values():
        keep.is_favorite = keep.is_favorite or b.is_favorite
        keep.favicon_id = keep.favicon_id or b.favicon_id
        keep.tags = ",".join(schemas.tidy_tags([keep.tags, b.tags]))
        visits.join(keep, b, now)
        trash.drop_bookmark(db, b)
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


@router.post("/duplicates/show-kept", status_code=204)
def show_kept(body: schemas.ShowKept, user: CurrentUser, db: DB):
    """'모두 유지'를 고른 묶음을 다시 보여 준다."""
    db.execute(delete(DuplicateIgnore).where(DuplicateIgnore.user_id == user.id, DuplicateIgnore.space == body.space))
    db.commit()
