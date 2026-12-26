import json
import threading
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from app import ai, classify, favicons, vault

from test_board import V, cat, mark


@pytest.mark.parametrize("url, site", [
    ("https://aa.b.com/x", "b.com"), ("https://www.b.com", "b.com"), ("https://a.b.co.kr", "b.co.kr"),
    ("https://kb.synology.com", "synology.com"), ("https://jeju.go.kr/x", "jeju.go.kr"),
    ("https://mail.naver.com", "mail.naver.com"), ("https://maps.google.com", "maps.google.com"), ("https://www.naver.com", "naver.com"),
    ("https://me.github.io", "me.github.io"), ("https://me.tistory.com", "me.tistory.com"), ("https://a.synology.me:5001", "a.synology.me"),
    ("https://a.me.iptime.org", "me.iptime.org"), ("https://b.me.synology.me", "me.synology.me"), ("https://a.nurilab.pe.kr", "nurilab.pe.kr"),
    ("http://192.168.0.1:8080", "192.168.0.1"), ("http://1.1.1.1", "1.1.1.1"), ("http://nas.local", "nas.local"),
])
def test_site(url, site):
    assert classify.site_of(url) == site


@pytest.mark.parametrize("url, name", [
    ("https://github.com/a", "개발"), ("https://news.naver.com/x", "뉴스"), ("https://www.naver.com", "업무 도구"),
    ("https://map.naver.com", "여행"), ("https://www.gov.kr", "공공기관"), ("https://jeju.go.kr", "공공기관"),
    ("http://192.168.0.1", "서버·NAS"), ("https://news.example.com", "뉴스"), ("https://anything.ai", "AI"), ("https://platform.openai.com", "AI"),
    ("https://blog.naver.com/me", None), ("https://unknown-place.com", None), ("https://notgithub.com", None), ("https://a.co.kr", None),
])
def test_topic(url, name):
    found = classify.topic(url)
    assert (found and found.name) == name


def test_group_topic():
    pick = lambda site, *urls: getattr(classify.group_topic(site, list(urls)), "name", None)
    assert pick("openai.com", "https://developers.openai.com") == "AI"  # 사이트를 알면 하위 주소의 이름보다 먼저다
    assert pick("b.com", "https://news.b.com", "https://news.b.com/2", "https://shop.b.com") == "뉴스"
    assert pick("b.com", "https://b.com") is None


@pytest.mark.parametrize("category, topic", [
    ("AI 도구", "AI"), ("AI 에이전트", "AI"), ("AI Website Builder", "AI"), ("AI_Tools_Analysis", "AI"), ("Chair", None),
    ("프로그래밍", "개발"), ("개발 자료", "개발"), ("dev", "개발"), ("우리 집 서버", "서버·NAS"), ("News", "뉴스"), ("공공", "공공기관"),
    ("우리 가족", None), ("프로젝트 A", None), ("가져온 북마크", None), ("기타", None), ("news.com", None), ("shop.example.co.kr", None),
])
def test_topic_of_category(category, topic):
    found = classify.topic_of(category)
    assert (found and found.name) == topic


def test_place_gathers_into_the_largest():
    names = {1: "AI 도구", 2: "AI 에이전트", 3: "AI 웹사이트 빌더", 4: "우리 가족", 5: "기타"}
    counts = Counter({1: 2, 2: 7, 3: 1})
    assert classify.place("AI", names, counts, "ai") == (2, None, "ai")
    assert classify.place("쇼핑", names, counts, "ai") == (None, "쇼핑", "ai")
    assert classify.place("우리 가족", names, counts, "ai").category_id == 4
    assert classify.own(names) == {4: "우리 가족"}
    shown = classify.options(names)
    assert "우리 가족" in shown and "기타" in shown and "AI 도구" not in shown


def test_majority():
    names = {1: "개발", 2: "읽을거리", 3: "가져온 북마크"}
    assert classify.majority([2, 2, 1], names) == 2
    assert classify.majority([2, 1], names) is None
    assert classify.majority([3, 3, 3, 1], names) == 1
    assert classify.is_vague("Other") and classify.is_vague("기타 등등") and not classify.is_vague("Mother's recipes")


def test_private():
    assert all(classify.is_private(h) for h in ("nas", "10.0.0.1", "nas.local", "localhost", "[fd00::1]"))
    assert not any(classify.is_private(h) for h in ("a.com", "1.1.1.1"))


def test_answers_with_extra_text():
    assert ai._read('<think>{"x"</think> 답: {"answers": [{"site": 1}]} 끝') == {"answers": [{"site": 1}]}
    assert ai._read('{a} 그래서 {"category": "AI"}') == {"category": "AI"}


class Claude(BaseHTTPRequestHandler):
    """Claude API를 흉내 낸다. SDK가 실제로 보내는 요청을 그대로 확인할 수 있다."""

    requests: list = []
    answer: dict = {}
    stop = "end_turn"
    status = 200

    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _fail(self):
        self._send(Claude.status, {"type": "error", "error": {"type": "x", "message": "no"}})

    def do_GET(self):
        if self.headers["Authorization"] != "Bearer sk-good":
            return self._send(401, {"type": "error", "error": {"type": "authentication_error", "message": "bad"}})
        self._send(200, {"type": "model", "id": self.path.split("?")[0].rsplit("/", 1)[1], "display_name": "x",
                         "created_at": "2026-01-01T00:00:00Z"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        Claude.requests.append((self.headers, body))
        if Claude.status != 200:
            return self._fail()
        self._send(200, {
            "id": "msg_1", "type": "message", "role": "assistant", "model": body["model"], "stop_reason": Claude.stop,
            "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1},
            "content": [{"type": "thinking", "thinking": "", "signature": "x"},
                        {"type": "text", "text": json.dumps(Claude.answer)}],
        })

    def log_message(self, *_):
        pass


@pytest.fixture
def claude(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Claude)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setattr(favicons, "describe", lambda *_: ("뜨개질 도안", "손뜨개 모음"))
    Claude.requests, Claude.stop, Claude.status, ai.last_error = [], "end_turn", 200, ""
    yield Claude
    server.shutdown()


def turn_on(c, key="sk-good", model="claude-opus-5-6"):
    return c.put(f"{V}/admin/ai", json={"provider": "claude", "model": model, "api_key": key})


def ask(c, url="https://knit.example.com/a?token=secret", **extra):
    return c.post(f"{V}/bookmarks/suggest", json={"url": url, **extra}).json()


def provider(r, name="claude"):
    return next(p for p in r.json()["providers"] if p["id"] == name)


def test_key_is_checked_and_never_returned(admin, other, claude):
    assert turn_on(admin, "sk-bad").status_code == 400
    assert not admin.get(f"{V}/admin/ai").json()["enabled"]
    assert turn_on(admin, "키").status_code == 422
    r = turn_on(admin)
    assert r.json()["enabled"] and provider(r)["has_key"]
    assert "sk-good" not in r.text + admin.get(f"{V}/admin/settings").text + admin.get(f"{V}/admin/ai").text
    # 키를 보내지 않으면 저장된 것을 그대로 쓴다
    r = turn_on(admin, "", "claude-haiku-5-5")
    assert provider(r)["has_key"] and provider(r)["model"] == "claude-haiku-5-5"
    for call in (lambda: other.get(f"{V}/admin/ai"), lambda: turn_on(other), lambda: other.delete(f"{V}/admin/ai"),
                 lambda: other.delete(f"{V}/admin/ai/claude/key"),
                 lambda: other.post(f"{V}/admin/ai/models", json={"provider": "local", "url": "http://a"})):
        assert call().status_code == 403
    assert not admin.delete(f"{V}/admin/ai").json()["enabled"]
    assert turn_on(admin, "").json()["enabled"]
    r = admin.delete(f"{V}/admin/ai/claude/key")
    assert not r.json()["enabled"] and not provider(r)["has_key"]


def test_settings_from_before_other_providers(admin, claude):
    """0.6.0에서 켜 둔 Claude 설정이 그대로 이어진다."""
    from app.db import SessionLocal
    from app.settings import get_text, put
    with SessionLocal() as db:
        for key, value in {"ai_enabled": "1", "ai_key": "sk-good", "ai_model": "claude-sonnet-5-6"}.items():
            put(db, key, value)
        db.commit()
        vault.prepare(db)
        saved = get_text(db, "ai_key")
        assert saved.startswith("enc:") and "sk-good" not in saved
        vault.prepare(db)
        assert get_text(db, "ai_key") == saved  # 두 번 암호화하지 않는다
    r = admin.get(f"{V}/admin/ai")
    assert r.json()["enabled"] and r.json()["provider"] == "claude" and provider(r)["model"] == "claude-sonnet-5-6"
    claude.answer = {"what": "강의", "category": "교육"}
    assert ask(admin, ask=True)["new_name"] == "교육"


@pytest.mark.parametrize("model", list(ai.PROVIDERS["claude"].models))
def test_ai_picks_category(admin, claude, model):
    hobby = cat(admin, "취미")
    assert ask(admin) == {"category_id": None, "new_name": None, "source": None, "can_ask": False}
    turn_on(admin, model=model)
    assert ask(admin)["can_ask"] and claude.requests == []
    claude.answer = {"what": "뜨개질", "category": "취미"}
    assert ask(admin, ask=True) == {"category_id": hobby, "new_name": None, "source": "ai", "can_ask": False}
    headers, body = claude.requests[0]
    assert "secret" not in json.dumps(body) and "뜨개질" in json.dumps(body, ensure_ascii=False)
    assert body["model"] == model and body["output_config"]["effort"] == "low"
    assert ("fallbacks" in body) == ("anthropic-beta" in headers) == (model != "claude-haiku-5-5")


def test_ai_chooses_only_from_the_list(admin, claude):
    study = cat(admin, "공부")
    turn_on(admin)
    claude.answer = {"what": "강의", "category": "교육"}
    assert ask(admin, ask=True)["category_id"] == study  # 같은 뜻의 내 카테고리를 쓴다
    names = claude.requests[-1][1]["output_config"]["format"]["schema"]["properties"]["category"]["enum"]
    assert "AI" in names and "기타" in names and "공부" not in names
    for answer in ("AI 에이전트", "기타", None):
        claude.answer = {"what": "?", "category": answer}
        assert ask(admin, ask=True)["source"] is None


def test_ai_failure(admin, claude):
    turn_on(admin)
    claude.answer = {"what": "강의", "category": "교육"}
    claude.stop = "refusal"
    assert ask(admin, ask=True)["source"] is None
    claude.stop, claude.status = "end_turn", 429
    assert ask(admin, ask=True)["source"] is None
    assert "한도" in admin.get(f"{V}/admin/ai").json()["last_error"]
    assert len(claude.requests) == 2  # 다시 시도하느라 요금이 늘지 않는다


def test_ai_is_not_asked_when_not_needed(admin, claude):
    a = cat(admin, "내 것")
    turn_on(admin)
    mark(admin, a, "https://known.example.com/1")
    assert ask(admin, "https://other.example.com/2", ask=True)["source"] == "history"
    assert ask(admin, "https://coupang.com/x", ask=True)["new_name"] == "쇼핑"
    assert ask(admin, "http://192.168.0.9", ask=True)["new_name"] == "서버·NAS"
    admin.patch(f"{V}/me/settings", json={"auto_category": False})
    assert ask(admin, ask=True)["source"] is None
    assert claude.requests == []


def test_history_is_mine_only(admin, other):
    a = cat(admin, "비밀")
    mark(admin, a, "https://known.example.com/1")
    assert ask(other, "https://known.example.com/2")["category_id"] is None
    assert admin.post(f"{V}/bookmarks/suggest", json={"url": "https://a.com", "space": "work"}).status_code == 403
