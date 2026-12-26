from concurrent.futures import wait
from typing import Annotated, Literal

from fastapi import APIRouter, Cookie, HTTPException, Request, Response
from fastapi.responses import FileResponse
from sqlalchemy import func, select, update

from .. import config, favicons, i18n, schemas, status, visits
from ..auth import DB, CurrentUser, WebOrExtensionUser, check_all_limit, check_category_limit, check_limit, current_user
from ..db import SessionLocal, utcnow
from ..models import Bookmark, Category, Favicon, SiteCheck, User
from ..urls import InvalidUrl, clean, normalize, variants

router = APIRouter()
ICON_WAIT = 5


# --- 소유자 확인: 남의 항목은 없는 것과 똑같이 404로 답한다. ---

def _category(db, user: User, category_id: int) -> Category:
    row = db.scalar(select(Category).where(Category.id == category_id, Category.user_id == user.id))
    if not row or (row.space == "work" and not user.work_enabled):
        raise HTTPException(404, "카테고리를 찾을 수 없습니다.")
    return row


def _bookmark(db, user: User, bookmark_id: int) -> Bookmark:
    row = db.scalar(select(Bookmark).where(Bookmark.id == bookmark_id, Bookmark.user_id == user.id))
    if not row:
        raise HTTPException(404, "북마크를 찾을 수 없습니다.")
    _category(db, user, row.category_id)
    return row


def _check_space(user: User, space: str) -> None:
    if space == "work" and not user.work_enabled:
        raise HTTPException(403, "설정에서 업무 공간을 먼저 켜 주세요.")


def _next(db, column, *where) -> int:
    last = db.scalar(select(func.max(column)).where(*where))
    return 0 if last is None else last + 1


def _spaces(user: User) -> list[str]:
    return ["personal", "work"] if user.work_enabled else ["personal"]


def _categories(db, user: User) -> list[Category]:
    return list(db.scalars(
        select(Category).where(Category.user_id == user.id, Category.space.in_(_spaces(user)))
        .order_by(Category.space, Category.position, Category.id)
    ))


def _out(b: Bookmark, digest: str | None, check: SiteCheck | None) -> schemas.BookmarkOut:
    check = check if b.check_enabled else None
    confirmed = bool(check and check.state == "limited" and b.limited_ok)
    state = "ok" if confirmed else check.state if check else "unknown"
    return schemas.BookmarkOut(
        id=b.id, category_id=b.category_id, title=b.title, url=b.url, is_favorite=b.is_favorite,
        icon=f"/api/v1/favicons/{digest}.png" if digest else None, pending=b.site_checked_at is None,
        check_enabled=b.check_enabled, state=state, confirmed=confirmed,
        reason=i18n.t(check.reason) if check and not confirmed else "", retrying=bool(check and check.fail_count == 1), checked_at=check.checked_at if check else None,
        last_visited_at=b.last_visited_at, visits=round(visits.score(b, utcnow()), 4),
    )


def _one(db, b: Bookmark) -> schemas.BookmarkOut:
    digest = db.scalar(select(Favicon.content_hash).where(Favicon.id == b.favicon_id))
    return _out(b, digest, db.get(SiteCheck, b.url, populate_existing=True))


@router.get("/board", response_model=schemas.Board)
def board(user: CurrentUser, db: DB):
    categories = _categories(db, user)
    rows = db.execute(
        select(Bookmark, Favicon.content_hash, SiteCheck)
        .outerjoin(Favicon, Favicon.id == Bookmark.favicon_id).outerjoin(SiteCheck, SiteCheck.url == Bookmark.url)
        .where(Bookmark.user_id == user.id, Bookmark.category_id.in_([c.id for c in categories]))
        .order_by(Bookmark.category_id, Bookmark.position, Bookmark.id)
    )
    return {"categories": categories, "bookmarks": [_out(*row) for row in rows]}


# --- 카테고리 ---

@router.get("/categories", response_model=list[schemas.CategoryOut])
def categories(user: WebOrExtensionUser, db: DB):
    return _categories(db, user)


@router.post("/categories", status_code=201, response_model=schemas.CategoryOut)
def add_category(body: schemas.CategoryCreate, user: WebOrExtensionUser, db: DB):
    _check_space(user, body.space)
    position = _next(db, Category.position, Category.user_id == user.id, Category.space == body.space)
    row = Category(user_id=user.id, is_collapsed=False, position=position, **body.model_dump())
    db.add(row)
    db.commit()
    return row


@router.put("/categories/order", status_code=204)
def order_categories(body: schemas.CategoryOrder, user: CurrentUser, db: DB):
    _check_space(user, body.space)
    rows = {c.id: c for c in _categories(db, user) if c.space == body.space}
    if len(set(body.ids)) != len(body.ids) or not set(body.ids) <= rows.keys():
        raise HTTPException(404, "카테고리를 찾을 수 없습니다.")
    # 다른 기기에서 막 추가한 항목이 목록에 없어도 뒤에 그대로 남긴다.
    for position, id_ in enumerate([*body.ids, *(i for i in rows if i not in body.ids)]):
        rows[id_].position = position
    db.commit()


@router.put("/categories/sort", status_code=204)
def sort_categories(body: schemas.CategorySort, user: CurrentUser, db: DB):
    """한 공간의 모든 카테고리를 같은 방식으로 정렬한다."""
    _check_space(user, body.space)
    db.execute(update(Category).where(Category.user_id == user.id, Category.space == body.space).values(sort=body.sort))
    db.commit()


@router.patch("/categories/{category_id}", response_model=schemas.CategoryOut)
def update_category(category_id: int, body: schemas.CategoryUpdate, user: CurrentUser, db: DB):
    row = _category(db, user, category_id)
    values = body.model_dump(exclude_none=True)
    if values.get("space", row.space) != row.space:
        _check_space(user, values["space"])
        row.position = _next(db, Category.position, Category.user_id == user.id, Category.space == values["space"])
    for key, value in values.items():
        setattr(row, key, value)
    db.commit()
    return row


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: int, user: CurrentUser, db: DB, move_to: int | None = None):
    """move_to를 주면 안의 북마크를 그 카테고리로 옮기고, 없으면 함께 지운다."""
    row = _category(db, user, category_id)
    if move_to is not None:
        target = _category(db, user, move_to)
        if target.id == row.id:
            raise HTTPException(400, "다른 카테고리를 골라 주세요.")
        start = _next(db, Bookmark.position, Bookmark.category_id == target.id)
        moved = db.scalars(select(Bookmark).where(Bookmark.category_id == row.id).order_by(Bookmark.position, Bookmark.id))
        for offset, bookmark in enumerate(moved.all()):
            bookmark.category_id, bookmark.position = target.id, start + offset
        db.flush()
    db.delete(row)
    db.commit()


# --- 북마크 ---

@router.post("/bookmarks", status_code=201, response_model=schemas.BookmarkOut)
def add_bookmark(body: schemas.BookmarkCreate, user: WebOrExtensionUser, db: DB):
    category = _category(db, user, body.category_id)
    row = Bookmark(
        user_id=user.id, category_id=category.id, url=body.url, normalized_url=normalize(body.url),
        title=body.title or _host_title(body.url), title_auto=not body.title, is_favorite=body.is_favorite,
        icon_hint=_icon_hint(body.icon_url),
        position=_next(db, Bookmark.position, Bookmark.category_id == category.id),
    )
    db.add(row)
    db.commit()
    favicons.enqueue(row.id)
    status.wake()
    return _one(db, row)


def _icon_hint(raw: str | None) -> str | None:
    """참고용 값이라 쓸 수 없으면(data: 주소 등) 오류 없이 버린다."""
    try:
        return clean(raw) if raw and raw.lower().startswith(("http://", "https://")) else None
    except InvalidUrl:
        return None


def _host_title(url: str) -> str:
    return url.split("://", 1)[1].split("/")[0].split("?")[0].split("#")[0].removeprefix("www.")[:300]


@router.get("/bookmarks/lookup", response_model=list[schemas.Lookup])
def lookup(url: str, user: WebOrExtensionUser, db: DB, space: Literal["personal", "work"] = "personal"):
    try:
        key = normalize(clean(url))
    except InvalidUrl:
        return []
    rows = db.execute(
        select(Bookmark, Category.name).join(Category, Category.id == Bookmark.category_id)
        .where(Bookmark.user_id == user.id, Bookmark.normalized_url.in_(variants(key)),
               Category.space == space, Category.space.in_(_spaces(user)))
        .order_by(Bookmark.id)
    )
    found = [{"id": b.id, "category_id": b.category_id, "category": name, "title": b.title, "url": b.url,
              "similar": b.normalized_url != key} for b, name in rows]
    return sorted(found, key=lambda f: f["similar"])


@router.put("/bookmarks/order", status_code=204)
def order_bookmarks(body: schemas.BookmarkOrder, user: CurrentUser, db: DB):
    """카테고리의 새 순서. 다른 카테고리에 있던 항목이 들어 있으면 이리로 옮긴다."""
    category = _category(db, user, body.category_id)
    visible = [c.id for c in _categories(db, user)]
    rows = {b.id: b for b in db.scalars(
        select(Bookmark).where(Bookmark.user_id == user.id, Bookmark.category_id.in_(visible))
        .order_by(Bookmark.position, Bookmark.id)
    )}
    if len(set(body.ids)) != len(body.ids) or not set(body.ids) <= rows.keys():
        raise HTTPException(404, "북마크를 찾을 수 없습니다.")
    rest = [i for i, b in rows.items() if b.category_id == category.id and i not in body.ids]
    for position, id_ in enumerate([*body.ids, *rest]):
        rows[id_].category_id, rows[id_].position = category.id, position
    db.commit()


@router.patch("/bookmarks/{bookmark_id}", response_model=schemas.BookmarkOut)
def update_bookmark(bookmark_id: int, body: schemas.BookmarkUpdate, user: CurrentUser, db: DB):
    row = _bookmark(db, user, bookmark_id)
    if body.category_id is not None and body.category_id != row.category_id:
        target = _category(db, user, body.category_id)
        row.position = _next(db, Bookmark.position, Bookmark.category_id == target.id)
        row.category_id = target.id
    if body.is_favorite is not None:
        row.is_favorite = body.is_favorite
    if body.check_enabled is not None:
        row.check_enabled = body.check_enabled
    if body.limited_ok is not None:
        row.limited_ok = body.limited_ok
    changed = body.url is not None and body.url != row.url
    if changed:
        row.url, row.normalized_url = body.url, normalize(body.url)
        row.favicon_id = row.site_checked_at = row.icon_hint = None
        row.limited_ok = False
    if body.title:
        row.title, row.title_auto = body.title, False
    elif body.title == "":
        row.title, row.title_auto, row.site_checked_at = _host_title(row.url), True, None
        changed = True
    db.commit()
    if changed:
        favicons.enqueue(row.id)
        status.wake()
    return _one(db, row)


@router.delete("/bookmarks/{bookmark_id}", status_code=204)
def delete_bookmark(bookmark_id: int, user: CurrentUser, db: DB):
    db.delete(_bookmark(db, user, bookmark_id))
    db.commit()


# --- 방문 기록 ---

@router.post("/bookmarks/{bookmark_id}/visit", status_code=204)
def add_visit(bookmark_id: int, user: CurrentUser, db: DB):
    row = _bookmark(db, user, bookmark_id)
    if user.track_visits:
        visits.record(row, utcnow())
        db.commit()


@router.delete("/bookmarks/{bookmark_id}/visit", status_code=204)
def forget_visit(bookmark_id: int, user: CurrentUser, db: DB):
    row = _bookmark(db, user, bookmark_id)
    row.last_visited_at, row.visit_score = None, 0
    db.commit()


@router.delete("/visits", status_code=204)
def forget_visits(user: CurrentUser, db: DB):
    """업무 공간을 꺼 두었어도 그 안의 기록까지 모두 지운다."""
    db.execute(update(Bookmark).where(Bookmark.user_id == user.id).values(last_visited_at=None, visit_score=0))
    db.commit()


# --- 상태 검사 ---

@router.post("/bookmarks/{bookmark_id}/check", response_model=schemas.BookmarkOut)
def check_bookmark(bookmark_id: int, user: CurrentUser, db: DB):
    """접속해 보면서 아이콘도 새로 가져온다. 아이콘이 늦으면 pending으로 답하고 뒤에서 마친다."""
    row = _bookmark(db, user, bookmark_id)
    if not row.check_enabled:
        raise HTTPException(409, "검사에서 제외한 사이트입니다.")
    check_limit.hit(str(user.id))
    row.site_checked_at = None
    db.commit()  # 접속을 기다리는 동안 DB 연결을 붙잡지 않는다
    icon = favicons.enqueue(row.id)
    status.check_now(row.url)
    if icon:
        wait([icon], timeout=ICON_WAIT)
    db.refresh(row)
    return _one(db, row)


@router.get("/status")
def check_progress(user: CurrentUser, db: DB, category_id: int | None = None):
    return {"waiting": status.waiting(db, user, category_id)}


@router.post("/status/check-all", status_code=202)
def check_all(user: CurrentUser, db: DB):
    check_all_limit.hit(str(user.id))
    status.request(db, user)
    return {"waiting": status.waiting(db, user)}


@router.post("/categories/{category_id}/check", status_code=202)
def check_category(category_id: int, user: CurrentUser, db: DB):
    category = _category(db, user, category_id)
    check_category_limit.hit(str(user.id))
    status.request(db, user, category.id)
    return {"waiting": status.waiting(db, user, category.id)}


@router.get("/favicons/{digest}.png")
def favicon(digest: str, request: Request, response: Response,
            token: Annotated[str | None, Cookie(alias=config.SESSION_COOKIE)] = None):
    # 화면을 열면 수백 개가 한꺼번에 온다. 의존성으로 나누지 않고 한 번에 처리해 연결을 바로 돌려준다.
    with SessionLocal() as db:
        user = current_user(request, response, db, token)
        owned = db.scalar(
            select(Favicon.content_hash).join(Bookmark, Bookmark.favicon_id == Favicon.id)
            .where(Favicon.content_hash == digest, Bookmark.user_id == user.id).limit(1)
        )
    path = config.FAVICON_DIR / f"{owned}.png"
    if not owned or not path.is_file():
        raise HTTPException(404, "아이콘이 없습니다.")
    return FileResponse(path, media_type="image/png",
                        headers={"Cache-Control": "private, max-age=31536000, immutable"})
