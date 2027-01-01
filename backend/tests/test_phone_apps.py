import copy
import json

import pytest

from app import app_list, changes, config, phone_apps
from app.safe_http import FetchError, Response

GROUP = {"group": "검색|Search", "icon": "search", "color": "#2563eb",
         "apps": [["one://", "하나|One", "=one.example two.example/path", "com.one.app https://one.example/"], ["two://", "둘|Two"]]}
LIST = {"revision": 5, "updated": "2026-12-31", "groups": [GROUP]}


@pytest.fixture(autouse=True)
def fresh(monkeypatch, tmp_path):
    bundled = tmp_path / "bundled.json"
    bundled.write_text(json.dumps(LIST), "utf-8")
    monkeypatch.setattr(config, "APPS_FILE", bundled)
    monkeypatch.setattr(config, "NEW_APPS_FILE", tmp_path / "apps.json")
    for name, value in (("_current", None), ("_next", phone_apps.datetime.min), ("checked_at", None), ("last_error", "")):
        monkeypatch.setattr(phone_apps, name, value)


@pytest.fixture
def web(monkeypatch):
    """인터넷의 목록. 값을 바꾸면 다음에 그것을 받는다."""
    state = {"status": 200, "body": b"", "asked": 0}

    def fetch(url, **_):
        state["asked"] += 1
        if state["status"] == 0:
            raise FetchError("끊김")
        return Response(url, state["status"], "text/plain", state["body"])

    monkeypatch.setattr(phone_apps, "fetch", fetch)
    state["put"] = lambda **changed: state.update(status=200, body=json.dumps(LIST | changed).encode())
    return state


def restart(monkeypatch):
    monkeypatch.setattr(phone_apps, "_current", None)


def test_bundled_list_is_correct():
    data = json.loads((config.Path(__file__).parents[2] / "apps/apps.json").read_text("utf-8"))
    clean, wrong = app_list.check(data)
    assert wrong == [] and sum(len(g["apps"]) for g in clean["groups"]) > 200


def test_newer_list_is_used_and_kept(client, admin, web, monkeypatch):
    before = client.get("/api/v1/board").json()
    assert before["apps"] == 5
    web["put"](revision=6, updated="2027-01-02", groups=[GROUP, GROUP | {"group": "새것|New"}])
    r = client.post("/api/v1/admin/apps").json()
    assert (r["revision"], r["count"], r["updated"], r["error"]) == (6, 4, "2027-01-02", "") and r["checked_at"]
    after = client.get("/api/v1/board").json()
    assert after["apps"] == 6 and after["rev"] != before["rev"]
    assert [g["group"] for g in client.get("/api/v1/apps").json()["groups"]] == ["검색|Search", "새것|New"]
    restart(monkeypatch)
    assert phone_apps.current()["revision"] == 6
    config.APPS_FILE.write_text(json.dumps(LIST | {"revision": 7}), "utf-8")  # 더 새 이미지로 바꿈
    restart(monkeypatch)
    assert phone_apps.current()["revision"] == 7


@pytest.mark.parametrize("revision", [4, 5])
def test_old_list_is_ignored(web, revision):
    web["put"](revision=revision, groups=[GROUP | {"group": "옛것|Old"}])
    rev = changes.rev(1)
    assert phone_apps.refresh() is False
    assert phone_apps.current()["groups"][0]["group"] == "검색|Search" and phone_apps.last_error == "" and changes.rev(1) == rev


@pytest.mark.parametrize(("status", "body"), [
    (0, b""), (404, b"404"), (200, b"<html>"), (200, b"[]"), (200, b"\xff\xfe\x00"), (200, b'{"revision": 9, "updated": "2027-01-01", "groups": []}'),
    (200, b'{"revision": "9", "updated": "2027-01-01", "groups": [1]}'), (200, b'{"revision": 9, "updated": "x", "groups": [1]}'), (200, b"[" * 100_000)])
def test_broken_answer_keeps_the_list(client, admin, web, status, body):
    web.update(status=status, body=body)
    r = client.post("/api/v1/admin/apps", headers={"Accept-Language": "en"})
    assert r.status_code == 502 and r.json()["detail"].startswith("Couldn't get")
    assert client.get("/api/v1/admin/apps").json()["error"]
    assert phone_apps.current()["revision"] == 5 and not config.NEW_APPS_FILE.exists()


def test_damaged_saved_file_falls_back(monkeypatch):
    config.NEW_APPS_FILE.write_text("{", "utf-8")
    assert phone_apps.current()["revision"] == 5


@pytest.mark.parametrize("row", [
    ["javascript:alert(1)", "가|A"], ["https://a.example/", "가|A"], ["", "가|A"], ["a://", "가"], ["a://", "가|"], ["a://", "가|A", "a b"],
    ["a://", "가|A", "", "com.a.b http://a.example/"], ["a://", "가|A", "", "com.a.b;end"], ["a://", "가|A", "", "", "http://a.example/"], ["a://", "가|A", "", "", "https://a.example/* x"], ["a://", 1], "a://", ["a://"], ["a://" + "x" * 600, "가|A"]])
def test_bad_rows_are_dropped(row):
    data = copy.deepcopy(LIST)
    data["groups"][0]["apps"].append(row)
    clean, wrong = app_list.check(data)
    assert len(wrong) == 1 and [a[0] for a in clean["groups"][0]["apps"]] == ["one://", "two://"]


def test_addresses_an_iphone_app_opens():
    row = ["itms-apps://apps.apple.com/kr/app/id1", "가|A", "a.example", "", "https://a.example/* https://b.example/x?y=1"]
    clean, wrong = app_list.check(LIST | {"groups": [GROUP | {"apps": [row]}]})
    assert wrong == [] and clean["groups"][0]["apps"] == [row]


def test_later_additions_are_ignored():
    clean, wrong = app_list.check(LIST | {"more": 1, "groups": [GROUP | {"more": 1, "apps": [["a://", "가|A", "", "", "", {"more": 1}]]}]})
    assert wrong == [] and clean["groups"][0]["apps"] == [["a://", "가|A", "", "", ""]]


def test_checks_once_a_day_unless_off(client, admin, web, monkeypatch):
    web["put"]()
    settings = client.get("/api/v1/admin/settings").json()
    assert settings["apps_update"] is True or settings["apps_update"] == 1
    client.put("/api/v1/admin/settings", json=settings | {"apps_update": False})
    phone_apps.scheduled()
    assert web["asked"] == 0
    client.put("/api/v1/admin/settings", json=settings | {"apps_update": True})
    phone_apps.scheduled()
    phone_apps.scheduled()
    assert web["asked"] == 1 and phone_apps._next - phone_apps.checked_at == phone_apps.EVERY
    now = phone_apps.checked_at
    monkeypatch.setattr(phone_apps, "utcnow", lambda: now + phone_apps.EVERY)
    web["status"] = 0
    phone_apps.scheduled()
    assert web["asked"] == 2 and phone_apps._next == now + phone_apps.EVERY + phone_apps.AGAIN


def test_who_may_ask(client, admin, other):
    assert other.get("/api/v1/apps").status_code == 200
    assert other.get("/api/v1/admin/apps").status_code == 403 and other.post("/api/v1/admin/apps").status_code == 403
    other.cookies.clear()
    assert other.get("/api/v1/apps").status_code == 401
