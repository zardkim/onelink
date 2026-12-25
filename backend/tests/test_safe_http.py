import gzip
import io
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from PIL import Image

from app import favicons, safe_http
from app.safe_http import Blocked, FetchError, fetch, is_allowed


@pytest.mark.parametrize("ip", [
    "127.0.0.1", "127.9.9.9", "0.0.0.0", "169.254.169.254", "224.0.0.1", "255.255.255.255", "::1", "::", "fe80::1",
    "::ffff:127.0.0.1", "::ffff:169.254.169.254", "64:ff9b::7f00:1", "2002:7f00:1::", "::127.0.0.1",
    "100.100.100.200", "fd00:ec2::254", "192.0.2.1", "198.18.0.1", "240.0.0.1",
])
def test_never_allowed(ip):
    assert not is_allowed(ip, True)


@pytest.mark.parametrize("ip", ["10.0.0.1", "172.17.0.1", "192.168.1.1", "100.64.0.1", "fd12::1", "::ffff:192.168.1.1"])
def test_lan_follows_setting(ip):
    assert is_allowed(ip, True) and not is_allowed(ip, False)


def test_public_allowed():
    assert is_allowed("1.1.1.1", False) and is_allowed("2606:4700:4700::1111", False)


@pytest.mark.parametrize("url", ["http://127.0.0.1/", "http://localhost/", "http://2130706433/", "http://0x7f.1/", "http://[::1]/"])
def test_fetch_blocks_loopback(url):
    with pytest.raises(FetchError):
        fetch(url, allow_lan=True, limit=100)


def png():
    out = io.BytesIO()
    Image.new("RGB", (128, 128), "red").save(out, "PNG")
    return out.getvalue()


class Site(BaseHTTPRequestHandler):
    seen_hosts = []

    def do_GET(self):
        self.seen_hosts.append(self.headers["Host"])
        path = self.path.split("?")[0]
        status, headers, body = 200, {"Content-Type": "text/html; charset=euc-kr"}, b""
        if path == "/":
            body = ('<head><title> 한글\n 제목 </title><link rel="icon" type="image/svg+xml" href="a.svg">'
                    '<link rel="shortcut icon" href="/icon.png"></head>').encode("euc-kr")
        elif path == "/icon.png":
            headers, body = {"Content-Type": "image/png"}, png()
        elif path == "/moved":
            status, headers = 302, {"Location": "/"}
        elif path == "/loop":
            status, headers = 302, {"Location": "/loop"}
        elif path == "/inside":
            status, headers = 302, {"Location": "http://blocked.test/"}
        elif path == "/file":
            status, headers = 302, {"Location": "file:///etc/passwd"}
        elif path == "/bomb":
            headers, body = {"Content-Encoding": "gzip"}, gzip.compress(b"0" * 5_000_000)
        else:
            status = 404
        self.send_response(status)
        for k, v in {**headers, "Content-Length": str(len(body))}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def site(monkeypatch):
    """site.test는 허용된 공개 주소로, blocked.test는 차단 주소로 풀리는 상황을 흉내 낸다."""
    server = ThreadingHTTPServer(("127.0.0.1", 0), Site)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_port
    names = {"site.test": "203.0.113.9", "blocked.test": "127.0.0.1"}
    lookup = socket.getaddrinfo

    def resolve(host, port_, *args, **kwargs):
        if host in names:
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (names[host], port_))]
        return lookup(host, port_, *args, **kwargs)

    monkeypatch.setattr(socket, "getaddrinfo", resolve)
    real = is_allowed
    monkeypatch.setattr(safe_http, "is_allowed", lambda ip, lan: ip == "203.0.113.9" or real(ip, lan))
    connected = []

    original = safe_http.httpcore.SyncBackend.connect_tcp

    def connect(self, host, _port, timeout=None, *_):
        connected.append(host)
        return original(self, "127.0.0.1", port, timeout)

    monkeypatch.setattr(safe_http.httpcore.SyncBackend, "connect_tcp", connect)
    Site.seen_hosts.clear()
    yield connected
    server.shutdown()


def test_connects_to_checked_ip_with_original_host(site):
    assert fetch("http://site.test/moved", allow_lan=False, limit=9999).status == 200
    assert set(site) == {"203.0.113.9"} and set(Site.seen_hosts) == {"site.test"}


def test_redirect_to_blocked_address(site):
    with pytest.raises(Blocked):
        fetch("http://site.test/inside", allow_lan=True, limit=9999)


@pytest.mark.parametrize("path", ["/loop", "/file"])
def test_bad_redirects(site, path):
    with pytest.raises(FetchError):
        fetch("http://site.test" + path, allow_lan=True, limit=9999)


def test_limits_decompressed_size(site):
    assert len(fetch("http://site.test/bomb", allow_lan=False, limit=1000).body) == 1000


def test_look_up_reads_title_and_icon(site):
    title, icon = favicons.look_up("http://site.test/", False)
    assert title == "한글 제목"
    assert Image.open(io.BytesIO(icon)).size == (64, 64)


def test_non_image_is_rejected():
    with pytest.raises(OSError):
        favicons.to_png(b"<svg onload='alert(1)'/>")


def test_home_page_uses_short_site_name():
    page = '<title>긴 홍보 문구</title><meta property="og:site_name" content=" 짧은 이름 ">'.encode()
    assert favicons.parse_page(page, "text/html", "https://a.com/", True)[0] == "짧은 이름"
    assert favicons.parse_page(page, "text/html", "https://a.com/post", False)[0] == "긴 홍보 문구"
