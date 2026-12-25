"""북마크 주소 검사와 중복 비교용 정규화."""

import re
from urllib.parse import quote, unquote_plus, urlsplit, urlunsplit

import idna

MAX_LENGTH = 2048
DEFAULT_PORTS = {"http": 80, "https": 443}
TRACKING = {"fbclid", "gclid"}


class InvalidUrl(ValueError):
    pass


def clean(raw: str) -> str:
    """사용자가 입력한 주소를 검사해 저장할 원본 주소로 돌려준다."""
    url = raw.strip()
    if not url or len(url) > MAX_LENGTH or re.search(r"[\x00-\x20\x7f\\]", url):
        raise InvalidUrl("주소 형식이 올바르지 않습니다.")
    if not re.match(r"[a-z][a-z0-9+.-]*://", url, re.I):
        # 'example.com:8080'은 허용하고 'javascript:...' 같은 다른 방식은 거부한다.
        if re.match(r"[^/?#]*:(?!\d+(?:[/?#]|$))", url):
            raise InvalidUrl("http 또는 https 주소만 등록할 수 있습니다.")
        url = "https://" + url
    try:
        parts = urlsplit(url)
        parts.port  # 잘못된 포트면 ValueError
    except ValueError as exc:
        raise InvalidUrl("주소 형식이 올바르지 않습니다.") from exc
    if parts.scheme.lower() not in DEFAULT_PORTS:
        raise InvalidUrl("http 또는 https 주소만 등록할 수 있습니다.")
    if parts.username is not None:
        raise InvalidUrl("아이디나 비밀번호가 들어간 주소는 등록할 수 없습니다.")
    ascii_host(parts.hostname)
    return url


def ascii_host(host: str | None) -> str:
    host = (host or "").rstrip(".").lower()
    if not host:
        raise InvalidUrl("주소에 사이트 이름이 없습니다.")
    if host.isascii():
        return host
    try:
        return idna.encode(host, uts46=True).decode()
    except idna.IDNAError as exc:
        raise InvalidUrl("사이트 이름이 올바르지 않습니다.") from exc


def netloc(scheme: str, host: str, port: int | None) -> str:
    host = f"[{host}]" if ":" in host else host
    return host if port in (None, DEFAULT_PORTS[scheme]) else f"{host}:{port}"


def _is_tracking(pair: str) -> bool:
    key = unquote_plus(pair.partition("=")[0]).lower()
    return key.startswith("utm_") or key in TRACKING


def _same_escapes(text: str) -> str:
    """'한글'과 '%ed%95%9c…'처럼 표기만 다른 것을 맞춘다. '%2F'처럼 뜻이 달라지는 글자는 그대로 둔다."""
    def fix(match: re.Match) -> str:
        char = chr(int(match[1], 16))
        return char if re.fullmatch(r"[A-Za-z0-9._~-]", char) else match[0].upper()

    return re.sub(r"%([0-9a-fA-F]{2})", fix, re.sub(r"[^\x00-\x7f]+", lambda m: quote(m[0]), text))


def loose(normalized: str) -> str:
    """http와 https, www. 유무만 다른 주소가 같아지는 값. 같은 사이트가 아닐 수도 있어 '비슷함'으로만 쓴다."""
    return normalized.split("://", 1)[1].removeprefix("www.")


def variants(normalized: str) -> list[str]:
    """loose()가 같은 정규화 주소 전부."""
    rest = loose(normalized)
    return [f"{scheme}://{www}{rest}" for scheme in DEFAULT_PORTS for www in ("", "www.")]


def normalize(url: str) -> str:
    """표기만 다른 같은 주소가 같은 문자열이 되게 한다. 링크를 열 때는 원본을 쓴다."""
    parts = urlsplit(url)
    scheme = parts.scheme.lower()
    pairs = [p for p in _same_escapes(parts.query).split("&") if p and not _is_tracking(p)]
    # 이름으로만 정렬해, 같은 이름이 여러 번 나올 때의 순서는 지킨다.
    query = "&".join(sorted(pairs, key=lambda p: p.partition("=")[0]))
    # '#/설정' 이나 '#!글' 은 화면을 구분하는 앱 경로이므로 남긴다.
    fragment = _same_escapes(parts.fragment) if parts.fragment.startswith(("/", "!")) else ""
    return urlunsplit(
        (scheme, netloc(scheme, ascii_host(parts.hostname), parts.port), _same_escapes(parts.path).rstrip("/"), query, fragment)
    )
