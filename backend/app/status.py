"""등록한 사이트에 접속되는지 확인한다. 결과는 '이 서버에서 본 상태'다."""

import ipaddress
import logging
import socket
import ssl
import threading
import time
from collections import defaultdict
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import timedelta
from typing import NamedTuple
from urllib.parse import urlsplit

import httpcore
from sqlalchemy import and_, delete, exists, func, insert, or_, select, update

from . import backups, favicons, phone_apps, trash
from .classify import host_of, is_private
from .db import SessionLocal, utcnow
from .models import Bookmark, Category, SiteCheck, User
from .safe_http import Blocked, FetchError, TooManyRedirects, fetch
from .settings import get_bool, get_int

log = logging.getLogger("onelink.status")
WORKERS = 10
SECONDS = 10
RECHECK = timedelta(minutes=5)
PAUSES = (0, 1.5, 3)  # 실패했을 때 다시 접속하기 전에 쉬는 시간(초)
PATIENCE = 15  # 응답 없는 주소에 이만큼 썼으면 더 시도하지 않는다
# 장애가 된 지 하루가 안 된 사이트는 곧 돌아올 수 있어 더 자주 확인한다.
SOON, FRESH = timedelta(minutes=30), timedelta(days=1)
ICON_AGE = timedelta(days=30)
BATCH = 100
PER_HOST = 10  # 한 사이트의 주소가 많아도 다른 사이트가 오래 기다리지 않게 나눠서 한다
_stop = threading.Event()
# https://www.cloudflare.com/ips-v4 와 ips-v6
CLOUDFLARE = [ipaddress.ip_network(n) for n in (
    "173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22", "141.101.64.0/18", "108.162.192.0/18",
    "190.93.240.0/20", "188.114.96.0/20", "197.234.240.0/22", "198.41.128.0/17", "162.158.0.0/15", "104.16.0.0/13",
    "104.24.0.0/14", "172.64.0.0/13", "131.0.72.0/22", "2400:cb00::/32", "2606:4700::/32", "2803:f800::/32",
    "2405:b500::/32", "2405:8100::/32", "2a06:98c0::/29", "2c0f:f248::/32")]


class Result(NamedTuple):
    state: str
    reason: str
    answered: bool  # 사이트가 어떤 식으로든 응답했다


def _causes(exc: BaseException | None) -> Iterator[BaseException]:
    while exc:
        yield exc
        exc = exc.__cause__ or exc.__context__


def _why(exc: FetchError) -> str:
    causes = list(_causes(exc))
    if any(isinstance(c, ssl.SSLCertVerificationError) for c in causes):
        return "인증서에 문제가 있습니다"
    if any(isinstance(c, socket.gaierror) for c in causes):
        return "사이트 이름을 찾을 수 없습니다"
    if any(isinstance(c, (httpcore.TimeoutException, TimeoutError)) for c in causes) or "초과" in str(exc):
        return "응답이 없습니다"
    if any(isinstance(c, ConnectionRefusedError) for c in causes):
        return "연결을 거부했습니다"
    return "연결할 수 없습니다"


def _cut(exc: FetchError) -> bool:
    """Cloudflare까지 닿았는데 도중에 끊겼다. 사이트가 아니라 이 서버와 Cloudflare 사이의 통신망에서 막은 것이다."""
    if not exc.address or not any(isinstance(c, (ConnectionResetError, ssl.SSLEOFError)) for c in _causes(exc)):
        return False
    ip = ipaddress.ip_address(exc.address)
    return any(ip in net for net in CLOUDFLARE if net.version == ip.version)


def _judge(code: int, headers: dict[bytes, str]) -> Result:
    if headers.get(b"cf-mitigated") == "challenge":
        return Result("limited", "Cloudflare가 사람인지 확인하는 사이트입니다", True)
    if 520 <= code <= 530 and headers.get(b"server", "").lower() == "cloudflare":
        return Result("down", f"Cloudflare가 사이트 서버에 연결하지 못했습니다 ({code})", True)
    if code in (404, 410):
        return Result("gone", f"페이지가 없습니다 ({code})", True)
    if 500 <= code < 600:
        return Result("down", f"사이트 오류 ({code})", True)
    if code >= 400:
        return Result("limited", f"로그인이 필요하거나 서버의 접속을 막습니다 ({code})", True)
    return Result("ok", "", True)


def _try(url: str, allow_lan: bool, method: str) -> Result:
    try:
        got = fetch(url, allow_lan=allow_lan, limit=0, accept="text/html,*/*;q=0.5", seconds=SECONDS, method=method)
        return _judge(got.status, got.headers)
    except Blocked:
        return Result("unknown", "보안 정책상 서버가 접속하지 않는 주소입니다", False)
    except TooManyRedirects:  # 로그인 쿠키가 없으면 제자리를 도는 사이트가 많다
        return Result("limited", "로그인이 필요한 사이트로 보입니다", True)
    except FetchError as exc:
        if _cut(exc):
            return Result("limited", "서버의 통신망에서 연결이 끊깁니다. 브라우저에서는 열릴 수 있습니다", False)
        return Result("down", _why(exc), False)


def probe(url: str, allow_lan: bool) -> Result:
    """HEAD를 제대로 처리하지 못하는 사이트가 많아, 정상이 아니면 GET의 결과로 판단한다.

    몇 번 다시 접속하면 열리는 사이트가 있어, 접속하지 못했거나 사이트 오류이면 쉬었다가 더 시도한다.
    """
    started = time.monotonic()
    result = _try(url, allow_lan, "HEAD")
    if result.state in ("ok", "unknown"):
        return result
    for pause in PAUSES:
        if time.monotonic() - started > PATIENCE or _stop.wait(pause):
            break
        result = _try(url, allow_lan, "GET")
        if result.answered and result.state != "down":
            break
    return result


def record(url: str, result: Result, manual: bool = False) -> None:
    with SessionLocal() as db:
        db.execute(insert(SiteCheck).prefix_with("OR IGNORE").values(
            url=url, state="unknown", reason="", fail_count=0, requested=False))
        row = db.get(SiteCheck, url)
        state, reason = result.state, result.reason
        row.fail_count = row.fail_count + 1 if state == "down" else 0
        if state == "down" and row.fail_count == 1 and not manual:
            # 잠깐의 끊김일 수 있어 5분 뒤 다시 확인할 때까지 이전 상태를 둔다.
            state = row.state
            if state in ("limited", "gone", "down"):
                reason = row.reason
        elif state == "down":
            row.fail_count = max(row.fail_count, 2)
        if state != row.state:
            row.changed_at = utcnow()
        row.state, row.reason, row.requested, row.checked_at = state, reason, False, utcnow()
        db.commit()


def check_now(url: str) -> None:
    with SessionLocal() as db:
        allow_lan = get_bool(db, "allow_lan")
    record(url, probe(url, allow_lan), manual=True)


# --- 검사할 주소 고르기 ---

def _watched(*where):
    """검사 대상 주소. 숨긴 업무 공간과 히든 카테고리, 중지된 사용자의 것은 뺀다."""
    return (
        select(Bookmark.url).distinct().join(Category, Category.id == Bookmark.category_id)
        .join(User, User.id == Bookmark.user_id).outerjoin(SiteCheck, SiteCheck.url == Bookmark.url)
        .where(User.is_active, Bookmark.check_enabled, Category.hidden.is_(False), or_(Category.space == "personal", User.work_enabled), *where)
    )


def _due(db):
    hours, now = get_int(db, "check_hours"), utcnow()
    rules = [SiteCheck.requested, and_(SiteCheck.fail_count == 1, SiteCheck.checked_at < now - RECHECK)]
    if hours:
        rules += [SiteCheck.checked_at.is_(None), SiteCheck.checked_at < now - timedelta(hours=hours),
                  and_(SiteCheck.state == "down", SiteCheck.checked_at < now - SOON, SiteCheck.changed_at > now - FRESH)]
    return or_(*rules)


def _of(user: User, category_id: int | None) -> list:
    """한 사용자의 전체, 또는 그중 한 카테고리"""
    return [Bookmark.user_id == user.id, *([Bookmark.category_id == category_id] if category_id else [])]


def waiting(db, user: User, category_id: int | None = None) -> int:
    urls = _watched(_due(db), *_of(user, category_id)).subquery()
    return db.scalar(select(func.count()).select_from(urls))


def request(db, user: User, category_id: int | None = None) -> None:
    urls = list(db.scalars(_watched(*_of(user, category_id))))
    if urls:
        db.execute(insert(SiteCheck).prefix_with("OR IGNORE"), [
            {"url": u, "state": "unknown", "reason": "", "fail_count": 0, "requested": True} for u in urls])
    db.execute(update(SiteCheck).where(SiteCheck.url.in_(_watched(*_of(user, category_id)))).values(requested=True))
    db.commit()
    _wake.set()


def forget_lan(db) -> None:
    """내부망 접속 설정이 바뀌면 이전 결과가 맞지 않으므로 다시 검사한다."""
    db.execute(update(SiteCheck).values(requested=True))
    _wake.set()


# --- 예약 검사 ---

_wake = threading.Event()
_thread: threading.Thread | None = None


def wake() -> None:
    """새 주소가 생겼을 때 다음 순번을 기다리지 않고 바로 검사하게 한다."""
    _wake.set()


def _host(url: str) -> str:
    return urlsplit(url).netloc.lower()


def _server_offline(allow_lan: bool, failed: list[str]) -> bool:
    """인터넷 사이트가 하나도 응답하지 않았을 때, 이 서버의 인터넷이 끊긴 것인지 판단한다."""
    with SessionLocal() as db:
        good = db.scalars(select(SiteCheck.url).where(SiteCheck.state == "ok", SiteCheck.fail_count == 0)
                          .order_by(SiteCheck.checked_at.desc()).limit(500))
        known = {_host(u): u for u in good if not is_private(host_of(u))}
    tried = {_host(u) for u in failed}
    others = [u for host, u in known.items() if host not in tried][:3]
    if others:  # 이번에 검사하지 않은, 얼마 전까지 정상이던 사이트에 물어본다
        return not any(probe(u, allow_lan).answered for u in others)
    # 모두 함께 검사했다면, 정상이던 사이트 여럿이 동시에 죽는 것보다 서버 쪽 문제일 가능성이 크다.
    return len(known.keys() & tried) >= 2


def sweep() -> bool:
    """차례가 된 주소를 한 묶음 검사한다. 이어서 할 것이 남았으면 True."""
    with SessionLocal() as db:
        urls = list(db.scalars(_watched(_due(db)).limit(BATCH + 1)))
        allow_lan = get_bool(db, "allow_lan")
    if not urls:
        return False
    hosts: dict[str, list[str]] = defaultdict(list)
    for url in urls[:BATCH]:
        if len(hosts[_host(url)]) < PER_HOST:
            hosts[_host(url)].append(url)

    def run(group: list[str]) -> list[tuple[str, Result]]:
        failed = []
        for url in group:
            if _stop.is_set():
                break
            result = probe(url, allow_lan)
            # 연결 실패는 서버 쪽 문제일 수도 있어 묶음이 끝난 뒤 판단한다.
            if result.state == "down" and not result.answered:
                failed.append((url, result))
            else:
                if result.answered and not is_private(host_of(url)):
                    answered.append(url)
                record(url, result)
        return failed

    answered: list[str] = []  # 응답한 인터넷 사이트. 내부망은 인터넷이 끊겨도 응답하므로 세지 않는다.
    failures: list[tuple[str, Result]] = []
    with ThreadPoolExecutor(WORKERS, thread_name_prefix="check") as pool:
        for done in as_completed([pool.submit(run, group) for group in hosts.values()]):
            failures += done.result()
    if _stop.is_set():
        return False
    outside = [url for url, _ in failures if not is_private(host_of(url))]
    if outside and not answered and _server_offline(allow_lan, outside):
        log.warning("이 서버의 인터넷 연결이 끊긴 것으로 보여 검사 결과를 버립니다.")
        with SessionLocal() as db:
            db.execute(update(SiteCheck).where(SiteCheck.requested).values(requested=False))
            db.commit()
        _stop.wait(RECHECK.total_seconds())
        return False
    for url, result in failures:
        record(url, result)
    return len(urls) > sum(map(len, hosts.values()))


def tidy() -> None:
    """쓰지 않는 결과를 지우고, 오래된 아이콘을 조금씩 다시 가져온다."""
    with SessionLocal() as db:
        db.execute(delete(SiteCheck).where(~exists().where(Bookmark.url == SiteCheck.url)))
        trash.tidy(db)
        db.commit()
        old = select(Bookmark.id).where(Bookmark.site_checked_at < utcnow() - ICON_AGE)
        for bookmark_id in db.scalars(old.order_by(Bookmark.site_checked_at).limit(50)):
            favicons.enqueue(bookmark_id)


def _loop() -> None:
    next_tidy = utcnow()
    while not _stop.is_set():
        _wake.clear()
        more = False
        try:
            more = sweep()
            if utcnow() >= next_tidy:
                next_tidy = utcnow() + timedelta(hours=1)
                tidy()
            backups.scheduled()
            phone_apps.scheduled()
        except Exception:
            log.exception("상태 검사를 마치지 못함")
        if not more:
            _wake.wait(30)


def start() -> None:
    global _thread
    _stop.clear()
    _thread = threading.Thread(target=_loop, name="status", daemon=True)
    _thread.start()


def stop() -> None:
    _stop.set()
    _wake.set()
    if _thread:
        _thread.join(SECONDS)
