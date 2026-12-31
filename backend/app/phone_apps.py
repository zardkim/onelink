"""휴대폰 앱 목록. 앱(이미지)과 따로 배포하는 목록(apps/apps.json)을 하루에 한 번 확인해 받아 온다.

이미지에 든 목록과 받아 둔 목록 가운데 번호가 큰 것을 쓴다. 받지 못하면 쓰던 목록을 그대로 쓴다.
"""

import json
import logging
import threading
from datetime import datetime, timedelta
from typing import Any

from . import changes, config
from .app_list import check
from .db import SessionLocal, utcnow
from .safe_http import FetchError, fetch
from .settings import get_bool

log = logging.getLogger("onelink.apps")
LIMIT = 2 * 1024 * 1024
EVERY, AGAIN = timedelta(days=1), timedelta(hours=1)
_lock = threading.Lock()
_current: dict[str, Any] | None = None
_next = datetime.min
checked_at: datetime | None = None
last_error = ""


def _load(path) -> dict[str, Any] | None:
    try:
        return check(json.loads(path.read_text("utf-8")))[0]
    except FileNotFoundError:
        return None
    except (OSError, ValueError, RecursionError) as exc:
        log.warning("앱 목록을 읽지 못함: %s: %s", path, exc)
        return None


def current() -> dict[str, Any]:
    global _current
    if _current is None:
        found = [x for x in (_load(config.APPS_FILE), _load(config.NEW_APPS_FILE)) if x]
        _current = max(found, key=lambda x: x["revision"], default={"revision": 0, "updated": "", "groups": []})
    return _current


def refresh() -> bool:
    """새 목록이 있는지 확인한다. 받아서 바꿨으면 True"""
    global _current, _next, checked_at, last_error
    with _lock:
        now = utcnow()
        _next = now + AGAIN
        try:
            # 따로 정한 주소는 서버를 설치한 사람이 고른 것이라 내부망이어도 된다.
            got = fetch(config.APPS_URL, allow_lan=config.APPS_URL != config.OFFICIAL_APPS, limit=LIMIT, seconds=8)
            if got.status != 200:
                raise FetchError(str(got.status))
            new, wrong = check(json.loads(got.body))
        except (FetchError, ValueError, RecursionError) as exc:
            log.warning("새 앱 목록을 받지 못함: %s", exc)
            last_error = "새 앱 목록을 받지 못했습니다. 지금 있는 목록을 계속 씁니다."
            return False
        if wrong:
            log.warning("앱 목록에서 형식이 맞지 않는 %d줄을 뺌. 처음 것: %s", len(wrong), wrong[0][:300])
        if new["revision"] > current()["revision"]:
            part = config.NEW_APPS_FILE.with_suffix(".part")
            try:
                part.write_text(json.dumps(new, ensure_ascii=False), "utf-8")
                part.replace(config.NEW_APPS_FILE)
            except OSError as exc:
                log.warning("새 앱 목록을 저장하지 못함: %s", exc)
                last_error = "새 앱 목록을 저장하지 못했습니다. 디스크 공간과 폴더 권한을 확인해 주세요."
                return False
            _current = new
            changes.bump(changes.EVERYONE)  # 열려 있는 화면도 곧 새 목록을 받는다
            log.info("앱 목록을 %d번(%s)으로 바꿈", new["revision"], new["updated"])
            updated = True
        else:
            updated = False
        _next, checked_at, last_error = now + EVERY, now, ""
        return updated


def scheduled() -> None:
    if utcnow() < _next:
        return
    with SessionLocal() as db:
        wanted = get_bool(db, "apps_update")
    if wanted:
        refresh()
