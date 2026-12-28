import json

import pytest

from app.db import SessionLocal
from app.models import Trash

from test_board import V, cat, mark


def one(c, id_):
    return next(b for b in c.get(f"{V}/board").json()["bookmarks"] if b["id"] == id_)


def test_app_address_is_kept_through_the_trash(admin):
    b = mark(admin, cat(admin), "https://www.youtube.com/")
    assert (one(admin, b)["app_url"], one(admin, b)["open_in"]) == ("", "ask")
    got = admin.patch(f"{V}/bookmarks/{b}", json={"app_url": " youtube://www.youtube.com/watch?v=a ", "open_in": "app"}).json()
    assert (got["app_url"], got["open_in"]) == ("youtube://www.youtube.com/watch?v=a", "app")
    assert admin.patch(f"{V}/bookmarks/{b}", json={"title": "유튜브"}).json()["open_in"] == "app"
    admin.delete(f"{V}/bookmarks/{b}")
    item = admin.get(f"{V}/admin/trash").json()["items"][0]["id"]
    admin.post(f"{V}/admin/trash/{item}/restore", json={})
    back = admin.get(f"{V}/board").json()["bookmarks"][0]
    assert back["app_url"].startswith("youtube://") and back["open_in"] == "app"
    assert admin.patch(f"{V}/bookmarks/{back['id']}", json={"open_in": "tab"}).status_code == 422


@pytest.mark.parametrize("old, now", [({}, "ask"), ({"app_url": "a://", "app_first": True}, "app"), ({"app_url": "a://", "app_first": False}, "ask")])
def test_trash_from_older_versions(admin, old, now):
    b = mark(admin, cat(admin), "https://a.example/")
    admin.delete(f"{V}/bookmarks/{b}")
    with SessionLocal() as db:
        item = db.query(Trash).one()
        data = json.loads(item.data)
        for key in ("app_url", "open_in"):
            del data["bookmarks"][0][key]
        data["bookmarks"][0] |= old
        item.data = json.dumps(data)
        db.commit()
        id_ = item.id
    assert admin.post(f"{V}/admin/trash/{id_}/restore", json={}).status_code < 300
    back = admin.get(f"{V}/board").json()["bookmarks"][0]
    assert (back["app_url"], back["open_in"]) == (old.get("app_url", ""), now)


@pytest.mark.parametrize("value, ok", [
    ("nmap://", True), ("fb://profile/1", True), ("tel:123", True), ("intent://a#Intent;end", True), ("", True),
    ("https://a.example/", False), ("JavaScript:alert(1)", False), ("data:text/html,x", False), ("file:///etc", False),
    ("youtube", False), ("java\nscript:x", False), ("a b://", False), ("://x", False),
])
def test_which_addresses_are_accepted(admin, value, ok):
    b = mark(admin, cat(admin), "https://a.example/")
    r = admin.patch(f"{V}/bookmarks/{b}", json={"app_url": value})
    assert r.status_code == (200 if ok else 422)
    if not ok:
        assert "youtube://" in r.json()["detail"]


def test_frame_for_opening_the_web(client, tmp_path, monkeypatch):
    monkeypatch.setattr("app.config.STATIC_DIR", tmp_path)
    for name in ("web.html", "index.html"):
        (tmp_path / name).write_text("x")
    assert "frame-ancestors 'self'" in client.get("/web.html").headers["content-security-policy"]
    assert "frame-ancestors 'none'" in client.get("/").headers["content-security-policy"]
