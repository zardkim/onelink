import json
from concurrent.futures import wait
from typing import Annotated, Literal

from fastapi import APIRouter, Body, Cookie, HTTPException, Request, Response
from fastapi.responses import FileResponse
from sqlalchemy import func, select, update

from .. import changes, config, favicons, folder_icon, hidden, i18n, phone_apps, schemas, status, tagging, trash, visits, web_search
from ..auth import DB, CurrentUser, WebOrExtensionUser, check_all_limit, check_category_limit, check_limit, check_password, current_user, hash_password, icon_limit, login_limit, matches, pin_limit
from ..db import SessionLocal, utcnow
from ..models import Bookmark, Category, Favicon, IconImage, SiteCheck, User
from ..safe_http import FetchError, fetch
from ..settings import get_bool
from ..urls import InvalidUrl, clean, normalize, variants

router = APIRouter()
ICON_WAIT = 5


# --- 소유자 확인: 남의 항목은 없는 것과 똑같이 404로 답한다. ---

def _any_category(db, user: User, category_id: int) -> Category:
    """잠긴 것까지. 안의 내용을 다루기 전에는 _category를 쓴다."""
    row = db.scalar(select(Category).where(Category.id == category_id, Category.user_id == user.id))
    if not row or (row.space == "work" and not user.work_enabled):
        raise HTTPException(404, "카테고리를 찾을 수 없습니다.")
    return row


def _category(db, user: User, category_id: int) -> Category:
    row = _any_category(db, user, category_id)
    if _shut(user, row):
        raise HTTPException(423, "잠긴 카테고리입니다. 비밀번호를 먼저 입력해 주세요.")
    return row


def _shut(user: User, category: Category) -> bool:
    return category.hidden and category.id not in user.opened


def _settle(row: Bookmark, category: Category) -> None:
    """북마크를 카테고리에 넣는다. 숨긴 곳으로 가면 방문 기록을 지운다."""
    row.category_id = category.id
    if category.hidden:
        row.last_visited_at, row.visit_score = None, 0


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


def _categories(db, user: User, with_hidden: bool = False) -> list[Category]:
    """히든 카테고리는 따로 청할 때만 준다. 분류, 중복 검사, 통계, 내보내기에 흔적이 남지 않게 하기 위해서다."""
    return list(db.scalars(
        select(Category).where(Category.user_id == user.id, Category.space.in_(_spaces(user)),
                               *([] if with_hidden else [Category.hidden.is_(False)]))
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
        last_visited_at=b.last_visited_at, visits=round(visits.score(b, utcnow()), 4), app_url=b.app_url, open_in=b.open_in,
        tags=b.tags.split(",") if b.tags else [],
    )


def _one(db, b: Bookmark) -> schemas.BookmarkOut:
    digest = db.scalar(select(Favicon.content_hash).where(Favicon.id == b.favicon_id))
    return _out(b, digest, db.get(SiteCheck, b.url, populate_existing=True))


@router.get("/board", response_model=schemas.Board)
def board(user: CurrentUser, db: DB):
    rev = changes.rev(user.id)  # 읽기 전에 적어 두어야 읽는 사이에 바뀐 것을 놓치지 않는다
    categories = _categories(db, user, with_hidden=True)
    rows = db.execute(
        select(Bookmark, Favicon.content_hash, SiteCheck)
        .outerjoin(Favicon, Favicon.id == Bookmark.favicon_id).outerjoin(SiteCheck, SiteCheck.url == Bookmark.url)
        .where(Bookmark.user_id == user.id, Bookmark.category_id.in_([c.id for c in categories if not _shut(user, c)]))
        .order_by(Bookmark.category_id, Bookmark.position, Bookmark.id)
    )
    shown = [schemas.CategoryOut.model_validate(c).model_copy(update={"open": c.id in user.opened}) for c in categories]
    return {"rev": rev, "apps": phone_apps.current()["revision"], "web": bool(web_search.address(db)),
            "spots": json.loads(user.icon_spots), "desk_favorites": user.desk_favorites,
            "categories": shown, "bookmarks": [_out(*row) for row in rows]}


@router.get("/board/rev")
def board_rev(user: CurrentUser):
    """목록이 바뀌었는지만 알려 준다. 화면이 몇 초마다 묻는다."""
    return {"rev": changes.rev(user.id)}


# --- 카테고리 ---

@router.get("/categories", response_model=list[schemas.CategoryOut])
def categories(user: WebOrExtensionUser, db: DB):
    return _categories(db, user)


@router.post("/categories", status_code=201, response_model=schemas.CategoryOut)
def add_category(body: schemas.CategoryCreate, user: WebOrExtensionUser, db: DB):
    _check_space(user, body.space)
    if body.icon and not folder_icon.exists(db, user.id, body.icon):
        raise HTTPException(404, "아이콘이 없습니다.")
    position = _next(db, Category.position, Category.hidden.is_(False), Category.user_id == user.id, Category.space == body.space)
    row = Category(user_id=user.id, position=position, **body.model_dump())
    db.add(row)
    db.commit()
    return row


@router.put("/categories/order", status_code=204)
def order_categories(body: schemas.CategoryOrder, user: CurrentUser, db: DB):
    _check_space(user, body.space)
    rows = {c.id: c for c in _categories(db, user, with_hidden=True) if c.space == body.space}
    if len(set(body.ids)) != len(body.ids) or not set(body.ids) <= rows.keys():
        raise HTTPException(404, "카테고리를 찾을 수 없습니다.")
    # 다른 기기에서 막 추가한 항목이 목록에 없어도 뒤에 그대로 남긴다.
    order = [*body.ids, *(i for i in rows if i not in body.ids)]
    for position, id_ in enumerate(order):
        # 맨 뒤에 둔 히든 카테고리는 새 카테고리가 생겨도 맨 뒤에 남는다.
        rows[id_].position = hidden.LAST if rows[id_].hidden and id_ == order[-1] else position
    db.commit()


def _falling(body: schemas.CategorySort | schemas.CategoryUpdate) -> bool:
    return body.descending if body.descending is not None else body.sort in ("newest", "visits")


@router.put("/categories/sort", status_code=204)
def sort_categories(body: schemas.CategorySort, user: CurrentUser, db: DB):
    """한 공간의 모든 카테고리를 같은 방식으로 정렬한다."""
    _check_space(user, body.space)
    db.execute(update(Category).where(Category.user_id == user.id, Category.space == body.space)
               .values(sort=body.sort, descending=_falling(body)))
    db.commit()


@router.patch("/categories/{category_id}", response_model=schemas.CategoryOut)
def update_category(category_id: int, body: schemas.CategoryUpdate, user: CurrentUser, db: DB):
    row = _category(db, user, category_id)
    if row.hidden and body.space not in (None, row.space):
        raise HTTPException(409, "히든 카테고리는 개인 공간에만 둘 수 있습니다.")
    if body.icon and not folder_icon.exists(db, user.id, body.icon):
        raise HTTPException(404, "아이콘이 없습니다.")
    values = body.model_dump(exclude_none=True)
    if body.sort:
        values["descending"] = _falling(body)
    if values.get("space", row.space) != row.space:
        _check_space(user, values["space"])
        row.position = _next(db, Category.position, Category.hidden.is_(False), Category.user_id == user.id, Category.space == values["space"])
    for key, value in values.items():
        setattr(row, key, value)
    db.commit()
    return row


@router.delete("/categories/{category_id}", status_code=204)
def delete_category(category_id: int, user: CurrentUser, db: DB, move_to: int | None = None):
    """move_to를 주면 안의 북마크를 그 카테고리로 옮기고, 없으면 함께 지운다."""
    row = _category(db, user, category_id)
    if row.hidden:
        raise HTTPException(409, "히든 카테고리는 삭제할 수 없습니다.")
    if move_to is not None:
        target = _category(db, user, move_to)
        if target.id == row.id:
            raise HTTPException(400, "다른 카테고리를 골라 주세요.")
        start = _next(db, Bookmark.position, Bookmark.category_id == target.id)
        moved = db.scalars(select(Bookmark).where(Bookmark.category_id == row.id).order_by(Bookmark.position, Bookmark.id))
        for offset, bookmark in enumerate(moved.all()):
            _settle(bookmark, target)
            bookmark.position = start + offset
        db.flush()
        db.delete(row)
    else:
        trash.drop_category(db, row)
    db.commit()


# --- 히든 카테고리 ---

def _hidden(db, user: User, category_id: int) -> Category:
    row = _any_category(db, user, category_id)
    if not row.hidden:
        raise HTTPException(409, "히든 카테고리가 아닙니다.")
    return row


@router.put("/categories/{category_id}/pin", status_code=204)
def set_pin(category_id: int, body: schemas.PinSet, user: CurrentUser, db: DB):
    """번호를 정하거나 바꾼다. 이미 정했으면 열어 둔 화면이거나 계정 비밀번호를 알아야 한다."""
    row = _hidden(db, user, category_id)
    if row.has_pin and _shut(user, row):
        key = f"pin-reset|{user.id}"
        login_limit.hit(key)
        if not check_password(user, body.password):
            raise HTTPException(403, "계정 비밀번호가 맞지 않습니다.")
        login_limit.clear(key)
    row.pin_hash = hash_password(body.pin)
    db.commit()
    hidden.forget(row.id)
    pin_limit.clear(f"{user.id}|{row.id}")


@router.post("/categories/{category_id}/open")
def open_category(category_id: int, body: schemas.PinOpen, user: CurrentUser, db: DB):
    row = _hidden(db, user, category_id)
    if not row.has_pin:
        raise HTTPException(409, "비밀번호를 먼저 정해 주세요.")
    key = f"{user.id}|{row.id}"
    pin_limit.hit(key)
    if not matches(row.pin_hash, body.pin):
        raise HTTPException(403, "비밀번호가 맞지 않습니다.")
    pin_limit.clear(key)
    return {"key": hidden.give(user.id, row.id)}


# --- 북마크 ---

@router.post("/bookmarks", status_code=201, response_model=schemas.BookmarkOut)
def add_bookmark(body: schemas.BookmarkCreate, user: WebOrExtensionUser, db: DB):
    category = _category(db, user, body.category_id)
    # 아는 종류의 태그는 바로 붙이고, 나머지는 사이트를 읽어 뒤에서 더한다.
    auto = user.auto_tags and not body.tags and not category.hidden
    tags = tagging.by_topic(body.url) if auto else body.tags
    row = Bookmark(
        user_id=user.id, category_id=category.id, url=body.url, normalized_url=normalize(body.url),
        title=body.title or _host_title(body.url), title_auto=not body.title, is_favorite=body.is_favorite,
        icon_hint=_icon_hint(body.icon_url), app_url=body.app_url, open_in=body.open_in, tags=",".join(tags), tags_wanted=auto,
        position=_next(db, Bookmark.position, Bookmark.category_id == category.id),
    )
    db.add(row)
    db.commit()
    favicons.enqueue(row.id)
    if auto:
        tagging.enqueue(row.id)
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
               Category.space == space, Category.space.in_(_spaces(user)), Category.hidden.is_(False))
        .order_by(Bookmark.id)
    )
    found = [{"id": b.id, "category_id": b.category_id, "category": name, "title": b.title, "url": b.url,
              "similar": b.normalized_url != key} for b, name in rows]
    return sorted(found, key=lambda f: f["similar"])


@router.put("/bookmarks/order", status_code=204)
def order_bookmarks(body: schemas.BookmarkOrder, user: CurrentUser, db: DB):
    """카테고리의 새 순서. 다른 카테고리에 있던 항목이 들어 있으면 이리로 옮긴다."""
    category = _category(db, user, body.category_id)
    visible = [c.id for c in _categories(db, user, with_hidden=True) if not _shut(user, c)]
    rows = {b.id: b for b in db.scalars(
        select(Bookmark).where(Bookmark.user_id == user.id, Bookmark.category_id.in_(visible))
        .order_by(Bookmark.position, Bookmark.id)
    )}
    if len(set(body.ids)) != len(body.ids) or not set(body.ids) <= rows.keys():
        raise HTTPException(404, "북마크를 찾을 수 없습니다.")
    rest = [i for i, b in rows.items() if b.category_id == category.id and i not in body.ids]
    for position, id_ in enumerate([*body.ids, *rest]):
        if rows[id_].category_id != category.id:
            _settle(rows[id_], category)
        rows[id_].position = position
    db.commit()


@router.patch("/bookmarks/{bookmark_id}", response_model=schemas.BookmarkOut)
def update_bookmark(bookmark_id: int, body: schemas.BookmarkUpdate, user: CurrentUser, db: DB):
    row = _bookmark(db, user, bookmark_id)
    if body.category_id is not None and body.category_id != row.category_id:
        target = _category(db, user, body.category_id)
        row.position = _next(db, Bookmark.position, Bookmark.category_id == target.id)
        _settle(row, target)
    if body.is_favorite is not None:
        row.is_favorite = body.is_favorite
    if body.check_enabled is not None:
        row.check_enabled = body.check_enabled
    if body.limited_ok is not None:
        row.limited_ok = body.limited_ok
    if body.app_url is not None:
        row.app_url = body.app_url
    if body.tags is not None:
        row.tags, row.tags_wanted = ",".join(body.tags), False
    if body.open_in is not None:
        row.open_in = body.open_in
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
    trash.drop_bookmark(db, _bookmark(db, user, bookmark_id))
    db.commit()


# --- 방문 기록 ---

@router.post("/bookmarks/{bookmark_id}/visit", status_code=204)
def add_visit(bookmark_id: int, user: CurrentUser, db: DB):
    row = _bookmark(db, user, bookmark_id)
    if user.track_visits and not db.get(Category, row.category_id).hidden:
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


def _keep_icon(db, user: User, body: bytes) -> dict[str, str]:
    try:
        png = folder_icon.to_png(body)
    except ValueError:
        raise HTTPException(422, "이미지를 읽지 못했습니다. PNG, JPG, WebP, GIF, ICO 파일을 골라 주세요.") from None
    icon = folder_icon.save(db, user.id, png)
    db.commit()
    return {"icon": icon}


# 카테고리에는 PATCH로 저장할 때 붙는다.
@router.post("/icons", status_code=201)
def upload_icon(data: Annotated[bytes, Body(media_type="image/*")], user: CurrentUser, db: DB):
    icon_limit.hit(str(user.id))
    return _keep_icon(db, user, data)


@router.post("/icons/link", status_code=201)
def link_icon(body: schemas.IconLink, user: CurrentUser, db: DB):
    """주소의 그림을 한 번 받아 둔다. 그 사이트가 없어져도 아이콘은 남는다."""
    icon_limit.hit(str(user.id))
    allow_lan = get_bool(db, "allow_lan")
    db.commit()  # 받는 동안 연결을 붙잡지 않는다
    try:
        got = fetch(body.url, allow_lan=allow_lan, limit=folder_icon.LINK_LIMIT, accept="image/*", seconds=10)
    except FetchError:
        got = None
    if not got or got.status != 200:
        raise HTTPException(422, "이 주소에서 이미지를 가져오지 못했습니다. 주소를 확인하거나 파일로 올려 주세요.")
    if "html" in got.content_type.lower():
        raise HTTPException(422, "웹 페이지의 주소입니다. 이미지를 마우스 오른쪽 단추로 눌러 이미지 주소를 복사해 주세요.")
    return _keep_icon(db, user, got.body)


# 오프라인에서도 보이도록 화면이 따로 저장하는 /favicons/ 아래에 둔다.
@router.get("/favicons/custom/{digest}.png")
def custom_icon(digest: str, user: CurrentUser, db: DB):
    row = db.get(IconImage, (user.id, digest))
    if not row:
        raise HTTPException(404, "아이콘이 없습니다.")
    return Response(row.png, media_type="image/png", headers={"Cache-Control": "private, max-age=31536000, immutable"})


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
