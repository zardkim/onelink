import json

import pytest

from app.db import SessionLocal
from app.models import Trash

from test_board import V, cat, mark


def one(c, id_):
    return next(b for b in c.get(f"{V}/board").json()["bookmarks"] if b["id"] == id_)


def test_app_address_is_kept_through_the_trash(admin):
    b = mark(admin, cat(admin), "https://www.youtube.com/")
    assert (one(admin, b)["app_url"], one(admin, b)["app_first"]) == ("", False)
    got = admin.patch(f"{V}/bookmarks/{b}", json={"app_url": " youtube://www.youtube.com/watch?v=a ", "app_first": True}).json()
    assert (got["app_url"], got["app_first"]) == ("youtube://www.youtube.com/watch?v=a", True)
    assert admin.patch(f"{V}/bookmarks/{b}", json={"title": "유튜브"}).json()["app_first"]
    admin.delete(f"{V}/bookmarks/{b}")
    item = admin.get(f"{V}/admin/trash").json()["items"][0]["id"]
    admin.post(f"{V}/admin/trash/{item}/restore", json={})
    assert admin.get(f"{V}/board").json()["bookmarks"][0]["app_url"].startswith("youtube://")


def test_trash_from_before_app_addresses(admin):
    b = mark(admin, cat(admin), "https://a.example/")
    admin.delete(f"{V}/bookmarks/{b}")
    with SessionLocal() as db:
        item = db.query(Trash).one()
        data = json.loads(item.data)
        for key in ("app_url", "app_first"):
            del data["bookmarks"][0][key]
        item.data = json.dumps(data)
        db.commit()
        id_ = item.id
    assert admin.post(f"{V}/admin/trash/{id_}/restore", json={}).status_code < 300
    assert admin.get(f"{V}/board").json()["bookmarks"][0]["app_url"] == ""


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
