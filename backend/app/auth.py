import hashlib
import secrets
import threading
import time
import unicodedata
from collections import defaultdict, deque
from datetime import timedelta
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, Depends, HTTPException, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import config, hidden
from .db import get_db, utcnow
from .models import ApiToken, LoginSession, PairingCode, User

_hasher = PasswordHasher()
# 없는 아이디로 로그인해도 같은 시간이 걸리게 해 아이디 존재 여부를 숨긴다.
_DUMMY = _hasher.hash(secrets.token_hex(16))

DB = Annotated[Session, Depends(get_db)]


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def matches(hashed: str, password: str) -> bool:
    try:
        return _hasher.verify(hashed, password)
    except (VerificationError, InvalidHashError):
        return False


def check_password(user: User | None, password: str) -> bool:
    return matches(user.password_hash if user else _DUMMY, password) and user is not None


def username_key(username: str) -> str:
    return unicodedata.normalize("NFKC", username).casefold()


def find_user(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username_key == username_key(username)))


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def is_https(request: Request) -> bool:
    forwarded = request.headers.get("x-forwarded-proto", "").split(",")[0].strip()
    return (forwarded or request.url.scheme) == "https"


def _set_cookie(request: Request, response: Response, token: str) -> None:
    response.set_cookie(
        config.SESSION_COOKIE, token, max_age=config.SESSION_DAYS * 86400,
        httponly=True, samesite="lax", secure=is_https(request), path="/",
    )


def start_session(db: Session, user: User, request: Request, response: Response) -> None:
    token = secrets.token_urlsafe(32)
    db.execute(delete(LoginSession).where(LoginSession.expires_at < utcnow()))
    db.add(LoginSession(token_hash=digest(token), user_id=user.id,
                        expires_at=utcnow() + timedelta(days=config.SESSION_DAYS)))
    db.commit()
    _set_cookie(request, response, token)


def end_sessions(db: Session, user_id: int) -> None:
    """모든 기기에서 로그아웃하고 확장 프로그램 연결도 끊는다."""
    for table in (LoginSession, ApiToken, PairingCode):
        db.execute(delete(table).where(table.user_id == user_id))


def end_session(db: Session, token: str | None) -> None:
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == digest(token)))
        db.commit()


def current_user(
    request: Request, response: Response, db: DB,
    token: Annotated[str | None, Cookie(alias=config.SESSION_COOKIE)] = None,
) -> User:
    # 토큰은 허용한 기능에서만 통한다. 여기서 쿠키로 넘어가면 CSRF 검사를 피해 갈 수 있다.
    if bearer(request) is not None:
        raise HTTPException(401, "이 기능은 확장 프로그램에서 쓸 수 없습니다.")
    session = db.get(LoginSession, digest(token)) if token else None
    user = db.get(User, session.user_id) if session and session.expires_at > utcnow() else None
    if not user or not user.is_active:
        raise HTTPException(401, "로그인이 필요합니다.")
    # 절반 넘게 지났으면 연장해, 계속 쓰는 동안에는 로그아웃되지 않게 한다.
    if session.expires_at - utcnow() < timedelta(days=config.SESSION_DAYS / 2):
        session.expires_at = utcnow() + timedelta(days=config.SESSION_DAYS)
        db.commit()
        _set_cookie(request, response, token)
    user.opened = hidden.opened(request, user.id)
    request.state.user_id = user.id
    return user


CurrentUser = Annotated[User, Depends(current_user)]


def bearer(request: Request) -> str | None:
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    return token.strip() if scheme.lower() == "bearer" else None


def web_or_extension_user(
    request: Request, response: Response, db: DB,
    cookie: Annotated[str | None, Cookie(alias=config.SESSION_COOKIE)] = None,
) -> User:
    """확장 프로그램에도 열어 둘 기능에만 쓴다. 토큰이 있으면 쿠키는 보지 않는다."""
    token = bearer(request)
    if token is None:
        return current_user(request, response, db, cookie)
    row = db.scalar(select(ApiToken).where(ApiToken.token_hash == digest(token)))
    user = db.get(User, row.user_id) if row else None
    if not user or not user.is_active:
        raise HTTPException(401, "연결이 끊어졌습니다. 다시 연결해 주세요.")
    if not row.last_used_at or utcnow() - row.last_used_at > timedelta(hours=1):
        row.last_used_at = utcnow()
        db.commit()
    request.state.user_id = user.id
    return user


WebOrExtensionUser = Annotated[User, Depends(web_or_extension_user)]


def admin_user(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(403, "관리자만 할 수 있습니다.")
    return user


AdminUser = Annotated[User, Depends(admin_user)]


class RateLimit:
    """프로세스가 하나뿐이므로 메모리에만 기록한다."""

    def __init__(self, count: int, seconds: int):
        self.count, self.seconds = count, seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _trim(self, key: str) -> deque[float]:
        hits, now = self._hits[key], time.monotonic()
        while hits and now - hits[0] > self.seconds:
            hits.popleft()
        return hits

    def hit(self, key: str) -> None:
        """시도 한 번을 기록하고, 한도를 넘었으면 429로 거부한다."""
        with self._lock:
            if len(self._hits) > 10_000:
                for old in list(self._hits):
                    if not self._trim(old):
                        del self._hits[old]
            hits = self._trim(key)
            if len(hits) >= self.count:
                raise HTTPException(429, "시도가 너무 많습니다. 잠시 후 다시 해 주세요.")
            hits.append(time.monotonic())

    def clear(self, key: str | None = None) -> None:
        with self._lock:
            self._hits.clear() if key is None else self._hits.pop(key, None)


login_limit = RateLimit(10, 300)
pin_limit = RateLimit(5, 300)
signup_limit = RateLimit(20, 3600)
pairing_limit = RateLimit(20, 300)
check_limit = RateLimit(60, 300)
ai_limit = RateLimit(100, 3600)
organize_limit = RateLimit(2000, 3600)
check_all_limit = RateLimit(5, 600)
check_category_limit = RateLimit(40, 600)
photo_limit = RateLimit(20, 600)
icon_limit = RateLimit(40, 600)
report_limit = RateLimit(20, 3600)
web_limit = RateLimit(200, 600)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "?"
