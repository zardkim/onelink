import threading
from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from .. import config, schemas
from ..auth import (
    DB, CurrentUser, check_password, client_ip, end_session, end_sessions, find_user, hash_password,
    is_https, login_limit, signup_limit, start_session, username_key,
)
from ..models import User
from ..settings import get_bool, set_bool

router = APIRouter()
_setup_lock = threading.Lock()


def needs_setup(db) -> bool:
    return db.scalar(select(func.count()).select_from(User)) == 0


def create_user(db, username: str, password: str, role: str) -> User:
    """추가만 하고 커밋은 부른 쪽에서 한다. 아이디가 겹치면 409."""
    user = User(username=username, username_key=username_key(username), password_hash=hash_password(password),
                role=role, theme="system", work_enabled=False)
    db.add(user)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(409, "이미 사용 중인 아이디입니다.") from exc
    return user


@router.get("/auth/config")
def auth_config(db: DB):
    return {"needs_setup": needs_setup(db), "signup_enabled": get_bool(db, "signup_enabled")}


@router.post("/setup", status_code=201, response_model=schemas.Me)
def setup(body: schemas.Setup, request: Request, response: Response, db: DB):
    # 앱 프로세스가 하나뿐이라 잠금만으로 관리자가 둘 생기는 것을 막을 수 있다.
    with _setup_lock:
        if not needs_setup(db):
            raise HTTPException(409, "이미 관리자 계정이 있습니다.")
        user = create_user(db, body.username, body.password, "admin")
        set_bool(db, "signup_enabled", body.signup_enabled)
        db.commit()
    start_session(db, user, request, response)
    return user


@router.post("/auth/signup", status_code=201, response_model=schemas.Me)
def sign_up(body: schemas.SignUp, request: Request, response: Response, db: DB):
    if needs_setup(db) or not get_bool(db, "signup_enabled"):
        raise HTTPException(403, "회원가입을 받지 않고 있습니다.")
    signup_limit.hit(client_ip(request))
    user = create_user(db, body.username, body.password, "user")
    db.commit()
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
