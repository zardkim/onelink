"""히든 카테고리. 계정마다 하나씩 있다. 숫자 6자리를 맞게 넣은 화면만 열쇠를 받고, 그 열쇠를 함께 보낸 요청에만 내용을 준다.

열쇠는 메모리에만 둔다. 화면을 새로 열거나 서버를 다시 시작하면 다시 잠긴다.
"""

import secrets
import threading
import time

from fastapi import Request

HEADER = "x-onelink-keys"
IDLE = 600
LAST = 1_000_000  # 옮기기 전에는 늘 맨 뒤에 둔다

_keys: dict[str, list] = {}  # 열쇠: [사용자, 카테고리, 끝나는 때]
_lock = threading.Lock()


def give(user_id: int, category_id: int) -> str:
    key, now = secrets.token_urlsafe(24), time.monotonic()
    with _lock:
        for old in [k for k, v in _keys.items() if v[2] < now]:
            del _keys[old]
        _keys[key] = [user_id, category_id, now + IDLE]
    return key


def opened(request: Request, user_id: int) -> frozenset[int]:
    """이 요청이 열 수 있는 카테고리. 쓰는 동안에는 시간이 늘어난다."""
    header, now, found = request.headers.get(HEADER), time.monotonic(), set()
    if not header:
        return frozenset()
    with _lock:
        for key in header.split(",")[:50]:
            row = _keys.get(key.strip())
            if row and row[0] == user_id and row[2] >= now:
                row[2] = now + IDLE
                found.add(row[1])
    return frozenset(found)


def forget(category_id: int) -> None:
    """비밀번호가 바뀌었거나 카테고리가 없어졌으면 나누어 준 열쇠를 모두 버린다."""
    with _lock:
        for key in [k for k, v in _keys.items() if v[1] == category_id]:
            del _keys[key]
