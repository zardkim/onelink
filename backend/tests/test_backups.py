import sqlite3
from datetime import timedelta

import pytest

from app import backups, config
from app.db import engine, utcnow
from test_board import V, cat, mark


@pytest.fixture(autouse=True)
def empty():
    for p in config.BACKUP_DIR.glob("*"):
        p.unlink()
    yield
    backups.last_error = ""


def urls(c):
    return [b["url"] for b in c.get(f"{V}/board").json()["bookmarks"]]


def login(c):
    assert c.post(f"{V}/auth/login", json={"username": "boss", "password": "correct-horse-1"}).status_code == 200


def test_restore_brings_back_everything(admin):
    a = cat(admin)
    mark(admin, a, "https://one.com")
    saved = backups.create("daily")
    assert saved.stat().st_mode & 0o777 == 0o600
    mark(admin, a, "https://two.com")
    engine.dispose()
    assert backups.main([saved.name]) == 0
    assert admin.get(f"{V}/board").status_code == 401  # 다시 로그인해야 한다
    login(admin)
    assert urls(admin) == ["https://one.com"]
    # 되돌리기 직전 상태로도 돌아갈 수 있다
    engine.dispose()
    assert backups.main([backups.found("before-restore")[-1].name]) == 0
    login(admin)
    assert urls(admin) == ["https://one.com", "https://two.com"]


def test_restore_refuses_bad_files(admin):
    mark(admin, cat(admin))
    config.BACKUP_DIR.mkdir(exist_ok=True)
    junk = config.BACKUP_DIR / "onelink-20260101-000000-daily.db"
    junk.write_bytes(b"not a database" * 500)
    newer = backups.create("manual")
    with sqlite3.connect(newer) as db:
        db.execute("update alembic_version set version_num='9999'")
    db.close()
    for name in (junk.name, newer.name, "none.db", "../onelink.db"):
        assert backups.main([name]) == 1
    assert len(urls(admin)) == 1 and not backups.found("before-restore")


def test_daily_once_a_day_and_keeps_seven(admin, monkeypatch):
    now = utcnow()
    for day in range(10):
        monkeypatch.setattr(backups, "utcnow", lambda: now + timedelta(days=day, minutes=day))
        backups.daily()
        backups.daily()
    assert len(backups.found("daily")) == 7
    backups.create("manual")
    assert len(backups.found("daily")) == 7


def test_failure_is_reported(admin, monkeypatch):
    def full(_label):
        raise OSError("disk full")
    monkeypatch.setattr(backups, "create", full)
    backups.daily()
    assert "디스크" in admin.get(f"{V}/admin/backup").json()["error"]


def test_only_admin_can_download(admin, other):
    r = admin.post(f"{V}/admin/backup")
    assert r.status_code == 200 and r.content.startswith(b"SQLite format 3") and "manual.db" in r.headers["content-disposition"]
    assert other.post(f"{V}/admin/backup").status_code == 403 and other.get(f"{V}/admin/backup").status_code == 403
