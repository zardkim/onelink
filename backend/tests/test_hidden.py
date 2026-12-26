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


def mine(c):
    return next(x["id"] for x in c.get(f"{V}/board").json()["categories"] if x["hidden"])


def fill(c, *urls, **extra):
    """히든 카테고리에 번호를 정하고 북마크를 담는다."""
    secret = mine(c)
    assert hide(c, secret) == 204
    key = key_for(c, secret)
    ids = [c.post(f"{V}/bookmarks", json={"category_id": secret, "url": u, "title": "x", **extra}, headers=key).json()["id"] for u in urls]
    return secret, key, ids


def shown(c, headers=None):
    return {b["url"] for b in c.get(f"{V}/board", headers=headers).json()["bookmarks"]}


@pytest.fixture(autouse=True)
def fresh():
    pin_limit.clear(), login_limit.clear()


def test_one_per_account(admin, other):
    for c, spare in ((admin, cat(admin)), (other, cat(other))):
        rows = c.get(f"{V}/board").json()["categories"]
        assert [r["hidden"] for r in rows] == [False, True] and rows[1]["name"] == "히든" and not rows[1]["has_pin"]
        # 다른 카테고리는 숨길 수 없고, 히든 카테고리는 지우거나 업무로 옮길 수 없다
        assert hide(c, spare) == 409 and key_for(c, spare) == 409
        assert key_for(c, mine(c)) == 409
        assert c.post(f"{V}/bookmarks", json={"category_id": mine(c), "url": "https://x.com"}).status_code == 423
    secret, key, _ = fill(admin)
    admin.patch(f"{V}/me/settings", json={"work_enabled": True})
    assert admin.delete(f"{V}/categories/{secret}", headers=key).status_code == 409
    assert admin.patch(f"{V}/categories/{secret}", json={"space": "work"}, headers=key).status_code == 409
    assert admin.patch(f"{V}/categories/{secret}", json={"name": "일기"}, headers=key).status_code == 200


def test_stays_last_until_moved(admin):
    ids = lambda: [c["id"] for c in admin.get(f"{V}/board").json()["categories"]]  # noqa: E731
    secret, a, b = mine(admin), cat(admin), cat(admin, "뉴스")
    order = lambda *i: admin.put(f"{V}/categories/order", json={"space": "personal", "ids": i}).status_code  # noqa: E731
    assert ids() == [a, b, secret] and order(b, a, secret) == 204
    c = cat(admin, "셋")
    assert ids() == [b, a, c, secret] and order(secret, a, b, c) == 204
    d = cat(admin, "넷")
    assert ids() == [secret, a, b, c, d]


def test_contents_need_the_pin(admin, other):
    plain, secret = cat(admin), mine(admin)
    mark(admin, plain, "https://plain.com/")
    assert [hide(admin, secret, p) for p in ("12345", "1234567", "12345a", "１２３４５６")] == [422] * 4
    assert hide(other, secret) == 404
    secret, key, (b,) = fill(admin, "https://secret.com/", is_favorite=True)
    with SessionLocal() as db:
        assert PIN not in db.scalar(select(Category.pin_hash).where(Category.id == secret))
    assert shown(admin) == {"https://plain.com/"}
    row = next(c for c in admin.get(f"{V}/board").json()["categories"] if c["id"] == secret)
    assert row["has_pin"] and not row["open"] and "pin_hash" not in row
    # 잠긴 동안에는 안의 것을 고치거나 넣을 수 없다
    assert admin.patch(f"{V}/categories/{secret}", json={"name": "x"}).status_code == 423
    assert admin.delete(f"{V}/categories/{secret}").status_code == 423
    assert admin.post(f"{V}/bookmarks", json={"category_id": secret, "url": "https://x.com"}).status_code == 423
    assert admin.patch(f"{V}/bookmarks/{b}", json={"title": "x"}).status_code == 423
    assert admin.delete(f"{V}/bookmarks/{b}").status_code == 423
    assert admin.put(f"{V}/bookmarks/order", json={"category_id": plain, "ids": [b]}).status_code == 404
    assert shown(admin, key) == {"https://plain.com/", "https://secret.com/"}
    assert shown(admin) == {"https://plain.com/"}  # 열쇠는 그 화면에서만 통한다
    assert admin.post(f"{V}/bookmarks/{b}/visit", headers=key).status_code == 204
    assert all(x["visits"] == 0 and not x["last_visited_at"] for x in admin.get(f"{V}/board", headers=key).json()["bookmarks"])


def test_wrong_pin_is_limited_and_keys_are_personal(admin, other):
    secret, _, _ = fill(admin, "https://secret.com/")
    fill(other)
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
    _, key, _ = fill(admin, "https://secret.com/")
    now = hidden.time.monotonic()
    monkeypatch.setattr(hidden.time, "monotonic", lambda: now + hidden.IDLE - 5)
    assert shown(admin, key)
    monkeypatch.setattr(hidden.time, "monotonic", lambda: now + 2 * hidden.IDLE - 10)
    assert shown(admin, key)  # 쓰는 동안에는 늘어난다
    monkeypatch.setattr(hidden.time, "monotonic", lambda: now + 4 * hidden.IDLE)
    assert not shown(admin, key)


def test_no_traces_elsewhere(admin):
    plain = cat(admin)
    mark(admin, plain, "https://dup.com/", title="x")
    secret, key, _ = fill(admin, "https://dup.com/", "https://only.com/", is_favorite=True)
    for headers in (None, key):  # 열어 둔 동안에도 남지 않는다
        get = lambda path: admin.get(f"{V}/{path}", headers=headers)  # noqa: E731
        assert get("duplicates").json()["groups"] == []
        assert get("bookmarks/lookup?url=https://only.com").json() == []
        assert "only.com" not in get("export").text and "히든" not in get("export").text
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
    plain = cat(admin)
    b, c = mark(admin, plain, "https://b.com/"), mark(admin, plain, "https://c.com/")
    secret, key, _ = fill(admin)
    for x in (b, c):
        admin.post(f"{V}/bookmarks/{x}/visit")
    assert admin.patch(f"{V}/bookmarks/{b}", json={"category_id": secret}, headers=key).status_code == 200
    assert admin.put(f"{V}/bookmarks/order", json={"category_id": secret, "ids": [c, b]}, headers=key).status_code == 204
    assert all(x["last_visited_at"] is None for x in admin.get(f"{V}/board", headers=key).json()["bookmarks"])
    assert shown(admin) == set()


def test_migration_gathers_hidden_categories(tmp_path):
    """0.25.0에서 숨긴 여러 카테고리는 하나로 모이고, 아무것도 드러나지 않는다."""
    import sqlite3
    import subprocess
    import sys

    path = tmp_path / "old.db"
    script = ("import sys; from alembic import command; from alembic.config import Config; from sqlalchemy import create_engine\n"
              "c = Config(); c.set_main_option('script_location', 'migrations')\n"
              f"with create_engine('sqlite:///{path}').begin() as db: c.attributes['connection'] = db; command.upgrade(c, sys.argv[1])")
    up = lambda to: subprocess.run([sys.executable, "-c", script, to], check=True, capture_output=True)  # noqa: E731
    up("0010")
    db = sqlite3.connect(path)
    for n, language in ((1, "ko"), (2, "en")):
        cols = {r[1]: r for r in db.execute("pragma table_info(users)")}
        need = [c for c, r in cols.items() if r[3] and r[4] is None and c != "id"]
        given = {"username": f"u{n}", "username_key": f"u{n}", "password_hash": "x", "role": "user", "theme": "system"}
        db.execute(f"insert into users (id, language, {', '.join(need)}) values (?, ?, {', '.join('?' * len(need))})",
                   [n, language, *(given.get(c, "2026-01-01 00:00:00" if c.endswith("_at") else 1) for c in need)])
    for i, space, pin in ((1, "personal", None), (2, "work", "w"), (3, "personal", "p"), (4, "personal", "q")):
        db.execute("insert into categories (id, user_id, space, name, color, position, is_collapsed, pin_hash) values (?, 1, ?, ?, '#000000', ?, 0, ?)", (i, space, f"c{i}", i, pin))
        cols = {r[1]: r for r in db.execute("pragma table_info(bookmarks)")}
        need = [c for c, r in cols.items() if r[3] and r[4] is None and c not in ("id", "user_id", "category_id")]
        db.execute(f"insert into bookmarks (id, user_id, category_id, {', '.join(need)}) values (?, 1, ?, {', '.join('?' * len(need))})",
                   [i, i, *("2026-01-01 00:00:00" if c.endswith("_at") else "u" if c in ("title", "url", "normalized_url") else 0 for c in need)])
    db.commit(), db.close()
    up("head")
    db = sqlite3.connect(path)
    assert db.execute("select id, user_id, space, name, pin_hash from categories where hidden order by user_id").fetchall()[0] == (3, 1, "personal", "c3", "p")
    assert db.execute("select name, pin_hash from categories where hidden and user_id = 2").fetchall() == [("Hidden", None)]
    assert db.execute("select id, category_id from bookmarks order by id").fetchall() == [(1, 1), (2, 3), (3, 3), (4, 3)]
    assert db.execute("select id from categories where not hidden").fetchall() == [(1,)]
