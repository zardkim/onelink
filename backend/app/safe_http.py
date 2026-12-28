"""사용자가 입력한 주소로 서버가 접속할 때 쓰는 유일한 통로(SSRF 방지).

이름을 IP로 바꾼 뒤 그 IP를 검사하고, 검사한 바로 그 IP로 접속한다.
리다이렉트도 한 번씩 다시 이 과정을 거친다.
"""

import ipaddress
import socket
import ssl
import time
import zlib
from dataclasses import dataclass, field
from urllib.parse import quote, urljoin, urlsplit

import certifi
import httpcore

from .urls import InvalidUrl, ascii_host, clean, netloc

MAX_REDIRECTS = 5
USER_AGENT = "Mozilla/5.0 (compatible; OneLink)"

LAN = [
    ipaddress.ip_network(n)
    for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "100.64.0.0/10", "fc00::/7")
]
# 안에 IPv4 주소를 숨길 수 있는 IPv6 변환 대역과, 사설 대역에 속한 클라우드 메타데이터 주소.
NEVER = [
    ipaddress.ip_network(n)
    for n in ("64:ff9b::/96", "64:ff9b:1::/48", "2002::/16", "2001::/32", "::/96",
              "100.100.100.200/32", "fd00:ec2::254/128", "fd20:ce::254/128")
]


class FetchError(Exception):
    address = ""  # 마지막으로 접속한 IP. 접속하기 전에 실패했으면 비어 있다


class Blocked(FetchError):
    pass


class TooManyRedirects(FetchError):
    pass


@dataclass
class Response:
    url: str
    status: int
    content_type: str
    body: bytes
    headers: dict[bytes, str] = field(default_factory=dict)


def is_allowed(address: str, allow_lan: bool) -> bool:
    ip = ipaddress.ip_address(address.partition("%")[0])
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    if ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified:
        return False
    if any(ip in net for net in NEVER if net.version == ip.version):
        return False
    if any(ip in net for net in LAN if net.version == ip.version):
        return allow_lan
    return ip.is_global


class _DeadlineStream(httpcore.NetworkStream):
    """응답을 한 글자씩 흘려 보내며 작업 스레드를 붙잡아 두는 사이트를 끊는다."""

    def __init__(self, inner: httpcore.NetworkStream, deadline: float):
        self.inner, self.deadline = inner, deadline

    def _left(self, timeout, error):
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise error("응답 시간이 초과되었습니다.")
        return left if timeout is None else min(left, timeout)

    def read(self, max_bytes, timeout=None):
        return self.inner.read(max_bytes, self._left(timeout, httpcore.ReadTimeout))

    def write(self, buffer, timeout=None):
        self.inner.write(buffer, self._left(timeout, httpcore.WriteTimeout))

    def close(self):
        self.inner.close()

    def start_tls(self, ssl_context, server_hostname=None, timeout=None):
        left = self._left(timeout, httpcore.ConnectTimeout)
        return _DeadlineStream(self.inner.start_tls(ssl_context, server_hostname, left), self.deadline)

    def get_extra_info(self, info):
        return self.inner.get_extra_info(info)


class _GuardedBackend(httpcore.NetworkBackend):
    def __init__(self, allow_lan: bool, deadline: float):
        self.allow_lan, self.deadline = allow_lan, deadline
        self.inner = httpcore.SyncBackend()
        self.address = ""

    def connect_tcp(self, host, port, timeout=None, local_address=None, socket_options=None):
        try:
            found = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except (OSError, UnicodeError) as exc:
            raise httpcore.ConnectError("사이트 이름을 찾을 수 없습니다.") from exc
        allowed = [a for a in dict.fromkeys(i[4][0] for i in found) if is_allowed(a, self.allow_lan)]
        if not allowed:
            raise Blocked("보안 정책상 서버가 접속하지 않는 주소입니다.")
        # IPv6가 없는 환경이 많아 IPv4를 먼저 시도한다.
        allowed.sort(key=lambda a: ":" in a)
        failed = None
        for address in allowed[:3]:
            left = self.deadline - time.monotonic()
            if left <= 0:
                break
            # 다음 주소가 있으면 응답 없는 주소에 시간을 다 쓰지 않는다.
            most = min(left, timeout or left, 6 if address == allowed[:3][-1] else 4)
            try:
                stream = self.inner.connect_tcp(address, port, most, local_address, socket_options)
            except (httpcore.ConnectError, httpcore.ConnectTimeout) as exc:
                failed = failed or exc  # 뒤의 IPv6 실패가 진짜 이유를 가리지 않게 첫 실패를 알린다
                continue
            self.address = address
            return _DeadlineStream(stream, self.deadline)
        raise failed or httpcore.ConnectTimeout("응답 시간이 초과되었습니다.")


def _read(response, limit: int, deadline: float) -> bytes:
    headers = {k.lower(): v.lower() for k, v in response.headers}
    encoding = headers.get(b"content-encoding", b"identity")
    if encoding not in (b"identity", b"gzip", b""):
        raise FetchError("지원하지 않는 압축 형식입니다.")
    unzip = zlib.decompressobj(31) if encoding == b"gzip" else None
    body = b""
    for chunk in response.iter_stream():
        if time.monotonic() > deadline:
            raise FetchError("응답 시간이 초과되었습니다.")
        # 작은 압축 파일이 크게 부푸는 것을 막기 위해 남은 양만큼만 푼다.
        body += unzip.decompress(chunk, limit - len(body)) if unzip else chunk
        if len(body) >= limit:
            break
    return body[:limit]


def fetch(url: str, *, allow_lan: bool, limit: int, accept: str = "*/*", seconds: float = 12,
          method: str = "GET") -> Response:
    """본문은 limit 바이트까지만 읽고, 0이면 읽지 않는다. 어떤 실패든 FetchError로 알린다."""
    deadline = time.monotonic() + seconds
    context = ssl.create_default_context(cafile=certifi.where())
    backend = _GuardedBackend(allow_lan, deadline)
    try:
        with httpcore.ConnectionPool(ssl_context=context, network_backend=backend) as pool:
            for _ in range(MAX_REDIRECTS + 1):
                left = deadline - time.monotonic()
                if left <= 0:
                    raise FetchError("응답 시간이 초과되었습니다.")
                parts = urlsplit(clean(url))
                scheme, host = parts.scheme.lower(), ascii_host(parts.hostname)
                target = httpcore.URL(
                    scheme=scheme,
                    host=host,
                    port=parts.port,
                    target=_quote(parts.path or "/") + (b"?" + _quote(parts.query) if parts.query else b""),
                )
                headers = {
                    "Host": netloc(scheme, host, parts.port),
                    "User-Agent": USER_AGENT,
                    "Accept": accept,
                    "Accept-Encoding": "gzip",
                    "Accept-Language": "ko,en;q=0.8",
                }
                timeout = dict.fromkeys(("connect", "read", "write", "pool"), left)
                with pool.stream(method, target, headers=headers, extensions={"timeout": timeout}) as response:
                    got = {k.lower(): v.decode("latin-1") for k, v in response.headers}
                    if response.status in (301, 302, 303, 307, 308) and b"location" in got:
                        url = urljoin(url, got[b"location"])
                        continue
                    return Response(url, response.status, got.get(b"content-type", ""),
                                    _read(response, limit, deadline) if limit else b"", got)
            raise TooManyRedirects("리다이렉트가 너무 많습니다.")
    except FetchError:
        raise
    except (httpcore.NetworkError, httpcore.TimeoutException, httpcore.ProtocolError,
            InvalidUrl, OSError, ValueError, zlib.error) as exc:
        error = FetchError(str(exc) or type(exc).__name__)
        error.address = backend.address
        raise error from exc


def _quote(text: str) -> bytes:
    return quote(text, safe="/%:@!$&'()*+,;=~?-._").encode()
