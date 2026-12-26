import asyncio
import time

import httpx

from app import favicons
from app.db import SessionLocal
from app.main import app
from app.models import Bookmark

from test_board import V, cat, mark
from test_wallpaper import picture


def test_hundreds_of_requests_at_once(admin):
    """HTTPS 프록시를 거친 브라우저는 아이콘 수백 개를 동시에 요청한다. 연결을 기다리다 멈추면 안 된다."""
    b = mark(admin, cat(admin))
    with SessionLocal() as db:
        db.get(Bookmark, b).favicon_id = favicons.store(db, picture((16, 16), "PNG"))
        db.commit()
    icon = admin.get(f"{V}/board").json()["bookmarks"][0]["icon"]

    async def burst():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://testserver",
                                     cookies=dict(admin.cookies)) as c:
            paths = [icon, icon, f"{V}/board", f"{V}/auth/me"] * 75
            return [r.status_code for r in await asyncio.gather(*(c.get(p) for p in paths))]

    start = time.monotonic()
    assert set(asyncio.run(burst())) == {200}
    assert time.monotonic() - start < 15
