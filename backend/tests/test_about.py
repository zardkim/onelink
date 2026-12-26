from datetime import datetime

from fastapi.testclient import TestClient
from sqlalchemy import update

from app import config
from app.db import SessionLocal, utcnow
from app.main import app
from app.models import Bookmark, SiteCheck
from app.routers import about

from test_board import V, cat, mark


def test_about_and_licenses(admin):
    r = admin.get(f"{V}/about").json()
    assert r["version"] == config.VERSION and r["extension"] and r["license"].startswith("MIT License")
    rows = {p["name"].lower(): p for p in admin.get(f"{V}/licenses").json()}
    assert {"fastapi", "sqlalchemy", "pillow", "python"} <= rows.keys()
    assert rows["fastapi"]["license"] == "MIT" and "Permission is hereby granted" in rows["fastapi"]["text"]
    assert all(p["version"] and p["license"] and p["text"] for p in rows.values() if p["name"] != "Python")
    for path in ("about", "licenses", "stats"):
        assert TestClient(app).get(f"{V}/{path}").status_code == 401


def test_stats(admin, other):
    dev, empty, work = cat(admin), cat(admin, "빈 곳"), None
    a = mark(admin, dev, "https://a.example.com/1", is_favorite=True)
    mark(admin, dev, "https://b.example.com/2")
    b = mark(admin, dev, "https://down.test/")
    off = mark(admin, dev, "https://off.test/")
    mark(other, cat(other), "https://other.test/")
    admin.patch(f"{V}/bookmarks/{off}", json={"check_enabled": False})
    admin.post(f"{V}/bookmarks/{a}/visit")
    with SessionLocal() as db:
        db.merge(SiteCheck(url="https://down.test/", state="down", fail_count=2, checked_at=utcnow()))
        db.execute(update(Bookmark).where(Bookmark.id == b).values(created_at=datetime(2001, 1, 1)))
        db.commit()
    r = admin.get(f"{V}/stats").json()
    assert (r["bookmarks"], r["favorites"], r["broken"], r["opened"]) == (4, 1, 1, 1)
    assert [(c["id"], c["count"], c["broken"]) for c in r["categories"]] == [(dev, 4, 1), (empty, 0, 0)]
    assert r["states"]["down"] == 1 and r["states"]["off"] == 1 and sum(r["states"].values()) == 4
    assert len(r["months"]) == 12 and r["months"][-1]["count"] == 3 and sum(m["count"] for m in r["months"]) == 3
    assert r["sites"] == [{"site": "example.com", "count": 2}]
    assert [x["id"] for x in r["frequent"]] == [a]
    assert r["server"]["users"] == 2 and r["server"]["bookmarks"] == 5 and r["server"]["size"] > 0
    assert other.get(f"{V}/stats").json()["server"] is None and other.get(f"{V}/stats").json()["bookmarks"] == 1
    # 업무 공간은 켰을 때만 센다
    admin.patch(f"{V}/me/settings", json={"work_enabled": True, "track_visits": False})
    mark(admin, cat(admin, "회사", "work"), "https://work.test/")
    r = admin.get(f"{V}/stats").json()
    assert r["bookmarks"] == 5 and r["opened"] is None and r["frequent"] == []
    admin.patch(f"{V}/me/settings", json={"work_enabled": False})
    assert admin.get(f"{V}/stats").json()["bookmarks"] == 4
    assert admin.get(f"{V}/stats?offset=99999").status_code == 422


def test_months_cross_a_year():
    assert about._months(datetime(2026, 3, 5))[0] == "2025-04" and about._months(datetime(2026, 12, 31))[0] == "2026-01"
