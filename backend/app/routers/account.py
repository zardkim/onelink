import json
import threading
from typing import Annotated

from fastapi import APIRouter, Body, Cookie, HTTPException, Request, Response
from fastapi.responses import FileResponse
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError

from .. import changes, config, hidden, i18n, schemas, starter, wallpaper
from ..auth import (
    DB, CurrentUser, check_password, client_ip, end_session, end_sessions, find_user, hash_password,
    is_https, login_limit, photo_limit, signup_limit, start_session, username_key,
)
from ..db import utcnow
from ..models import Bookmark, Category, Layout, User
from ..settings import get_bool, put, site_name

router = APIRouter()
_setup_lock = threading.Lock()


def needs_setup(db) -> bool:
    return db.scalar(select(func.count()).select_from(User)) == 0


def create_user(db, username: str, password: str, role: str) -> User:
    """추가만 한다. 커밋은 부른 쪽에서 starter.finish로 한다. 아이디가 겹치면 409."""
    user = User(username=username, username_key=username_key(username), password_hash=hash_password(password),
                role=role, theme="system", work_enabled=False)
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "이미 사용 중인 아이디입니다.") from exc
    db.add(Category(user_id=user.id, name=i18n.t("히든"), color="#475569", position=hidden.LAST, hidden=True))
    return user


@router.get("/auth/config")
def auth_config(db: DB):
    return {"needs_setup": needs_setup(db), "signup_enabled": get_bool(db, "signup_enabled"), "site_name": site_name(db)}


@router.post("/setup", status_code=201, response_model=schemas.Me)
def setup(body: schemas.Setup, request: Request, response: Response, db: DB):
    # 앱 프로세스가 하나뿐이라 잠금만으로 관리자가 둘 생기는 것을 막을 수 있다.
    with _setup_lock:
        if not needs_setup(db):
            raise HTTPException(409, "이미 관리자 계정이 있습니다.")
        user = create_user(db, body.username, body.password, "admin")
        put(db, "signup_enabled", body.signup_enabled)
        starter.finish(db, user)
    start_session(db, user, request, response)
    return user


@router.post("/auth/signup", status_code=201, response_model=schemas.Me)
def sign_up(body: schemas.SignUp, request: Request, response: Response, db: DB):
    if needs_setup(db) or not get_bool(db, "signup_enabled"):
        raise HTTPException(403, "회원가입을 받지 않고 있습니다.")
    signup_limit.hit(client_ip(request))
    user = create_user(db, body.username, body.password, "user")
    starter.finish(db, user)
    start_session(db, user, request, response)
    return user


@router.post("/auth/login", response_model=schemas.Me)
def login(body: schemas.Login, request: Request, response: Response, db: DB):
    key = f"{client_ip(request)}|{username_key(body.username)}"
    login_limit.hit(key)
    user = find_user(db, body.username)
    if not check_password(user, body.password) or not user.is_active:
        raise HTTPException(401, "아이디 또는 비밀번호가 맞지 않습니다.")
    login_limit.clear(key)
    start_session(db, user, request, response)
    return user


@router.post("/auth/logout", status_code=204)
def logout(request: Request, response: Response, db: DB,
           token: Annotated[str | None, Cookie(alias=config.SESSION_COOKIE)] = None):
    end_session(db, token)
    response.delete_cookie(config.SESSION_COOKIE, path="/", httponly=True, samesite="lax", secure=is_https(request))


@router.get("/auth/me", response_model=schemas.Me)
def me(user: CurrentUser):
    return user


@router.patch("/me/settings", response_model=schemas.Me)
def update_settings(body: schemas.MySettings, user: CurrentUser, db: DB):
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(user, key, value)
    db.commit()
    return user


@router.patch("/me/desk", status_code=204)
def save_desk(body: schemas.DeskIn, user: CurrentUser, db: DB):
    """바탕화면의 아이콘 배치. 다른 PC에서 동시에 옮긴 것을 지우지 않도록 바꾼 자리만 합친다."""
    spots = {k: s and s.model_dump() for k, s in body.spots.items()}
    alive = {f"c{i}" for i in db.scalars(select(Category.id).where(Category.user_id == user.id))}
    alive |= {f"b{i}" for i in db.scalars(select(Bookmark.id).join(Category, Category.id == Bookmark.category_id)
                                          .where(Bookmark.user_id == user.id, Category.hidden.is_(False)))}
    spots |= {k: None for k in {*spots, *json.loads(user.icon_spots)} - alive}  # 지운 것의 자리는 남기지 않는다
    values = {"icon_spots": func.json_patch(User.icon_spots, json.dumps(spots))}
    if body.favorites is not None:
        values["desk_favorites"] = body.favorites
    db.execute(update(User).where(User.id == user.id).values(values), execution_options={"synchronize_session": False})
    db.commit()
    changes.bump(user.id)  # 열려 있는 다른 PC가 몇 초 안에 따라온다


@router.get("/me/layout", response_model=schemas.LayoutOut)
def layout(device: str, kind: str, user: CurrentUser, db: DB):
    """이 기기의 화면 배치. 처음 쓰는 기기에는 같은 종류의 기기에서 가장 최근에 저장한 것을 준다."""
    row = db.get(Layout, (user.id, device))
    row = row or db.scalar(select(Layout).where(Layout.user_id == user.id, Layout.kind == kind)
                           .order_by(Layout.updated_at.desc()).limit(1))
    return {"data": json.loads(row.data) if row else None, "own": bool(row and row.device == device)}


@router.put("/me/layout", status_code=204)
def save_layout(body: schemas.LayoutIn, user: CurrentUser, db: DB):
    db.merge(Layout(user_id=user.id, device=body.device, kind=body.kind, updated_at=utcnow(),
                    data=json.dumps(body.data, ensure_ascii=False)))
    db.flush()
    # 지운 브라우저의 것이 쌓이지 않게 최근 기기 열 대만 남긴다.
    keep = select(Layout.device).where(Layout.user_id == user.id).order_by(Layout.updated_at.desc()).limit(10)
    db.execute(delete(Layout).where(Layout.user_id == user.id, Layout.device.not_in(keep)))
    db.commit()


@router.put("/me/photo", response_model=schemas.Me)
def set_photo(data: Annotated[bytes, Body(media_type="image/*")], user: CurrentUser, db: DB):
    """배경 사진을 바꾸고 바로 쓴다. 한 사람에 한 장만 둔다."""
    photo_limit.hit(str(user.id))
    try:
        jpeg = wallpaper.to_jpeg(data)
    except ValueError:
        raise HTTPException(422, "사진을 읽지 못했습니다. JPG, PNG, WebP 파일을 골라 주세요.") from None
    user.photo, user.wallpaper = wallpaper.save(user.id, jpeg), "photo"
    db.commit()
    wallpaper.clear(user.id, keep=user.photo)
    return user


@router.delete("/me/photo", response_model=schemas.Me)
def remove_photo(user: CurrentUser, db: DB):
    user.photo = None
    if user.wallpaper == "photo":
        user.wallpaper = "hills"
    db.commit()
    wallpaper.clear(user.id)
    return user


@router.get("/me/photo/{digest}.jpg")
def photo(digest: str, user: CurrentUser):
    if not user.photo or digest != user.photo or not (path := wallpaper.path_of(user.id, user.photo)).is_file():
        raise HTTPException(404, "사진이 없습니다.")
    return FileResponse(path, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=31536000, immutable"})


@router.put("/me/password", status_code=204)
def change_password(body: schemas.PasswordChange, request: Request, response: Response, user: CurrentUser, db: DB):
    key = f"password|{user.id}"
    login_limit.hit(key)
    if not check_password(user, body.current):
        raise HTTPException(400, "현재 비밀번호가 맞지 않습니다.")
    login_limit.clear(key)
    user.password_hash = hash_password(body.new)
    end_sessions(db, user.id)  # 다른 기기는 모두 로그아웃하고, 이 기기만 새로 로그인한다.
    start_session(db, user, request, response)
