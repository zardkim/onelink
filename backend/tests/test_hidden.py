import pytest
from sqlalchemy import select

from app import hidden, status
from app.auth import login_limit, pin_limit
from app.db import SessionLocal
from app.models import Category, SiteCheck

from conftest import PASSWORD
from test_board import V, cat, mark

PIN = "482913"


def key_for(c, category, pin=PIN):
    r = c.post(f"{V}/categories/{category}/open", json={"pin": pin})
    return {"X-OneLink-Keys": r.json()["key"]} if r.status_code == 200 else r.status_code


def hide(c, category, pin=PIN, **extra):
    return c.put(f"{V}/categories/{category}/pin", json={"pin": pin, **extra}, headers=extra.pop("headers", None)).status_code


def shown(c, headers=None):
    return {b["url"] for b in c.get(f"{V}/board", headers=headers).json()["bookmarks"]}


@pytest.fixture(autouse=True)
def fresh():
    pin_limit.clear(), login_limit.clear()


def test_contents_need_the_pin(admin, other):
    plain, secret = cat(admin), cat(admin, "비밀")
    mark(admin, plain, "https://plain.com/")
    b = mark(admin, secret, "https://secret.com/", is_favorite=True)
    admin.post(f"{V}/bookmarks/{b}/visit")
    assert [hide(admin, secret, p) for p in ("12345", "1234567", "12345a", "１２３４５６")] == [422] * 4
    assert hide(other, secret) == 404 and hide(admin, secret) == 204
    with SessionLocal() as db:
        assert PIN not in db.scalar(select(Category.pin_hash).where(Category.id == secret))
    assert shown(admin) == {"https://plain.com/"}
    row = next(c for c in admin.get(f"{V}/board").json()["categories"] if c["id"] == secret)
    assert row["name"] == "비밀" and row["hidden"] and not row["open"] and "pin_hash" not in row
    # 잠긴 동안에는 안의 것을 고치거나 넣을 수 없다
    assert admin.patch(f"{V}/categories/{secret}", json={"name": "x"}).status_code == 423
    assert admin.delete(f"{V}/categories/{secret}").status_code == 423
    assert admin.delete(f"{V}/categories/{secret}/pin").status_code == 423
    assert admin.post(f"{V}/bookmarks", json={"category_id": secret, "url": "https://x.com"}).status_code == 423
    assert admin.patch(f"{V}/bookmarks/{b}", json={"title": "x"}).status_code == 423
    assert admin.delete(f"{V}/bookmarks/{b}").status_code == 423
    assert admin.put(f"{V}/bookmarks/order", json={"category_id": plain, "ids": [b]}).status_code == 404
    key = key_for(admin, secret)
    assert shown(admin, key) == {"https://plain.com/", "https://secret.com/"}
    assert shown(admin) == {"https://plain.com/"}  # 열쇠는 그 화면에서만 통한다
    seen = next(x for x in admin.get(f"{V}/board", headers=key).json()["bookmarks"] if x["id"] == b)
    assert seen["last_visited_at"] is None and seen["visits"] == 0
    assert admin.post(f"{V}/bookmarks/{b}/visit", headers=key).status_code == 204
    assert all(x["visits"] == 0 for x in admin.get(f"{V}/board", headers=key).json()["bookmarks"])
    assert admin.delete(f"{V}/categories/{secret}/pin", headers=key).status_code == 204
    assert shown(admin) == {"https://plain.com/", "https://secret.com/"}


def test_wrong_pin_is_limited_and_keys_are_personal(admin, other):
    secret, theirs = cat(admin, "비밀"), cat(other, "그쪽")
    mark(admin, secret, "https://secret.com/")
    hide(admin, secret), hide(other, theirs)
    assert shown(other, key_for(admin, secret)) == set()
    assert key_for(other, secret) == 404
    assert [key_for(admin, secret, f"00000{n}") for n in range(6)] == [403] * 5 + [429]
    assert key_for(admin, secret) == 429
    # 잊었으면 계정 비밀번호로 새로 정한다
    assert hide(admin, secret, "111111") == 403 and hide(admin, secret, "111111", password="wrong") == 403
    assert hide(admin, secret, "111111", password=PASSWORD) == 204
    assert key_for(admin, secret) == 403
    assert shown(admin, key_for(admin, secret, "111111")) == {"https://secret.com/"}


def test_keys_expire(admin, monkeypatch):
    secret = cat(admin, "비밀")
    mark(admin, secret, "https://secret.com/")
    hide(admin, secret)
    key = key_for(admin, secret)
    now = hidden.time.monotonic()
    monkeypatch.setattr(hidden.time, "monotonic", lambda: now + hidden.IDLE - 5)
    assert shown(admin, key)
    monkeypatch.setattr(hidden.time, "monotonic", lambda: now + 2 * hidden.IDLE - 10)
    assert shown(admin, key)  # 쓰는 동안에는 늘어난다
    monkeypatch.setattr(hidden.time, "monotonic", lambda: now + 4 * hidden.IDLE)
    assert not shown(admin, key)


def test_no_traces_elsewhere(admin):
    plain, secret = cat(admin), cat(admin, "비밀")
    mark(admin, plain, "https://dup.com/", title="같은 곳")
    mark(admin, secret, "https://dup.com/", title="같은 곳", is_favorite=True)
    mark(admin, secret, "https://only.com/")
    hide(admin, secret)
    key = key_for(admin, secret)
    for headers in (None, key):  # 열어 둔 동안에도 남지 않는다
        get = lambda path: admin.get(f"{V}/{path}", headers=headers)  # noqa: E731
        assert get("duplicates").json()["groups"] == []
        assert get("bookmarks/lookup?url=https://only.com").json() == []
        assert "only.com" not in get("export").text and "비밀" not in get("export").text
        assert [c["id"] for c in get("categories").json()] == [plain]
        stats = get("stats").json()
        assert stats["bookmarks"] == 1 and stats["favorites"] == 0 and len(stats["categories"]) == 1
        assert stats["server"]["bookmarks"] == 1
        plan = admin.post(f"{V}/organize/plan", json={"space": "personal"}, headers=headers).json()
        assert "only.com" not in str(plan) and secret not in plan["kept"]
        s = admin.post(f"{V}/bookmarks/suggest", json={"url": "https://only.com/2"}, headers=headers).json()
        assert s["category_id"] != secret
    with SessionLocal() as db:
        assert "https://only.com/" not in set(db.scalars(status._watched()))
        assert "https://dup.com/" in set(db.scalars(status._watched()))
    r = admin.post(f"{V}/import", content='<DL><DT><A HREF="https://only.com/">x</A></DL>', headers={"Content-Type": "text/html"})
    assert r.json()["added"] == 1 and r.json()["duplicates"] == 0


def test_moving_in_clears_the_visits(admin):
    plain, secret = cat(admin), cat(admin, "비밀")
    b, c = mark(admin, plain, "https://b.com/"), mark(admin, plain, "https://c.com/")
    hide(admin, secret)
    key = key_for(admin, secret)
    for x in (b, c):
        admin.post(f"{V}/bookmarks/{x}/visit")
    assert admin.patch(f"{V}/bookmarks/{b}", json={"category_id": secret}, headers=key).status_code == 200
    assert admin.put(f"{V}/bookmarks/order", json={"category_id": secret, "ids": [c, b]}, headers=key).status_code == 204
    assert all(x["last_visited_at"] is None for x in admin.get(f"{V}/board", headers=key).json()["bookmarks"])
    assert shown(admin) == set()
