import io
import json
import re
import sqlite3
import zipfile
from datetime import datetime, timedelta

import pytest
from PIL import Image

from app import backups, config
from app.db import SessionLocal, engine, utcnow
from app.models import Setting
from test_board import V, cat, mark

D = "a1b2c3d4e5f6"


@pytest.fixture(autouse=True)
def empty():
    def wipe():
        for folder in (config.BACKUP_DIR, config.WALLPAPER_DIR, config.FAVICON_DIR):
            for p in folder.glob("*"):
                p.unlink()
        backups.last_error, backups._retry = "", 0.0
    wipe()
    yield
    wipe()


def urls(c):
    return [b["url"] for b in c.get(f"{V}/board").json()["bookmarks"]]


def login(c):
    assert c.post(f"{V}/auth/login", json={"username": "boss", "password": "correct-horse-1"}).status_code == 200


def listed(c):
    return c.get(f"{V}/admin/backup").json()["items"]


def png(color="red"):
    out = io.BytesIO()
    Image.new("RGB", (40, 40), color).save(out, "PNG")
    return out.getvalue()


def test_restore_from_the_command_line(admin):
    a = cat(admin)
    mark(admin, a, "https://one.com")
    saved = backups.create("auto")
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


def test_restore_brings_back_the_whole_screen(admin):
    """폴더 배치, 폴더 아이콘, 배경 사진, 사이트 아이콘, 태그, 테마까지 그대로 돌아온다."""
    a = cat(admin, "영화")
    b = mark(admin, a, "https://one.com")
    icon = admin.post(f"{V}/icons", content=png(), headers={"Content-Type": "image/png"}).json()["icon"]
    assert admin.patch(f"{V}/categories/{a}", json={"icon": icon}).status_code == 200
    b = b if isinstance(b, int) else b["id"]
    assert admin.patch(f"{V}/bookmarks/{b}", json={"tags": ["가족"], "is_favorite": True}).status_code == 200
    photo = admin.put(f"{V}/me/photo", content=png("blue"), headers={"Content-Type": "image/png"}).json()["photo"]
    assert admin.patch(f"{V}/me/settings", json={"desktop": "windows", "theme": "neon"}).status_code == 200
    place = {"icons": {f"c{a}": {"x": 0.5, "y": 0.25}}, "windows": {str(a): {"mode": "card"}}, "view": {"dock": False}}
    assert admin.put(f"{V}/me/layout", json={"device": D, "kind": "desk", "data": place}).status_code == 204
    config.FAVICON_DIR.mkdir(exist_ok=True)
    favicon = config.FAVICON_DIR / f"{'ab' * 32}.png"
    favicon.write_bytes(png())
    before = admin.get(f"{V}/board").json(), admin.get(f"{V}/auth/me").json()

    name = admin.post(f"{V}/admin/backup").json()["items"][0]["name"]
    # 모두 바꾼다
    admin.delete(f"{V}/categories/{a}")
    admin.delete(f"{V}/me/photo")
    admin.patch(f"{V}/me/settings", json={"desktop": "mac", "theme": "light"})
    admin.put(f"{V}/me/layout", json={"device": D, "kind": "desk", "data": {}})
    later = admin.put(f"{V}/me/photo", content=png("green"), headers={"Content-Type": "image/png"}).json()["photo"]
    favicon.unlink()

    assert admin.post(f"{V}/admin/backup/{name}/restore").status_code == 204
    login(admin)
    assert (admin.get(f"{V}/board").json(), admin.get(f"{V}/auth/me").json()) == before
    assert admin.get(f"{V}/me/layout", params={"device": D, "kind": "desk"}).json() == {"data": place, "own": True}
    assert admin.get(f"{V}/me/photo/{photo}.jpg").status_code == 200 and favicon.is_file()
    assert admin.get(f"{V}/favicons/custom/{icon.removeprefix('img:')}.png").status_code == 200
    assert not list(config.WALLPAPER_DIR.glob(f"*{later}*"))
    # 되돌리기 전의 사진은 그때 만든 백업에 있다
    with zipfile.ZipFile(backups.found("before-restore")[-1]) as pack:
        assert any(later in n for n in pack.namelist())


def test_restore_an_uploaded_file(admin):
    a = cat(admin)
    mark(admin, a, "https://one.com")
    name = admin.post(f"{V}/admin/backup").json()["items"][0]["name"]
    r = admin.get(f"{V}/admin/backup/{name}")
    assert name in r.headers["content-disposition"] and set(zipfile.ZipFile(io.BytesIO(r.content)).namelist()) == {"onelink.db"}
    assert admin.delete(f"{V}/admin/backup/{name}").json()["items"] == []
    mark(admin, a, "https://two.com")
    assert admin.post(f"{V}/admin/restore", content=r.content).status_code == 204
    login(admin)
    assert urls(admin) == ["https://one.com"] and [i["kind"] for i in listed(admin)] == ["before-restore"]
    # 0.38.0까지의 .db 백업
    db = zipfile.ZipFile(io.BytesIO(r.content)).read("onelink.db")
    assert admin.post(f"{V}/admin/restore", content=db).status_code == 204
    login(admin)
    assert not list(config.BACKUP_DIR.glob(".*"))


def test_restore_from_an_older_version(admin, tmp_path):
    from alembic import command
    from app.db import _alembic
    mark(admin, cat(admin), "https://one.com")
    old = tmp_path / "old.db"
    backups._copy_db(old)
    from sqlalchemy import create_engine
    with create_engine(f"sqlite:///{old}").connect() as conn:
        cfg = _alembic()
        cfg.attributes["connection"] = conn
        command.downgrade(cfg, "0014")
        conn.commit()
    assert admin.post(f"{V}/admin/restore", content=old.read_bytes()).status_code == 204
    login(admin)
    assert urls(admin) == ["https://one.com"]
    assert admin.put(f"{V}/me/layout", json={"device": D, "kind": "desk", "data": {}}).status_code == 204
    assert not backups.found("before-update")


def test_failed_restore_puts_everything_back(admin, monkeypatch):
    a = cat(admin)
    mark(admin, a, "https://one.com")
    name = admin.post(f"{V}/admin/backup").json()["items"][0]["name"]
    mark(admin, a, "https://two.com")
    calls, real = [], backups.migrate

    def broken(save=True):
        calls.append(save)
        if len(calls) == 1:
            raise RuntimeError("broken")
        real(save)
    monkeypatch.setattr(backups, "migrate", broken)
    r = admin.post(f"{V}/admin/backup/{name}/restore")
    assert r.status_code == 500 and "되돌리지 못했습니다" in r.json()["detail"] and not backups.restoring
    login(admin)
    assert urls(admin) == ["https://one.com", "https://two.com"]


def test_restore_refuses_bad_files(admin):
    mark(admin, cat(admin))
    config.BACKUP_DIR.mkdir(exist_ok=True)
    good = backups.create("manual")
    pack = zipfile.ZipFile(good)
    db = pack.read("onelink.db")

    def changed(sql):
        with sqlite3.connect(":memory:") as c:
            c.deserialize(db)
            c.execute(sql)
            c.commit()
            return c.serialize()

    def zipped(files):
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as z:
            for name, body in files.items():
                z.writestr(name, body)
        return out.getvalue()
    for body in (b"", b"junk" * 500, b"SQLite format 3\0" + b"x" * 900, zipped({"a.txt": b"1"}), zipped({"onelink.db": b"no"}),
                 changed("update alembic_version set version_num='9999'"), changed("update users set is_active=0"), good.read_bytes()[:-60]):
        r = admin.post(f"{V}/admin/restore", content=body)
        assert r.status_code == 422, r.text
    for name in ("none.db", "../onelink.db", "onelink-20260101-000000-auto.zip"):
        assert backups.main([name]) == 1
        assert admin.post(f"{V}/admin/backup/{name}/restore").status_code in (404, 405)
        assert admin.get(f"{V}/admin/backup/{name}").status_code in (404, 405)
    assert len(urls(admin)) == 1 and not backups.found("before-restore")
    # 다른 곳을 가리키는 이름은 꺼내지 않는다
    evil = zipped({"onelink.db": db, "../../evil.png": b"1", "favicons/../../evil.png": b"1", "wallpapers/x.sh": b"1"})
    assert admin.post(f"{V}/admin/restore", content=evil).status_code == 204
    assert not list(config.DATA_DIR.parent.glob("evil*")) and not list(config.DATA_DIR.rglob("*evil*")) and not list(config.DATA_DIR.rglob("x.sh"))


def test_keeps_only_three_of_any_kind(admin, monkeypatch):
    now = utcnow()
    made = []
    for n, kind in enumerate(["auto", "manual", "before-update", "manual", "auto"]):
        monkeypatch.setattr(backups, "utcnow", lambda n=n: now + timedelta(minutes=n))
        made.append(backups.create(kind).name)
    assert [i["name"] for i in listed(admin)] == made[:1:-1]
    # 가장 오래된 것으로 되돌려도 그 백업은 남는다
    monkeypatch.setattr(backups, "utcnow", lambda: now + timedelta(minutes=9))
    assert admin.post(f"{V}/admin/backup/{made[2]}/restore").status_code == 204
    login(admin)
    names = [i["name"] for i in listed(admin)]
    assert len(names) == 3 and made[2] in names and made[3] not in names


def test_restarting_after_a_failed_update_keeps_good_backups(admin):
    config.BACKUP_DIR.mkdir(exist_ok=True)
    good = backups.create("manual")
    with SessionLocal() as db:
        revision = backups._revision(db.connection().connection)
    for _ in range(5):
        backups.before_update(revision)
    assert len(backups.found("before-update")) == 1 and good.exists()
    backups.before_update("0001")
    assert len(backups.found()) >= 2


def plan(c, **changes):
    body = c.get(f"{V}/admin/settings").json() | changes
    r = c.put(f"{V}/admin/settings", json=body)
    assert r.status_code == 200, r.text
    return r.json()


def test_schedule(admin, monkeypatch):
    clock = [datetime(2026, 12, 30, 12, 0)]  # 수요일

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return clock[0]
    monkeypatch.setattr(backups, "datetime", Clock)
    monkeypatch.setattr(backups, "utcnow", lambda: backups._utc(clock[0]))
    count = [0]
    monkeypatch.setattr(backups, "create", lambda kind: count.__setitem__(0, count[0] + 1))

    def runs(at):
        clock[0] = at
        before = count[0]
        backups.scheduled()
        backups.scheduled()
        return count[0] - before
    day = timedelta(days=1)
    assert runs(datetime(2026, 12, 30, 12)) == 1  # 처음에는 바로 만든다
    assert runs(datetime(2026, 12, 31, 3, 59)) == 0 and runs(datetime(2026, 12, 31, 4, 1)) == 1
    assert plan(admin, backup_every=7, backup_day=4, backup_minute=1410)["backup_every"] == 7  # 금요일 23:30
    assert runs(datetime(2027, 1, 1, 23, 29)) == 0 and runs(datetime(2027, 1, 1, 23, 31)) == 1 and runs(datetime(2027, 1, 7, 12)) == 0
    assert runs(datetime(2027, 1, 10, 9)) == 1  # 꺼져 있던 동안의 것은 켜진 뒤에 한 번
    plan(admin, backup_every=30, backup_day=31, backup_minute=0)
    assert runs(datetime(2027, 1, 30, 23)) == 0 and runs(datetime(2027, 1, 31, 0, 1)) == 1
    assert runs(datetime(2027, 2, 27, 23)) == 0 and runs(datetime(2027, 2, 28, 0, 1)) == 1  # 없는 날이면 마지막 날
    assert admin.get(f"{V}/admin/backup").json()["next"] == backups._utc(datetime(2027, 3, 31)).isoformat() + "Z"
    plan(admin, backup_every=0)
    assert runs(datetime(2027, 6, 1)) == 0 and admin.get(f"{V}/admin/backup").json()["next"] is None
    # 예약을 바꿔도 이미 지난 시각의 것을 바로 만들지는 않는다
    plan(admin, backup_every=1, backup_minute=60)
    assert runs(datetime(2027, 6, 1, 2)) in (0, 1) and runs(datetime(2027, 6, 1, 3)) == 0 and runs(datetime(2027, 6, 1) + day) == 0
    for bad in ({"backup_every": 2}, {"backup_minute": 1440}, {"backup_day": 32}):
        assert admin.put(f"{V}/admin/settings", json=admin.get(f"{V}/admin/settings").json() | bad).status_code == 422


def test_failure_is_reported(admin, monkeypatch):
    tries = []

    def full(_kind):
        tries.append(1)
        raise OSError("disk full")
    monkeypatch.setattr(backups, "create", full)
    backups.scheduled()
    backups.scheduled()
    assert len(tries) == 1 and "디스크" in admin.get(f"{V}/admin/backup").json()["error"]


def test_only_admins(admin, other):
    name = admin.post(f"{V}/admin/backup").json()["items"][0]["name"]
    for method, path in (("GET", "backup"), ("POST", "backup"), ("GET", f"backup/{name}"), ("DELETE", f"backup/{name}"), ("POST", f"backup/{name}/restore"), ("POST", "restore")):
        assert other.request(method, f"{V}/admin/{path}").status_code == 403, path


def test_layout_of_each_device(admin, other):
    def get(c, device, kind="desk"):
        return c.get(f"{V}/me/layout", params={"device": device, "kind": kind}).json()

    def put(c, device, data, kind="desk"):
        return c.put(f"{V}/me/layout", json={"device": device, "kind": kind, "data": data}).status_code
    assert get(admin, D) == {"data": None, "own": False}
    assert put(admin, D, {"icons": {"c1": 1}}) == 204
    assert get(admin, D)["own"] and get(admin, "newdevice1") == {"data": {"icons": {"c1": 1}}, "own": False}
    assert get(admin, "newdevice1", "phone")["data"] is None and get(other, D) == {"data": None, "own": False}
    assert put(admin, "../x", {}) == 422 and put(admin, D, {"x": "y" * 300_001}) == 422
    for n in range(12):
        assert put(admin, f"device{n:04}", {"n": n}) == 204
    assert not get(admin, D)["own"] and get(admin, "device0011")["own"]
    with SessionLocal() as db:
        assert db.query(Setting).filter(Setting.key.like("layout%")).count() == 0
