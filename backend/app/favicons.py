"""사이트의 제목과 파비콘을 가져와 저장한다. 등록 요청과 따로 뒤에서 처리한다."""

import hashlib
import io
import logging
import re
import warnings
from concurrent.futures import Future, ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

from PIL import Image
from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert

from . import config
from .db import SessionLocal, utcnow
from .models import Bookmark, Favicon
from .safe_http import FetchError, fetch
from .settings import get_bool

log = logging.getLogger("onelink.favicons")
PAGE_LIMIT = 1024 * 1024
ICON_LIMIT = 1024 * 1024
ICON_SIZE = 64
# SVG는 스크립트를 담을 수 있어 받지 않는다. 나머지도 PNG로 다시 그려 저장한다.
# Pillow는 망가진 이미지에 여러 종류의 예외를 낸다.
BAD_IMAGE = (OSError, ValueError, SyntaxError, Image.DecompressionBombError, Image.DecompressionBombWarning)
FORMATS = ["PNG", "ICO", "GIF", "JPEG", "WEBP", "BMP"]

_pool = ThreadPoolExecutor(max_workers=4, thread_name_prefix="site")


class _Head(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = ""
        self.site_name = ""
        self.description = ""
        self.keywords = ""
        self.base = ""
        self.icons: list[tuple[int, str]] = []
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "title":
            self._in_title = not self.title
        elif tag == "meta":
            name = (a.get("property") or a.get("name", "")).lower()
            if name in ("og:site_name", "application-name"):
                self.site_name = self.site_name or a.get("content", "")
            elif name in ("description", "og:description"):
                self.description = self.description or a.get("content", "")
            elif name == "keywords":
                self.keywords = self.keywords or a.get("content", "")
        elif tag == "base" and not self.base:
            self.base = a.get("href", "")
        elif tag == "link" and a.get("href"):
            rel = a.get("rel", "").lower().split()
            if "svg" in a.get("type", "") or a["href"].lower().split("?")[0].endswith(".svg"):
                return
            if "icon" in rel or "apple-touch-icon" in rel:
                size = re.match(r"(\d+)x", a.get("sizes", "").lower())
                pixels = int(size[1]) if size else (180 if "apple-touch-icon" in rel else 32)
                self.icons.append((pixels, a["href"]))

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def _parse(body: bytes, content_type: str) -> _Head:
    declared = re.search(rb"<meta[^>]+charset=[\"']?([\w-]+)", body[:4096], re.I)
    header = re.search(r"charset=[\"']?([\w-]+)", content_type, re.I)
    charset = header[1] if header else declared[1].decode() if declared else "utf-8"
    try:
        text = body.decode(charset, "replace")
    except LookupError:
        text = body.decode("utf-8", "replace")
    head = _Head()
    head.feed(text)
    return head


def describe(url: str, allow_lan: bool) -> tuple[str, str]:
    """분류에 쓸 제목과 설명. 읽지 못하면 빈 값이다."""
    return facts(url, allow_lan)[:2]


def facts(url: str, allow_lan: bool) -> tuple[str, str, str]:
    """제목, 설명, 사이트가 적어 둔 낱말(쉼표로 이음)"""
    try:
        page = fetch(url, allow_lan=allow_lan, limit=PAGE_LIMIT, accept="text/html,*/*;q=0.5", seconds=5)
    except FetchError:
        return "", "", ""
    if page.status >= 400 or "html" not in page.content_type.lower():
        return "", "", ""
    head = _parse(page.body, page.content_type)
    return " ".join(head.title.split()), " ".join(head.description.split()), head.keywords[:1000]


def parse_page(body: bytes, content_type: str, url: str, is_home: bool = False) -> tuple[str, list[str]]:
    head = _parse(body, content_type)
    base = urljoin(url, head.base)
    # 화면에 쓰는 크기 이상 중 가장 작은 것부터, 그다음 작은 것들 순서로 시도한다.
    ranked = sorted(head.icons, key=lambda i: (i[0] < 32, abs(i[0] - ICON_SIZE)))
    links = [urljoin(base, href) for _, href in ranked[:4]]
    # 첫 화면의 제목에는 긴 홍보 문구가 붙는 일이 많아 사이트 이름이 있으면 그것을 쓴다.
    title = (is_home and head.site_name.strip()) or head.title
    return " ".join(title.split())[:300], list(dict.fromkeys([*links, urljoin(url, "/favicon.ico")]))


def to_png(body: bytes) -> bytes:
    with warnings.catch_warnings():
        warnings.simplefilter("error", Image.DecompressionBombWarning)
        with Image.open(io.BytesIO(body), formats=FORMATS) as image:
            if max(image.size) > 2048:
                raise ValueError("이미지가 너무 큽니다.")
            icon = image.convert("RGBA")
    icon.thumbnail((ICON_SIZE, ICON_SIZE), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    icon.save(out, "PNG", optimize=True)
    return out.getvalue()


def look_up(url: str, allow_lan: bool, hint: str | None = None) -> tuple[str, bytes | None]:
    title, icons = "", [urljoin(url, "/favicon.ico")]
    parts = urlsplit(url)
    is_home = parts.path in ("", "/") and not parts.query and not parts.fragment
    try:
        page = fetch(url, allow_lan=allow_lan, limit=PAGE_LIMIT, accept="text/html,*/*;q=0.5")
        if "html" in page.content_type.lower():
            found, icons = parse_page(page.body, page.content_type, page.url, is_home)
            # 로그인·차단·오류 화면의 제목은 사이트 이름이 아닐 때가 많다.
            title = found if page.status < 400 else ""
    except FetchError as exc:
        log.info("페이지를 읽지 못함: %s", exc)
    if hint and hint not in icons:
        icons.insert(-1, hint)  # 페이지에 적힌 아이콘 다음, /favicon.ico 앞
    for icon in icons:
        try:
            got = fetch(icon, allow_lan=allow_lan, limit=ICON_LIMIT, accept="image/*", seconds=8)
            if got.status == 200:
                return title, to_png(got.body)
        except (FetchError, *BAD_IMAGE):
            continue
    return title, None


def store(db, png: bytes) -> int:
    digest = hashlib.sha256(png).hexdigest()
    config.FAVICON_DIR.mkdir(parents=True, exist_ok=True)
    path = config.FAVICON_DIR / f"{digest}.png"
    if not path.exists():
        part = path.with_suffix(f".{id(png)}.part")
        part.write_bytes(png)
        part.replace(path)
    db.execute(insert(Favicon).values(content_hash=digest, fetched_at=utcnow()).on_conflict_do_nothing())
    return db.scalar(select(Favicon.id).where(Favicon.content_hash == digest))


def refresh(bookmark_id: int) -> None:
    try:
        with SessionLocal() as db:
            bookmark = db.get(Bookmark, bookmark_id)
            if not bookmark:
                return
            url, hint, allow_lan = bookmark.url, bookmark.icon_hint, get_bool(db, "allow_lan")
        title, png = look_up(url, allow_lan, hint)
        with SessionLocal() as db:
            # 가져오는 동안 주소가 바뀌었거나 삭제됐으면 결과를 버린다.
            same = (Bookmark.id == bookmark_id, Bookmark.url == url)
            values = {"site_checked_at": utcnow()}
            if png:
                values["favicon_id"] = store(db, png)
            db.execute(update(Bookmark).where(*same).values(values))
            if title:
                db.execute(
                    update(Bookmark).where(*same, Bookmark.title_auto.is_(True)).values(title=title, title_auto=False)
                )
            db.commit()
    except Exception:
        log.exception("사이트 정보를 처리하지 못함 (북마크 %s)", bookmark_id)


def enqueue(bookmark_id: int) -> Future:
    return _pool.submit(refresh, bookmark_id)


def resume() -> None:
    """재시작 전에 끝내지 못한 항목을 이어서 처리한다."""
    with SessionLocal() as db:
        for bookmark_id in db.scalars(select(Bookmark.id).where(Bookmark.site_checked_at.is_(None))):
            enqueue(bookmark_id)
        # 예전 백업에는 DB만 있으므로, 되돌린 뒤에는 없는 아이콘을 다시 가져온다.
        for bookmark_id, digest in db.execute(select(Bookmark.id, Favicon.content_hash).join(Favicon, Favicon.id == Bookmark.favicon_id)):
            if not (config.FAVICON_DIR / f"{digest}.png").is_file():
                enqueue(bookmark_id)
