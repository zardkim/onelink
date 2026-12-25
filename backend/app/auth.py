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

from . import config
from .db import get_db, utcnow
from .models import LoginSession, User

_hasher = PasswordHasher()
# 없는 아이디로 로그인해도 같은 시간이 걸리게 해 아이디 존재 여부를 숨긴다.
_DUMMY = _hasher.hash(secrets.token_hex(16))

DB = Annotated[Session, Depends(get_db)]


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def check_password(user: User | None, password: str) -> bool:
    try:
        _hasher.verify(user.password_hash if user else _DUMMY, password)
    except (VerificationError, InvalidHashError):
        return False
    return user is not None


def username_key(username: str) -> str:
    return unicodedata.normalize("NFKC", username).casefold()


def find_user(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username_key == username_key(username)))


def _digest(token: str) -> str:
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
    db.add(LoginSession(token_hash=_digest(token), user_id=user.id,
                        expires_at=utcnow() + timedelta(days=config.SESSION_DAYS)))
    db.commit()
    _set_cookie(request, response, token)


def end_sessions(db: Session, user_id: int) -> None:
    db.execute(delete(LoginSession).where(LoginSession.user_id == user_id))


def end_session(db: Session, token: str | None) -> None:
    if token:
        db.execute(delete(LoginSession).where(LoginSession.token_hash == _digest(token)))
        db.commit()


def current_user(
    request: Request, response: Response, db: DB,
    token: Annotated[str | None, Cookie(alias=config.SESSION_COOKIE)] = None,
) -> User:
    session = db.get(LoginSession, _digest(token)) if token else None
    user = db.get(User, session.user_id) if session and session.expires_at > utcnow() else None
    if not user or not user.is_active:
        raise HTTPException(401, "로그인이 필요합니다.")
    # 절반 넘게 지났으면 연장해, 계속 쓰는 동안에는 로그아웃되지 않게 한다.
    if session.expires_at - utcnow() < timedelta(days=config.SESSION_DAYS / 2):
        session.expires_at = utcnow() + timedelta(days=config.SESSION_DAYS)
        db.commit()
        _set_cookie(request, response, token)
    return user


CurrentUser = Annotated[User, Depends(current_user)]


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
signup_limit = RateLimit(20, 3600)


def client_ip(request: Request) -> str:
    return request.client.host if request.client else "?"
