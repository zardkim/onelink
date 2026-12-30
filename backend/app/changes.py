"""북마크나 카테고리가 바뀌었는지 화면이 자주 물어볼 수 있게 하는 번호.

확장이나 다른 기기에서 추가한 것을 열려 있는 화면이 몇 초 안에 알아챈다. 프로세스가 하나뿐이므로 메모리에만 두고,
서버를 다시 시작하면 모두 바뀐 것으로 본다. 늘 저장이 끝난 뒤에 올린다.
"""

import secrets
import threading
from collections import Counter

EVERYONE = 0
_boot = secrets.token_hex(4)
_counts: Counter[int] = Counter()
_lock = threading.Lock()
PARTS = {"bookmarks", "categories", "duplicates", "import", "organize", "visits"}
# 목록을 바꾸지 않거나, 다시 받을 만큼 급하지 않은 것
QUIET = ("/visit", "/suggest", "/open", "/plan", "/ask")


def rev(user_id: int) -> str:
    return f"{_boot}.{_counts[EVERYONE]}.{_counts[user_id]}"


def bump(user_id: int) -> None:
    with _lock:
        _counts[user_id] += 1


def note(method: str, path: str, user_id: int | None) -> None:
    """성공한 요청이 목록을 바꾸는 것이면 번호를 올린다."""
    if method in ("GET", "HEAD", "OPTIONS") or user_id is None:
        return
    part = path.removeprefix("/api/v1/")
    if part.startswith("admin/trash"):
        bump(EVERYONE)  # 다른 사용자의 것을 되돌릴 수 있다
    elif part.partition("/")[0] in PARTS and not part.endswith(QUIET):
        bump(user_id)
