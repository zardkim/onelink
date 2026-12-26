from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.db import SessionLocal
from app.models import Bookmark

from test_board import V, cat, mark


def visit(c, b):
    return c.post(f"{V}/bookmarks/{b}/visit").status_code


def seen(c, b):
    row = next(x for x in c.get(f"{V}/board").json()["bookmarks"] if x["id"] == b)
    return round(row["visits"], 2), row["last_visited_at"]


def age(b, **ago):
    with SessionLocal() as db:
        db.get(Bookmark, b).last_visited_at -= timedelta(**ago)
        db.commit()


def test_score_counts_and_fades(admin):
    b = mark(admin, cat(admin))
    assert seen(admin, b) == (0, None)
    assert visit(admin, b) == 204 and visit(admin, b) == 204  # 두 번 누르기는 한 번
    score, at = seen(admin, b)
    assert score == 1 and at.endswith("Z")
    age(b, minutes=1)
    visit(admin, b)
    assert seen(admin, b)[0] == 2
    age(b, days=30)
    assert seen(admin, b)[0] == 1
    visit(admin, b)
    assert seen(admin, b)[0] == 2


def test_off_records_nothing_and_clear(admin):
    a = cat(admin)
    b, c = mark(admin, a), mark(admin, a, "https://b.example")
    visit(admin, b), visit(admin, c)
    assert admin.delete(f"{V}/bookmarks/{b}/visit").status_code == 204
    assert seen(admin, b) == (0, None) and seen(admin, c)[0] == 1
    assert admin.patch(f"{V}/me/settings", json={"track_visits": False}).json()["track_visits"] is False
    assert visit(admin, b) == 204 and seen(admin, b) == (0, None)
    assert admin.delete(f"{V}/visits").status_code == 204
    assert seen(admin, c) == (0, None)


def test_only_my_bookmarks(admin):
    from app.main import app
    mine = mark(admin, cat(admin))
    visit(admin, mine)
    admin.post(f"{V}/admin/users", json={"username": "other", "password": "correct-horse-1"})
    other = TestClient(app, base_url=str(admin.base_url), headers=dict(admin.headers))
    assert other.post(f"{V}/auth/login", json={"username": "other", "password": "correct-horse-1"}).status_code in (200, 204)
    assert visit(other, mine) == 404 and other.delete(f"{V}/bookmarks/{mine}/visit").status_code == 404
    assert other.delete(f"{V}/visits").status_code == 204
    assert seen(admin, mine)[0] == 1


@pytest.mark.parametrize("newer", ["keep", "remove"])
def test_merge_adds_visits(admin, newer):
    a = cat(admin)
    keep, gone = mark(admin, a), mark(admin, a)
    visit(admin, keep), visit(admin, gone)
    age(gone if newer == "keep" else keep, days=30)
    assert admin.post(f"{V}/duplicates/merge", json={"keep": keep, "remove": [gone]}).status_code == 204
    score, at = seen(admin, keep)
    assert score == 1.5 and at
