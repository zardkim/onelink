"""브라우저들이 공통으로 쓰는 북마크 HTML(Netscape 형식) 읽기와 쓰기."""

import base64
import binascii
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html import escape
from html.parser import HTMLParser

from .i18n import t

LOOSE = "가져온 북마크"


@dataclass
class Link:
    folder: str
    url: str
    title: str = ""
    icon: str = ""
    added: datetime | None = None
    favorite: bool = False
    tags: str = ""
    loose: bool = False  # 어느 폴더에도 들어 있지 않음


@dataclass
class _Folder:
    name: str
    hidden: bool  # '북마크바'처럼 브라우저가 만든 최상위 폴더는 하위 이름에 붙이지 않는다


@dataclass
class _Parser(HTMLParser):
    links: list[Link] = field(default_factory=list)

    def __post_init__(self):
        super().__init__()
        self._stack: list[_Folder | None] = []
        self._next: _Folder | None = None
        self._text: list[str] | None = None
        self._link: Link | None = None

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "h3":
            self._next = _Folder("", "personal_toolbar_folder" in a or "unfiled_bookmarks_folder" in a)
            self._text = []
        elif tag == "dl":
            self._stack.append(self._next)
            self._next = None
        elif tag == "a":
            self._finish()
            self._link = Link(self._path(), a.get("href", ""), icon=a.get("icon", ""), added=_date(a.get("add_date", "")),
                              favorite=a.get("onelink_favorite") == "1", tags=a.get("tags", ""), loose=not any(f and f.name for f in self._stack))
            self._text = []

    def handle_endtag(self, tag):
        if tag == "h3" and self._next and self._text is not None:
            self._next.name = " ".join("".join(self._text).split())
            self._text = None
        elif tag == "a":
            self._finish()
        elif tag == "dl" and self._stack:
            self._stack.pop()

    def handle_data(self, data):
        if self._text is not None:
            self._text.append(data)

    def _finish(self):
        if self._link:
            self._link.title = " ".join("".join(self._text or []).split())[:300]
            self.links.append(self._link)
            self._link = self._text = None

    def _path(self) -> str:
        folders = [f for f in self._stack if f and f.name]
        shown = [f.name for f in folders if not f.hidden] or [f.name for f in folders]
        return " / ".join(shown)[:60].strip() or t(LOOSE)


def _date(raw: str) -> datetime | None:
    try:
        return datetime.fromtimestamp(int(raw), timezone.utc).replace(tzinfo=None) if int(raw) > 0 else None
    except (ValueError, OverflowError, OSError):
        return None


def parse(html: str) -> list[Link]:
    parser = _Parser()
    parser.feed(html)
    parser.close()
    parser._finish()
    return parser.links


def icon_bytes(data_uri: str) -> bytes | None:
    head, _, body = data_uri.partition(",")
    if not head.startswith("data:image/") or "base64" not in head or len(body) > 400_000:
        return None
    try:
        return base64.b64decode(body, validate=True)
    except (binascii.Error, ValueError):
        return None


def _epoch(value: datetime) -> int:
    return int(value.replace(tzinfo=timezone.utc).timestamp())


def render(folders: Iterable[tuple[str, list[Link]]]) -> str:
    out = ["<!DOCTYPE NETSCAPE-Bookmark-file-1>", '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
           "<TITLE>Bookmarks</TITLE>", "<H1>Bookmarks</H1>", "<DL><p>"]
    for name, links in folders:
        out += [f"    <DT><H3>{escape(name)}</H3>", "    <DL><p>"]
        for link in links:
            added = f' ADD_DATE="{_epoch(link.added)}"' if link.added else ""
            icon = f' ICON="{link.icon}"' if link.icon else ""
            tags = f' TAGS="{escape(link.tags)}"' if link.tags else ""  # 파이어폭스와 같은 이름
            favorite = ' ONELINK_FAVORITE="1"' if link.favorite else ""
            out.append(f'        <DT><A HREF="{escape(link.url)}"{added}{icon}{tags}{favorite}>{escape(link.title)}</A>')
        out.append("    </DL><p>")
    return "\n".join([*out, "</DL><p>", ""])
