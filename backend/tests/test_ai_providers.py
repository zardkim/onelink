"""ChatGPT, Gemini, 로컬 LLM. OpenAI 형식의 API를 흉내 낸 서버로 실제 SDK가 보내는 요청을 확인한다."""

import io
import zipfile
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from app import ai, config, favicons, vault
from test_board import V, cat
from test_classify import ask, provider


class Fake(BaseHTTPRequestHandler):
    requests: list = []
    text = ""
    finish = "stop"
    reject = ""  # 이 옵션이 있으면 400
    error: tuple | None = None

    def _send(self, code, body):
        data = json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.headers["Authorization"] == "Bearer bad":
            return self._send(400, [{"error": {"code": 400, "message": "API key not valid."}}])
        if self.path == "/v1/models":
            return self._send(200, {"object": "list", "data": [{"id": i, "object": "model"} for i in ("qwen:8b", "gemma")]})
        if not self.path.startswith("/v1/models/"):
            return self._send(404, {"error": "none"})
        self._send(200, {"id": self.path.rsplit("/", 1)[1], "object": "model"})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["content-length"])))
        Fake.requests.append((self.headers["Authorization"], body))
        if Fake.error:
            return self._send(*Fake.error)
        if Fake.reject in body:
            return self._send(400, {"error": {"message": "unsupported"}})
        self._send(200, {"id": "x", "object": "chat.completion", "created": 1, "model": body["model"], "choices": [
            {"index": 0, "finish_reason": Fake.finish, "message": {"role": "assistant", "content": Fake.text}}]})

    def log_message(self, *_):
        pass


@pytest.fixture
def fake(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    Fake.base = f"http://127.0.0.1:{server.server_port}"
    for name, value in ai.PROVIDERS.items():
        if value.url:
            monkeypatch.setitem(ai.PROVIDERS, name, value._replace(url=Fake.base + "/v1"))
    monkeypatch.setattr(favicons, "describe", lambda *_: ("뜨개질 도안", ""))
    Fake.requests, Fake.text, Fake.finish, Fake.reject, Fake.error, ai.last_error = [], "", "stop", "", None, ""
    yield Fake
    server.shutdown()


def use(c, name, **extra):
    return c.put(f"{V}/admin/ai", json={"provider": name, **extra})


def answer(category):
    return json.dumps({"what": "뜨개질", "category": category}, ensure_ascii=False)


@pytest.mark.parametrize("name", ["openai", "gemini"])
def test_cloud_provider(admin, fake, name):
    hobby = cat(admin, "취미")
    assert use(admin, name).status_code == 422
    assert use(admin, name, api_key="bad").json()["detail"] == "API 키가 맞지 않습니다."
    r = use(admin, name, api_key="good")
    assert r.json()["provider"] == name and r.json()["enabled"] and '"good"' not in r.text
    fake.text = answer("취미")
    assert ask(admin, ask=True)["category_id"] == hobby
    key, body = fake.requests[0]
    assert key == "Bearer good" and body["model"] == next(iter(ai.PROVIDERS[name].models))
    assert body["response_format"]["json_schema"]["strict"] and body["reasoning_effort"] == "low"
    assert "secret" not in json.dumps(body)


def test_model_without_reasoning_option(admin, fake):
    use(admin, "openai", api_key="good", model="gpt-other")
    fake.reject, fake.text = "reasoning_effort", answer("교육")
    assert ask(admin, ask=True)["new_name"] == "교육"
    assert [r[1]["model"] for r in fake.requests] == ["gpt-other"] * 2


@pytest.mark.parametrize("error, message", [
    ((400, [{"error": {"message": "Please pass a valid API key"}}]), "API 키가"),
    ((429, {"error": {"message": "x", "code": "insufficient_quota"}}), "크레딧"),
    ((429, {"error": {"message": "slow down"}}), "한도"),
    ((500, {"error": {"message": "x"}}), "(500)"),
])
def test_errors(admin, fake, error, message):
    use(admin, "gemini", api_key="good")
    fake.error = error
    assert ask(admin, ask=True)["source"] is None
    assert message in admin.get(f"{V}/admin/ai").json()["last_error"] and len(fake.requests) == 1


def test_local_llm(admin, fake):
    hobby = cat(admin, "취미")
    find = lambda url: admin.post(f"{V}/admin/ai/models", json={"provider": "local", "url": url})
    assert find(fake.base).json() == ["gemma", "qwen:8b"]
    assert find(fake.base + "/wrong").status_code == 400 and find("http://127.0.0.1:9").status_code == 400
    for bad in ("", "ftp://a", "192.168.0.1:11434", "http://a:x", "http://u:p@a", "http://a/?x=1"):
        assert find(bad).status_code == 422, bad
    assert use(admin, "local", url=fake.base).status_code == 422  # 모델을 고르지 않음
    assert use(admin, "local", url=fake.base, model="none").status_code == 400
    r = use(admin, "local", url=fake.base + "/", model="qwen:8b")
    assert r.json()["enabled"] and provider(r, "local")["url"] == fake.base + "/v1"
    # 옵션을 모르는 서버, 생각과 설명을 붙이는 모델
    fake.reject = "response_format"
    fake.text = "<think>{maybe}</think>답입니다.\n```json\n" + answer("취미") + "\n```"
    assert ask(admin, ask=True)["category_id"] == hobby
    sent = [{"response_format", "reasoning_effort"} & body.keys() for _, body in fake.requests]
    assert sent == [{"response_format", "reasoning_effort"}, {"response_format"}, set()]


@pytest.mark.parametrize("text", ["", "모르겠습니다", "{}", "[1]", '{"category": "AI 에이전트"}', "{x}"])
def test_unreadable_answer(admin, fake, text):
    use(admin, "local", url=fake.base, model="gemma")
    fake.text = text
    assert ask(admin, ask=True)["source"] is None
    assert "읽지 못했습니다" in admin.get(f"{V}/admin/ai").json()["last_error"]


def test_saved_local_key_is_not_sent_elsewhere(admin, fake):
    use(admin, "local", url=fake.base, model="gemma", api_key="local-key")
    fake.text = answer("교육")
    ask(admin, ask=True)
    r = use(admin, "local", url=fake.base.replace("127.0.0.1", "localhost"), model="gemma")
    assert not provider(r, "local")["has_key"]
    ask(admin, ask=True)
    assert [k for k, _ in fake.requests] == ["Bearer local-key", "Bearer none"]


def test_each_provider_keeps_its_own_key(admin, fake):
    use(admin, "openai", api_key="one")
    use(admin, "gemini", api_key="two")
    r = admin.delete(f"{V}/admin/ai/openai/key")
    assert r.json()["enabled"] and r.json()["provider"] == "gemini" and not provider(r, "openai")["has_key"]


def test_environment_is_not_used(admin, fake, monkeypatch):
    for name in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.setenv(name, "from-env")
    assert not any(p["has_key"] for p in admin.get(f"{V}/admin/ai").json()["providers"])
    assert use(admin, "openai").status_code == 422


def test_key_is_encrypted_and_backup_alone_is_useless(admin, fake, monkeypatch, tmp_path):
    secret = "sk-very-secret-value"
    use(admin, "openai", api_key=secret)
    assert secret.encode() not in zipfile.ZipFile(io.BytesIO(admin.get(f"{V}/admin/backup/" + admin.post(f"{V}/admin/backup").json()["items"][0]["name"]).content)).read("onelink.db")
    for path in config.DATA_DIR.glob("onelink.db*"):
        assert secret.encode() not in path.read_bytes()
    assert (config.DATA_DIR / "secret.key").stat().st_mode & 0o777 == 0o600
    # 열쇠가 다른 서버에서 같은 DB를 쓰는 경우
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    vault._box.cache_clear()
    try:
        r = admin.get(f"{V}/admin/ai")
        assert not r.json()["enabled"] and provider(r, "openai")["key_lost"] and not provider(r, "openai")["has_key"]
        r = use(admin, "openai", api_key="new")
        assert r.json()["enabled"] and not provider(r, "openai")["key_lost"]
    finally:
        vault._box.cache_clear()


def test_damaged_secret_file_does_not_stop_the_server(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DATA_DIR", tmp_path)
    (tmp_path / "secret.key").write_text("broken")
    vault._box.cache_clear()
    try:
        assert vault.unseal(vault.seal("키")) == "키"
        assert (tmp_path / "secret.key.damaged").exists()
    finally:
        vault._box.cache_clear()
