import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from app import ai, classify, favicons, vault

from test_board import V, cat, mark


@pytest.mark.parametrize("url, names, expected", [
    ("https://github.com/a/b", ["뉴스", "개발 자료"], "개발 자료"),
    ("https://news.naver.com/x", ["포털", "News"], "News"),
    ("https://www.naver.com", ["포털", "뉴스"], "포털"),
    ("https://docs.example.com/", ["Dev"], None),
    ("https://docs.example.com/", ["dev"], None),
    ("https://openai.com", ["mail", "AI"], "AI"),
    ("https://openai.com", ["mail", "Chair"], None),
    ("http://192.168.0.1:8080", ["우리 집 서버"], "우리 집 서버"),
    ("https://www.gov.kr", ["공공기관"], "공공기관"),
    ("https://jeju.go.kr/x", ["공공"], "공공"),
])
def test_rules_pick_existing_category(url, names, expected):
    names = dict(enumerate(names, 1))
    choice = classify.by_rules(url, names, [])
    if expected is None and url.startswith("https://docs"):
        expected = "Dev" if "Dev" in names.values() else "dev"
    assert names.get(choice.category_id) == expected


def test_rules_suggest_new_name_or_nothing():
    assert classify.by_rules("https://coupang.com", {1: "개발"}, []) == (None, "쇼핑", "rule")
    for url in ("https://unknown-place.com", "https://a.co.kr", "https://blog.naver.com/me", "https://notgithub.com"):
        assert classify.by_rules(url, {1: "개발"}, []) == (None, None, None)


def test_history_needs_majority():
    names = {1: "개발", 2: "읽을거리"}
    assert classify.by_rules("https://github.com", names, [2, 2, 1]) == (2, None, "history")
    assert classify.by_rules("https://github.com", names, [2, 1]).source == "rule"


def test_what_is_sent_to_ai():
    assert classify.public_part("https://user@www.a.com/%ED%95%9C?token=secret#x") == "a.com/한"
    assert all(classify.is_private(h) for h in ("nas", "10.0.0.1", "nas.local", "localhost", "[fd00::1]"))
    assert not any(classify.is_private(h) for h in ("a.com", "1.1.1.1"))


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
    claude.answer = {"category": "new", "new_name": "뜨개질"}
    assert ask(admin, ask=True)["new_name"] == "뜨개질"


@pytest.mark.parametrize("model", list(ai.PROVIDERS["claude"].models))
def test_ai_picks_category(admin, claude, model):
    hobby = cat(admin, "취미")
    assert ask(admin) == {"category_id": None, "new_name": None, "source": None, "can_ask": False}
    turn_on(admin, model=model)
    assert ask(admin)["can_ask"] and claude.requests == []
    claude.answer = {"category": str(hobby), "new_name": None}
    assert ask(admin, ask=True) == {"category_id": hobby, "new_name": None, "source": "ai", "can_ask": False}
    headers, body = claude.requests[0]
    assert "secret" not in json.dumps(body) and "뜨개질" in json.dumps(body, ensure_ascii=False)
    assert body["model"] == model and body["output_config"]["effort"] == "low"
    assert ("fallbacks" in body) == ("anthropic-beta" in headers) == (model != "claude-haiku-5-5")


def test_ai_new_name_reuses_existing(admin, claude):
    a = cat(admin, "Craft")
    turn_on(admin)
    claude.answer = {"category": "new", "new_name": " 뜨개질\n "}
    assert ask(admin, ask=True)["new_name"] == "뜨개질"
    claude.answer = {"category": "new", "new_name": "craft"}
    assert ask(admin, ask=True)["category_id"] == a


def test_ai_failure_keeps_rule_result(admin, claude):
    turn_on(admin)
    shop = "https://coupang.com/x"
    claude.answer = {"category": "999999", "new_name": None}
    assert ask(admin, shop, ask=True)["new_name"] == "쇼핑"
    claude.stop = "refusal"
    assert ask(admin, shop, ask=True)["new_name"] == "쇼핑"
    claude.stop, claude.status = "end_turn", 429
    assert ask(admin, shop, ask=True)["new_name"] == "쇼핑"
    assert "한도" in admin.get(f"{V}/admin/ai").json()["last_error"]
    assert len(claude.requests) == 3  # 다시 시도하느라 요금이 늘지 않는다


def test_ai_is_not_asked_when_not_needed(admin, claude):
    a = cat(admin, "내 것")
    turn_on(admin)
    mark(admin, a, "https://known.example.com/1")
    assert ask(admin, "https://known.example.com/2", ask=True)["source"] == "history"
    assert ask(admin, "http://192.168.0.9", ask=True)["new_name"] == "내부망"
    admin.patch(f"{V}/me/settings", json={"auto_category": False})
    assert ask(admin, ask=True)["source"] is None
    assert claude.requests == []


def test_history_is_mine_only(admin, other):
    a = cat(admin, "비밀")
    mark(admin, a, "https://known.example.com/1")
    assert ask(other, "https://known.example.com/2")["category_id"] is None
    assert admin.post(f"{V}/bookmarks/suggest", json={"url": "https://a.com", "space": "work"}).status_code == 403
