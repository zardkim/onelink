"""설정의 정보와 통계 화면."""

import json
import re
import sys
import sysconfig
from collections import Counter
from datetime import timedelta
from functools import lru_cache
from importlib import metadata
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from .. import config, schemas, visits
from ..auth import DB, CurrentUser
from ..classify import site_of
from ..db import utcnow
from ..models import Bookmark, Category, Favicon, SiteCheck, User
from .board import _categories, _out
from .extension import _version

router = APIRouter()
MONTHS = 12
TOP = 10


@router.get("/about", response_model=schemas.About)
def about(_: CurrentUser):
    text = config.LICENSE_FILE.read_text("utf-8") if config.LICENSE_FILE.is_file() else ""
    return {"version": config.VERSION, "extension": _version(), "license": text}


def _short_license(info) -> str:
    """패키지마다 라이선스를 적는 자리가 다르다. 오래된 것은 License 칸에 전문을 넣기도 한다."""
    if info.get("License-Expression"):
        return info["License-Expression"]
    if info.get("License") and len(info["License"]) < 60:
        return info["License"]
    kinds = [c.split("::")[-1].strip() for c in info.get_all("Classifier") or [] if c.startswith("License ::")]
    return ", ".join(kinds)


@lru_cache(maxsize=1)
def _licenses() -> list[dict]:
    rows = []
    for d in metadata.distributions():
        files = [f for f in d.files or [] if ".dist-info" in str(f) and re.search(r"licen[cs]e|copying|notice", f.name, re.I)]
        texts = [Path(f.locate()).read_text("utf-8", "replace").strip() for f in files if Path(f.locate()).is_file()]
        rows.append({"name": d.name, "version": d.version, "license": _short_license(d.metadata), "text": "\n\n".join(texts)})
    python = Path(sysconfig.get_path("stdlib")) / "LICENSE.txt"
    rows.append({"name": "Python", "version": sys.version.split()[0], "license": "PSF-2.0",
                 "text": python.read_text("utf-8") if python.is_file() else ""})
    web = config.STATIC_DIR / "licenses.json"  # 화면을 빌드할 때 만든다
    if web.is_file():
        rows += json.loads(web.read_text("utf-8"))
    return sorted(rows, key=lambda r: r["name"].lstrip("@").lower())


@router.get("/licenses", response_model=list[schemas.PackageLicense])
def licenses(_: CurrentUser):
    return _licenses()


def _months(now) -> list[str]:
    last = now.year * 12 + now.month - 1
    return [f"{n // 12}-{n % 12 + 1:02d}" for n in range(last - MONTHS + 1, last + 1)]


@router.get("/stats", response_model=schemas.Stats)
def stats(user: CurrentUser, db: DB, offset: Annotated[int, Query(ge=-1440, le=1440)] = 0):
    """offset은 브라우저의 getTimezoneOffset(). 달을 쓰는 사람의 시각으로 나눈다."""
    categories = _categories(db, user)
    rows = db.execute(
        select(Bookmark, Favicon.content_hash, SiteCheck)
        .outerjoin(Favicon, Favicon.id == Bookmark.favicon_id).outerjoin(SiteCheck, SiteCheck.url == Bookmark.url)
        .where(Bookmark.user_id == user.id, Bookmark.category_id.in_([c.id for c in categories]))
    ).all()
    outs = [_out(*row) for row in rows]
    now, shift = utcnow(), timedelta(minutes=-offset)
    inside = Counter(b.category_id for b in outs)
    broken = Counter(b.category_id for b in outs if b.state in ("down", "gone"))
    states = Counter(b.state if b.check_enabled else "off" for b in outs)
    added = Counter((b.created_at + shift).strftime("%Y-%m") for b, *_ in rows)
    months = _months(now + shift)
    opened = sorted((b for b in outs if b.last_visited_at), key=lambda b: -b.visits) if user.track_visits else []
    result = {
        "bookmarks": len(outs), "favorites": sum(b.is_favorite for b in outs), "broken": sum(broken.values()),
        "opened": len(opened) if user.track_visits else None,
        "categories": sorted(({"id": c.id, "name": c.name, "color": c.color, "space": c.space, "count": inside[c.id], "broken": broken[c.id]}
                              for c in categories), key=lambda c: -c["count"]),
        "states": {s: states[s] for s in ("ok", "limited", "down", "gone", "unknown", "off")},
        "months": [{"month": m, "count": added[m]} for m in months],
        "sites": [{"site": s, "count": n} for s, n in Counter(site_of(b.url) for b in outs).most_common(TOP) if n > 1],
        "frequent": opened[:TOP],
        "server": None,
    }
    if user.role == "admin":
        # 다른 사용자의 북마크는 개수만 센다.
        result["server"] = {
            "users": db.scalar(select(func.count()).select_from(User)),
            "bookmarks": db.scalar(select(func.count()).select_from(Bookmark).join(Category).where(Category.pin_hash.is_(None))),
            "size": sum(p.stat().st_size for p in (config.DB_PATH, config.DB_PATH.with_name(config.DB_PATH.name + "-wal")) if p.is_file()),
        }
    return result
