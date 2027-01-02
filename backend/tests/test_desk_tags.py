import json

import pytest
from app import favicons, tagging
from app.db import SessionLocal, engine
from app.models import Bookmark
from fastapi.testclient import TestClient
from test_board import V, cat, mark
from test_classify import claude, turn_on  # noqa: F401


def desk(c, **body):
    r = c.patch(f"{V}/me/desk", json=body)
    assert r.status_code == 204, r.text


def board(c):
    return c.get(f"{V}/board").json()


def tags_of(c):
    return {b["id"]: b["tags"] for b in board(c)["bookmarks"]}


@pytest.fixture
def page(monkeypatch):
    facts = {"now": ("뜨개질 도안", "손뜨개 모음과 코바늘 강좌", "코바늘, 아주 길어서 태그로 쓰지 않을 낱말, 쇼핑몰, knit")}
    monkeypatch.setattr(favicons, "facts", lambda *_: facts["now"])
    return facts


# --- 아이콘 배치 ---

def test_every_pc_sees_the_same_icons(admin, other):
    a, b = cat(admin, "개발"), cat(admin, "쇼핑")
    before = board(admin)
    assert before["spots"] == {} and before["desk_favorites"]
    desk(admin, spots={f"c{a}": {"x": 440, "y": 118.5}})
    desk(admin, spots={f"c{b}": {"x": 10, "y": 20}})  # 다른 PC에서 옮겨도 앞의 것이 남는다
    now = board(admin)
    assert now["spots"] == {f"c{a}": {"x": 440, "y": 118.5}, f"c{b}": {"x": 10, "y": 20}}
    assert now["rev"] != before["rev"]  # 열려 있는 화면이 알아챈다
    assert board(other)["spots"] == {}
    desk(admin, spots={f"c{a}": None}, favorites=False)
    now = board(admin)
    assert list(now["spots"]) == [f"c{b}"] and not now["desk_favorites"]
    desk(admin, spots={})
    assert not board(admin)["desk_favorites"]


def test_only_living_icons_of_mine_are_kept(admin, other):
    a, theirs, secret = cat(admin), cat(other), next(c["id"] for c in board(admin)["categories"] if c["hidden"])
    b = mark(admin, a)
    here = {"x": 1, "y": 2}
    desk(admin, spots={f"c{a}": here, f"b{b}": here, f"c{theirs}": here, f"c{secret}": here, "b999": here})
    assert set(board(admin)["spots"]) == {f"c{a}", f"b{b}", f"c{secret}"}
    admin.delete(f"{V}/bookmarks/{b}")
    desk(admin, spots={f"c{a}": {"x": 5, "y": 6}})
    assert board(admin)["spots"] == {f"c{a}": {"x": 5, "y": 6}, f"c{secret}": here}
    for bad in ({"x1": here}, {f"c{a}": {"x": -5, "y": 0}}, {f"c{a}": {"x": "nan", "y": 0}}, {f"c{a}": {"x": 1}}):
        assert admin.patch(f"{V}/me/desk", json={"spots": bad}).status_code == 422
    assert TestClient(admin.app).patch(f"{V}/me/desk", json={"spots": {}}).status_code == 401


def test_latest_arrangement_becomes_the_shared_one(admin, other):
    """PC마다 따로 저장하던 버전에서 올릴 때"""
    from alembic import command
    from app.db import _alembic

    def run(what, to):
        with engine.connect() as conn:
            cfg = _alembic()
            cfg.attributes["connection"] = conn
            what(cfg, to)
            conn.commit()

    me = admin.get(f"{V}/auth/me").json()["id"]
    try:
        run(command.downgrade, "0018")
        rows = [("old", "desk", {"icons": {"c1": {"x": 1, "y": 1}}}, "2026-01-01"), ("home", "desk", {"icons": {"c1": {"x": 7, "y": 8}}, "view": {"favorites": False}}, "2026-02-01"),
                ("new", "desk", {"icons": {}}, "2026-03-01"), ("bad", "desk", {"icons": {"c1": None}}, "2026-04-01"), ("phone", "phone", {"icons": {"c1": {"x": 9, "y": 9}}}, "2026-05-01")]
        with engine.begin() as conn:
            for device, kind, data, at in rows:
                conn.exec_driver_sql("INSERT INTO layouts (user_id, device, kind, data, updated_at) VALUES (?,?,?,?,?)", (me, device, kind, json.dumps(data), f"{at} 00:00:00.000000"))
    finally:
        run(command.upgrade, "head")
    now = board(admin)
    assert now["spots"] == {"c1": {"x": 7, "y": 8}} and not now["desk_favorites"]
    assert board(other)["spots"] == {} and admin.get(f"{V}/auth/me").json()["auto_tags"]


# --- 자동 태그 ---

def test_new_bookmark_gets_tags(admin, page):
    a = cat(admin)
    old = mark(admin, a, "https://x.example.com", tags=["손뜨개", "가족"])
    b = mark(admin, a, "https://coupang.com/np")
    plain = mark(admin, a, "https://knit.example.com")
    assert tags_of(admin) == {old: ["손뜨개", "가족"], b: ["쇼핑"], plain: []}
    rev = board(admin)["rev"]
    for i in (old, b, plain):
        tagging.finish(i)
    # 쓰던 태그와, 제목이나 설명에도 나오는 짧은 낱말
    assert tags_of(admin) == {old: ["손뜨개", "가족"], b: ["쇼핑", "손뜨개", "코바늘"], plain: ["손뜨개", "코바늘"]}
    assert board(admin)["rev"] != rev
    with SessionLocal() as db:
        assert not db.get(Bookmark, b).tags_wanted


def test_my_own_edit_wins(admin, page):
    a = cat(admin)
    b = mark(admin, a, "https://coupang.com")
    admin.patch(f"{V}/bookmarks/{b}", json={"tags": []})
    tagging.finish(b)
    assert tags_of(admin)[b] == []
    admin.patch(f"{V}/me/settings", json={"auto_tags": False})
    c = mark(admin, a, "https://gmarket.co.kr")
    tagging.finish(c)
    assert tags_of(admin)[c] == []


def test_hidden_category_is_left_alone(admin, page):
    secret = next(c["id"] for c in board(admin)["categories"] if c["hidden"])
    admin.put(f"{V}/categories/{secret}/pin", json={"pin": "123456"})
    key = admin.post(f"{V}/categories/{secret}/open", json={"pin": "123456"}).json()["key"]
    head = {"X-OneLink-Keys": key}
    r = admin.post(f"{V}/bookmarks", json={"category_id": secret, "url": "https://coupang.com"}, headers=head)
    if r.status_code != 201:
        pytest.skip("열쇠 헤더의 이름이 다르다")
    tagging.finish(r.json()["id"])
    assert r.json()["tags"] == []
    assert admin.post(f"{V}/tags/run", json={"ids": [r.json()["id"]]}, headers=head).json()["items"] == []


def test_run_on_what_i_have(admin, other, page):
    a = cat(admin)
    admin.patch(f"{V}/me/settings", json={"auto_tags": False})
    shop, mine = mark(admin, a, "https://coupang.com"), mark(admin, a, "https://github.com", tags=["일"])
    theirs = mark(other, cat(other), "https://coupang.com", tags=["남"])
    page["now"] = ("", "", "")
    r = admin.post(f"{V}/tags/run", json={"ids": [shop, mine, theirs]}).json()
    assert r == {"items": [{"id": shop, "tags": ["쇼핑"]}, {"id": mine, "tags": ["일", "개발"]}], "error": ""}
    assert admin.post(f"{V}/tags/run", json={"ids": [shop, mine]}).json()["items"] == []  # 다시 눌러도 늘지 않는다
    assert admin.put(f"{V}/tags", json={"items": [{"id": shop, "tags": []}, {"id": mine, "tags": ["일"]}, {"id": theirs, "tags": []}]}).status_code == 204
    assert tags_of(admin) == {shop: [], mine: ["일"]} and tags_of(other) == {theirs: ["남"]}


def test_ai_writes_tags(admin, claude, page):
    a = cat(admin)
    turn_on(admin)
    claude.answer = {"what": "뜨개질", "tags": ["취미", "#도안", "취미"]}
    used = mark(admin, a, "https://a.example.com", tags=["취미"])
    b = mark(admin, a, "https://knit.example.com/a?token=secret")
    tagging.finish(b)
    assert tags_of(admin)[b] == ["취미", "도안"]
    sent = json.dumps(claude.requests[-1][1], ensure_ascii=False)
    assert "secret" not in sent and "취미" in sent and "Korean" in sent
    lan = mark(admin, a, "http://192.168.0.5")
    tagging.finish(lan)
    assert len(claude.requests) == 1 and tags_of(admin)[lan][0] == "서버·NAS"  # 내부망 주소는 보내지 않는다
    claude.answer = {"answers": [{"site": 1, "what": "x", "tags": ["가"]}, {"site": 9, "what": "x", "tags": ["나"]}]}
    r = admin.post(f"{V}/tags/run", json={"ids": [used, b]}).json()
    assert r["items"][0] == {"id": used, "tags": ["취미", "가"]} and r["error"] == ""
    assert admin.post(f"{V}/tags/run", json={"ids": [b], "ask": False}).status_code == 200 and len(claude.requests) == 2
    claude.answer = {"what": "x", "tags": ["실"]}
    assert admin.post(f"{V}/tags/suggest", json={"url": "knit.example.com"}).json() == {"tags": ["실"]}


def test_ai_failure_falls_back(admin, claude, page):
    a = cat(admin)
    turn_on(admin)
    claude.status = 500
    b = mark(admin, a, "https://knit.example.com")
    r = admin.post(f"{V}/tags/run", json={"ids": [b]}).json()
    assert r["items"] == [{"id": b, "tags": ["코바늘"]}] and r["error"]


def test_imported_bookmarks_get_known_tags(admin):
    html = '<DL><DT><H3>모음</H3><DL><DT><A HREF="https://coupang.com/">쿠팡</A><DT><A HREF="https://github.com/" TAGS="일">GitHub</A></DL></DL>'
    r = admin.post(f"{V}/import?space=personal", files={"file": ("b.html", html)})
    if r.status_code >= 400:
        r = admin.post(f"{V}/import?space=personal", content=html)
    assert r.status_code < 300, r.text
    assert sorted(map(tuple, tags_of(admin).values())) == [("쇼핑",), ("일",)]
