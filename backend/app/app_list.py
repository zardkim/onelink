"""휴대폰 앱 목록의 형식 검사(apps/README.md). 목록을 받을 때와 올리기 전(apps/release.py)에 쓴다.

목록의 주소는 휴대폰이 그대로 여는 것이므로, 형식에 맞는 줄만 골라 담는다. 여기의 까닭은 로그에만 남는다.
"""

import re
from datetime import date
from typing import Any

from .schemas import _app_url

SITE = re.compile(r"=?[a-z0-9-]+(\.[a-z0-9-]+)+(/[^\s?#]*)?")
APPLE = re.compile(r"https://[a-z0-9-]+(\.[a-z0-9-]+)+/[^\s*#]*\*?")
ANDROID = re.compile(r"[A-Za-z]\w*(\.\w+)+( https://[^\s#]+)?", re.ASCII)


def _row(row: Any) -> list[str]:
    """한 줄을 확인한다. 뒤에 모르는 칸이 더 있으면 버린다."""
    if not isinstance(row, list) or len(row) < 2 or not all(isinstance(v, str) and len(v) <= 500 for v in row[:5]):
        raise ValueError("칸의 형식이 다름")
    url, name, sites, android, apple = (row + [""] * 3)[:5]
    if not url:
        raise ValueError("주소가 없음")
    _app_url(url)
    if len(name.split("|")) < 2 or not all(part.strip() for part in name.split("|")):
        raise ValueError("이름은 '한국어|영어'로 적어야 함")
    if not all(SITE.fullmatch(site) for site in sites.split()):
        raise ValueError("사이트의 형식이 다름")
    if android and not ANDROID.fullmatch(android):
        raise ValueError("안드로이드 패키지 이름의 형식이 다름")
    if not all(APPLE.fullmatch(page) for page in apple.split()):
        raise ValueError("아이폰 웹 주소의 형식이 다름")
    return [url, name, sites, android, apple]


def check(data: Any) -> tuple[dict[str, Any], list[str]]:
    """쓸 수 있는 줄만 남긴 목록과 버린 까닭. 목록으로 볼 수 없으면 ValueError"""
    if not isinstance(data, dict) or type(data.get("revision")) is not int or not isinstance(data.get("groups"), list):
        raise ValueError("앱 목록의 형식이 아님")
    updated = date.fromisoformat(str(data.get("updated"))).isoformat()
    groups, wrong = [], []
    for group in data["groups"]:
        try:
            name, icon, color = (group[key] for key in ("group", "icon", "color"))
            rows = list(group["apps"])
            if not (re.fullmatch(r"[^|]{1,60}\|[^|]{1,60}", name) and re.fullmatch(r"\w{1,30}", icon) and re.fullmatch(r"#[0-9a-f]{6}", color)):
                raise ValueError("분류의 형식이 다름")
        except (KeyError, TypeError, ValueError) as exc:
            wrong.append(f"분류: {exc}")
            continue
        apps = []
        for row in rows:
            try:
                apps.append(_row(row))
            except ValueError as exc:
                wrong.append(f"{name}: {row}: {exc}")
        if apps:
            groups.append({"group": name, "icon": icon, "color": color, "apps": apps})
    if not groups:
        raise ValueError("앱이 하나도 없음")
    return {"revision": data["revision"], "updated": updated, "groups": groups}, wrong
