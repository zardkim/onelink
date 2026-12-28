import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from sqlalchemy import select, update

from app import favicons, safe_http, status
from app.db import SessionLocal, utcnow
from app.models import Bookmark, SiteCheck, User
from app.safe_http import FetchError, fetch

from test_board import V, cat, mark
from test_wallpaper import picture

seen: list[tuple[str, str]] = []


class Site(BaseHTTPRequestHandler):
    def reply(self, code, **headers):
        self.send_response(code)
        for key, value in headers.items():
            self.send_header(key.replace("_", "-"), value)
        self.end_headers()

    def answer(self):
        path = self.path
        seen.append((self.command, path))
        if path.startswith("/code/"):
            return self.reply(int(path.split("/")[2]), Content_Length="0")
        if path == "/no-head":
            return self.reply(405 if self.command == "HEAD" else 200, Content_Encoding="br", Content_Length="0")
        if path.startswith("/flaky/"):  # 앞의 몇 번은 실패한다
            tries = sum(p == path for _, p in seen)
            return self.reply(200 if tries > int(path.split("/")[2]) else 530, Content_Length="0")
        if path == "/challenge":
            return self.reply(503, cf_mitigated="challenge", Content_Length="0")
        if path == "/moved":
            return self.reply(302, Location="/code/404")
        if path == "/loop":
            return self.reply(302, Location="/loop")
        if path == "/drip":
            try:
                for _ in range(200):
                    self.wfile.write(b"H")
                    time.sleep(0.05)
            except OSError:
                pass
            return
        self.reply(200, Content_Length="0")

    do_GET = do_HEAD = answer

    def log_message(self, *_):
        pass


@pytest.fixture(scope="module")
def port():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server.server_port
    server.shutdown()


@pytest.fixture
def site(port, monkeypatch):
    seen.clear()
    monkeypatch.setattr(safe_http, "is_allowed", lambda *_: True)
    monkeypatch.setattr(status, "SECONDS", 1)
    monkeypatch.setattr(status, "PAUSES", (0, 0, 0))
    real = socket.getaddrinfo

    def resolve(host, *args, **kwargs):
        if host.endswith(".missing"):
            raise socket.gaierror("no such host")
        return real("127.0.0.1" if host.endswith(".example") else host, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    return lambda path, host="a.example": f"http://{host}:{port}{path}"


@pytest.mark.parametrize("path, state", [
    ("/", "ok"), ("/no-head", "ok"), ("/code/204", "ok"), ("/code/401", "limited"), ("/code/403", "limited"),
    ("/code/429", "limited"), ("/code/999", "limited"), ("/loop", "limited"), ("/code/404", "gone"),
    ("/code/410", "gone"), ("/moved", "gone"), ("/challenge", "limited"), ("/flaky/1", "ok"), ("/flaky/3", "ok"), ("/flaky/4", "down"), ("/code/500", "down"), ("/code/503", "down"), ("/drip", "down"),
])
def test_states(site, path, state):
    assert status.probe(site(path), False).state == state


def test_connection_failures(site):
    assert "이름" in status.probe("http://x.missing/", False).reason
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        assert "거부" in status.probe(f"http://a.example:{s.getsockname()[1]}/", False).reason


def test_drip_is_cut_off(site):
    started = time.monotonic()
    with pytest.raises(FetchError):
        fetch(site("/drip"), allow_lan=True, limit=0, seconds=0.5)
    assert time.monotonic() - started < 2


def test_blocked_address_is_unknown():
    result = status.probe("http://127.0.0.1/", True)
    assert result.state == "unknown" and "보안" in result.reason


def rows(c):
    return {b["url"].split("/", 3)[3]: b for b in c.get(f"{V}/board").json()["bookmarks"]}


def age(**delta):
    with SessionLocal() as db:
        db.execute(update(SiteCheck).values(checked_at=utcnow() - timedelta(**delta)))
        db.commit()


def test_sweep_checks_each_url_once(admin, other, site):
    for c in (admin, other):
        mark(c, cat(c), site("/shared"))
    mark(admin, cat(admin), site("/code/404", "b.example"))
    assert not status.sweep()
    assert [p for _, p in seen].count("/shared") == 1
    assert rows(other)["shared"]["state"] == "ok" and rows(admin)["code/404"]["state"] == "gone"
    seen.clear()
    status.sweep()
    assert seen == []  # 아직 다음 차례가 아니다
    age(hours=7)
    status.sweep()
    assert len(seen) == 3


def test_down_needs_two_failures(admin, site):
    b = mark(admin, cat(admin), site("/code/500"))
    status.sweep()
    row = rows(admin)["code/500"]
    assert row["state"] == "unknown" and row["retrying"] and "500" in row["reason"]
    age(minutes=6)
    status.sweep()
    row = rows(admin)["code/500"]
    assert row["state"] == "down" and not row["retrying"] and "500" in row["reason"] and row["checked_at"].endswith("Z")
    admin.patch(f"{V}/bookmarks/{b}", json={"url": site("/")})
    assert rows(admin)[""]["state"] == "unknown"  # 주소를 고치면 이전 결과는 보이지 않는다


def test_manual_check_and_exclude(admin, other, site):
    b = mark(admin, cat(admin), site("/code/500"))
    assert admin.post(f"{V}/bookmarks/{b}/check").json()["state"] == "down"
    assert other.post(f"{V}/bookmarks/{b}/check").status_code == 404
    assert admin.patch(f"{V}/bookmarks/{b}", json={"check_enabled": False}).json()["state"] == "unknown"
    assert admin.post(f"{V}/bookmarks/{b}/check").status_code == 409
    age(hours=48)
    seen.clear()
    status.sweep()
    assert seen == []


def test_check_all_only_mine_and_works_when_schedule_is_off(admin, other, site):
    settings = {"signup_enabled": True, "allow_lan": False, "check_hours": 0}
    assert admin.put(f"{V}/admin/settings", json=settings).status_code == 200
    mark(admin, cat(admin), site("/mine"))
    mark(other, cat(other), site("/theirs"))
    status.sweep()
    assert seen == []
    assert admin.post(f"{V}/status/check-all").json() == {"waiting": 1}
    status.sweep()
    assert {p for _, p in seen} == {"/mine"}
    assert admin.get(f"{V}/status").json() == {"waiting": 0}


def test_check_one_category(admin, other, site):
    settings = {"signup_enabled": True, "allow_lan": False, "check_hours": 0}
    admin.put(f"{V}/admin/settings", json=settings)
    one, two = cat(admin, "하나"), cat(admin, "둘")
    mark(admin, one, site("/one"))
    mark(admin, two, site("/two"))
    skipped = mark(admin, one, site("/skipped"))
    admin.patch(f"{V}/bookmarks/{skipped}", json={"check_enabled": False})
    assert other.post(f"{V}/categories/{one}/check").status_code == 404
    assert admin.post(f"{V}/categories/{one}/check").json() == {"waiting": 1}
    assert admin.get(f"{V}/status", params={"category_id": two}).json() == {"waiting": 0}
    status.sweep()
    assert {p for _, p in seen} == {"/one"}
    assert admin.get(f"{V}/status", params={"category_id": one}).json() == {"waiting": 0}


def test_hidden_work_space_and_stopped_user_are_skipped(admin, other, site):
    admin.patch(f"{V}/me/settings", json={"work_enabled": True})
    mark(admin, cat(admin, space="work"), site("/work"))
    admin.patch(f"{V}/me/settings", json={"work_enabled": False})
    mark(other, cat(other), site("/stopped"))
    with SessionLocal() as db:
        db.execute(update(User).where(User.username == "guest").values(is_active=False))
        db.commit()
    status.sweep()
    assert seen == []


def test_server_offline_keeps_old_states(admin, site, monkeypatch):
    a = cat(admin)
    mark(admin, a, site("/good"))
    status.sweep()
    mark(admin, a, "http://x.missing/new")
    # 다른 사이트는 여전히 되므로 진짜 장애다
    status.sweep()
    with SessionLocal() as db:
        assert db.get(SiteCheck, "http://x.missing/new").fail_count == 1
    mark(admin, a, "http://y.missing/other")
    monkeypatch.setattr(status, "RECHECK", timedelta(0))
    real = status.probe
    monkeypatch.setattr(status, "probe", lambda *_: status.Result("down", "연결할 수 없습니다", False))
    status.sweep()
    with SessionLocal() as db:
        assert db.get(SiteCheck, "http://y.missing/other") is None
        assert db.get(SiteCheck, "http://x.missing/new").fail_count == 1
    monkeypatch.setattr(status, "probe", real)


def test_lan_switch_rechecks_and_tidy(admin, site, monkeypatch):
    b = mark(admin, cat(admin), site("/"))
    status.sweep()
    admin.put(f"{V}/admin/settings", json={"signup_enabled": False, "allow_lan": True, "check_hours": 6})
    assert admin.get(f"{V}/status").json() == {"waiting": 1}
    queued = []
    monkeypatch.setattr(favicons, "enqueue", queued.append)
    with SessionLocal() as db:
        db.execute(update(Bookmark).values(site_checked_at=utcnow() - timedelta(days=31)))
        db.commit()
    status.tidy()
    assert queued == [b]
    admin.delete(f"{V}/bookmarks/{b}")
    status.tidy()
    with SessionLocal() as db:
        assert db.scalars(select(SiteCheck)).all() == []


@pytest.fixture
def cut(monkeypatch):
    """이 이름들로는 접속할 수 없게 만든다."""
    names, real = set(), socket.getaddrinfo

    def resolve(host, *args, **kwargs):
        if host in names:
            raise socket.gaierror("no such host")
        return real(host, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    monkeypatch.setattr(status, "RECHECK", timedelta(0))
    return names


def fails():
    with SessionLocal() as db:
        return {c.url.split("//")[1].split(":")[0]: (c.state, c.fail_count) for c in db.scalars(select(SiteCheck))}


@pytest.mark.parametrize("with_lan", [False, True])
def test_outage_when_everything_is_due_together(admin, site, cut, with_lan):
    a = cat(admin)
    for host in ["a.example", "b.example"] + ["localhost"] * with_lan:
        mark(admin, a, site("/", host))
    status.sweep()
    age(hours=7)
    cut |= {"a.example", "b.example"}
    status.sweep()
    assert {k: v for k, v in fails().items() if k != "localhost"} == {"a.example": ("ok", 0), "b.example": ("ok", 0)}


def test_single_failure_is_recorded_when_others_answer(admin, site, cut):
    a = cat(admin)
    for host in ("a.example", "b.example"):
        mark(admin, a, site("/", host))
    status.sweep()
    age(hours=7)
    cut.add("a.example")
    status.sweep()
    assert fails() == {"a.example": ("ok", 1), "b.example": ("ok", 0)}


def test_check_also_refreshes_the_icon(admin, site, monkeypatch):
    b = mark(admin, cat(admin), site("/"))
    png = picture((16, 16), "PNG")
    monkeypatch.setattr(favicons, "look_up", lambda *_: ("", png))
    with ThreadPoolExecutor(1) as pool:
        monkeypatch.setattr(favicons, "enqueue", lambda id_: pool.submit(favicons.refresh, id_))
        got = admin.post(f"{V}/bookmarks/{b}/check").json()
    assert got["state"] == "ok" and not got["pending"]
    assert admin.get(got["icon"]).status_code == 200


def test_user_confirms_a_limited_site(admin, other, site):
    b = mark(admin, cat(admin), site("/code/403"))
    got = admin.post(f"{V}/bookmarks/{b}/check").json()
    assert (got["state"], got["confirmed"]) == ("limited", False)
    assert other.patch(f"{V}/bookmarks/{b}", json={"limited_ok": True}).status_code == 404
    got = admin.patch(f"{V}/bookmarks/{b}", json={"limited_ok": True}).json()
    assert (got["state"], got["confirmed"], got["reason"]) == ("ok", True, "")
    assert admin.post(f"{V}/bookmarks/{b}/check").json()["confirmed"]  # 다시 확인해도 그대로다
    # 장애나 없어진 페이지는 가리지 않는다
    with SessionLocal() as db:
        db.get(SiteCheck, site("/code/403")).state = "down"
        db.commit()
    assert (rows(admin)["code/403"]["state"], rows(admin)["code/403"]["confirmed"]) == ("down", False)
    assert not admin.patch(f"{V}/bookmarks/{b}", json={"url": site("/code/401")}).json()["confirmed"]
    assert admin.post(f"{V}/bookmarks/{b}/check").json()["state"] == "limited"


@pytest.mark.parametrize("address, state", [("104.16.1.1", "limited"), ("2606:4700::1", "limited"), ("8.8.8.8", "down"), ("", "down")])
def test_connection_cut_on_the_way_to_cloudflare(monkeypatch, address, state):
    calls = []

    def cut_off(*_, **kw):
        calls.append(kw["method"])
        error = FetchError("Connection reset by peer")
        error.address = address
        raise error from ConnectionResetError(104, "Connection reset by peer")

    monkeypatch.setattr(status, "fetch", cut_off)
    monkeypatch.setattr(status, "PAUSES", (0, 0, 0))
    result = status.probe("https://blocked.example/", False)
    assert (result.state, result.answered) == (state, False)
    assert calls == ["HEAD", "GET", "GET", "GET"]


def test_silent_site_is_not_tried_for_too_long(monkeypatch):
    calls = []
    monkeypatch.setattr(status, "PATIENCE", 0)
    monkeypatch.setattr(status, "_try", lambda *_: calls.append(1) or time.sleep(0.01) or status.Result("down", "", False))
    assert status.probe("https://silent.example/", False).state == "down" and len(calls) == 1


def test_address_of_the_failed_connection_is_known(site, monkeypatch):
    monkeypatch.setattr(safe_http._DeadlineStream, "read", lambda *_, **__: (_ for _ in ()).throw(ConnectionResetError(104, "reset")))
    with pytest.raises(FetchError) as caught:
        fetch(site("/"), allow_lan=True, limit=0)
    assert caught.value.address == "127.0.0.1"


def test_first_address_explains_the_failure(monkeypatch):
    """IPv6가 없는 서버에서 '네트워크에 닿을 수 없음'이 진짜 이유를 가리지 않는다."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        monkeypatch.setattr(safe_http, "is_allowed", lambda *_: True)
        real, both = socket.getaddrinfo, [(0, 0, 0, "", ("2001:db8::1", port)), (0, 0, 0, "", ("127.0.0.1", port))]
        monkeypatch.setattr(socket, "getaddrinfo", lambda host, *a, **kw: both if host == "two.example" else real(host, *a, **kw))
        with pytest.raises(FetchError) as caught:
            fetch(f"http://two.example:{port}/", allow_lan=True, limit=0)
    assert any(isinstance(c, ConnectionRefusedError) for c in status._causes(caught.value))


def test_recent_outage_is_checked_again_soon(admin, site):
    b = mark(admin, cat(admin), site("/flaky/4"))
    assert admin.post(f"{V}/bookmarks/{b}/check").json()["state"] == "down"
    age(minutes=20)
    status.sweep()
    assert rows(admin)["flaky/4"]["state"] == "down"
    age(minutes=31)
    status.sweep()
    assert rows(admin)["flaky/4"]["state"] == "ok"
    # 오래 안 열리는 사이트는 평소 주기로 돌아간다
    with SessionLocal() as db:
        db.execute(update(SiteCheck).values(state="down", changed_at=utcnow() - timedelta(days=2)))
        db.commit()
    age(minutes=31)
    seen.clear()
    status.sweep()
    assert seen == []
