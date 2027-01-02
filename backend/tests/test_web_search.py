import json
from urllib.parse import parse_qs, urlsplit

import pytest

from app import web_search
from app.safe_http import Blocked, FetchError, Response

V = "/api/v1"
ROW = {"title": "제목", "content": "설명", "url": "https://a.example/"}


@pytest.fixture
def sx(monkeypatch):
    """가짜 SearXNG. 엔진마다 줄 답을 바꿀 수 있다."""
    state = {"asked": [], "status": 200, "error": None, "body": None,
             "google": {"results": [ROW | {"engine": "google cse"}]}, "naver": {"results": [ROW | {"engine": "naver"}]}}

    def fetch(url, **options):
        state["asked"].append((url, options))
        if state["error"]:
            raise state["error"]
        engine = "naver" if "naver" in parse_qs(urlsplit(url).query)["engines"][0] else "google"
        return Response(url, state["status"], "", state["body"] or json.dumps(state[engine]).encode())

    monkeypatch.setattr(web_search, "fetch", fetch)
    return state


def connect(c, url="http://sx.example:8080/search?q=a"):
    return c.put(f"{V}/admin/web-search", json={"url": url})


def find(c, engine="google", q="고양이 & 개"):
    return c.post(f"{V}/web-search", json={"engine": engine, "q": q})


def test_connect_search_disconnect(admin, other, sx):
    assert admin.get(f"{V}/board").json()["web"] is False and find(admin).status_code == 404
    before = other.get(f"{V}/board/rev").json()
    r = connect(admin)
    assert r.json() == {"url": "http://sx.example:8080", "engines": [{"engine": e, "count": 1, "error": ""} for e in ("google", "naver")]}
    assert other.get(f"{V}/board").json()["web"] is True and other.get(f"{V}/board/rev").json() != before
    assert find(other).json() == [{"title": "제목", "url": "https://a.example/", "text": "설명"}]
    url, options = sx["asked"][-1]
    assert parse_qs(urlsplit(url).query) == {"q": ["고양이 & 개"], "format": ["json"], "engines": ["google cse,google"]} and options["allow_lan"]
    assert connect(admin, "").json()["url"] == "" and find(other).status_code == 404


def test_only_admin_connects(client, other, sx):
    assert connect(other).status_code == 403 and other.get(f"{V}/admin/web-search").status_code == 403 and not sx["asked"]


def test_login_needed(admin, sx):
    connect(admin)
    admin.cookies.clear()
    assert find(admin).status_code == 401


@pytest.mark.parametrize("changed, text", [
    ({"status": 403}, "json"), ({"status": 429}, "limiter"), ({"body": b"<html>"}, "답이 아닙니다"), ({"body": b"[]"}, "답이 아닙니다"),
    ({"error": FetchError("x")}, "접속할 수 없습니다"), ({"error": Blocked("x")}, "host.docker.internal")])
def test_bad_server_is_not_saved(admin, sx, changed, text):
    sx.update(changed)
    r = connect(admin)
    assert r.status_code == 400 and text in r.json()["detail"]
    assert admin.get(f"{V}/admin/web-search").json()["url"] == ""


@pytest.mark.parametrize("url", ["ftp://a.example", "http://me:pw@a.example", "a b"])
def test_bad_address(admin, sx, url):
    assert connect(admin, url).status_code == 400 and not sx["asked"]


def test_one_blocked_engine(admin, sx):
    sx["google"] = {"results": [], "unresponsive_engines": [["google", "access denied"]]}
    google, naver = connect(admin).json()["engines"]
    assert "구글에서 결과를 받지 못했습니다" in google["error"] and naver["count"] == 1
    assert find(admin).status_code == 400 and len(find(admin, "naver").json()) == 1
    english = admin.post(f"{V}/web-search", json={"engine": "google", "q": "a"}, headers={"Accept-Language": "en"})
    assert "from Google" in english.json()["detail"]


def test_other_engines_and_bad_links_are_left_out(admin, sx):
    connect(admin)
    sx["naver"] = {"results": [ROW | {"engine": "bing"}]}
    assert "엔진이 없습니다" in find(admin, "naver").json()["detail"]
    sx["naver"] = {"results": []}
    assert find(admin, "naver").json() == []
    bad = [{"engine": "naver", "url": u} for u in ("javascript:alert(1)", "a.example", None, 3)] + ["x"]
    sx["naver"] = {"results": bad + [ROW | {"engine": "naver", "url": f"https://{i}.example/"} for i in range(20)]}
    assert [r["url"] for r in find(admin, "naver").json()] == [f"https://{i}.example/" for i in range(8)]


@pytest.mark.parametrize("raw, base", [("sx.example", "https://sx.example"), ("http://10.0.0.2:8080/", "http://10.0.0.2:8080"), ("https://a.example/searxng/search?q=1#x", "https://a.example/searxng")])
def test_clean_url(raw, base):
    assert web_search.clean_url(raw) == base
