import base64
import io

from fastapi.testclient import TestClient
from PIL import Image

from app import favicons, transfer
from app.main import app

from test_board import V, cat, mark


def icon():
    out = io.BytesIO()
    Image.new("RGB", (16, 16), "blue").save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


CHROME = f"""<!DOCTYPE NETSCAPE-Bookmark-file-1>
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<TITLE>Bookmarks</TITLE><H1>Bookmarks</H1>
<DL><p>
  <DT><H3 ADD_DATE="1700000000" PERSONAL_TOOLBAR_FOLDER="true">북마크바</H3>
  <DL><p>
    <DT><A HREF="https://bar.com/" ADD_DATE="1700000000" ICON="{icon()}">바 &amp; 링크</A>
    <DT><H3>개발</H3>
    <DL><p>
      <DT><A HREF="https://dev.com/">Dev</A>
      <DT><H3>깊은 곳</H3>
      <DL><p><DT><A HREF="https://deep.com/?a=1&amp;b=2">Deep</A></DL><p>
      <DT><A HREF="https://after.com/">After</A>
    </DL><p>
    <DT><A HREF="javascript:alert(1)">북마클릿</A>
    <DT><A HREF="chrome://settings">설정</A>
    <DT><A HREF="javascript:1">짧은 북마클릿</A>
  </DL><p>
  <DT><A HREF="https://loose.com/">Loose</A>
  <DT><A HREF="https://DEV.com">중복</A>
</DL><p>"""


def send(c, html, **params):
    return c.post(f"{V}/import", content=html, headers={"Content-Type": "text/html"}, params=params)


def shape(c):
    board = c.get(f"{V}/board").json()
    names = {x["id"]: x["name"] for x in board["categories"]}
    return {n: [b["url"] for b in board["bookmarks"] if names[b["category_id"]] == n] for n in names.values()}


def test_import_browser_file(admin, monkeypatch):
    queued = []
    monkeypatch.setattr(favicons, "enqueue", queued.append)
    r = send(admin, CHROME.encode())
    assert r.json() == {"added": 5, "duplicates": 1, "skipped": 3, "categories": 4}
    assert shape(admin) == {
        "북마크바": ["https://bar.com/"], "개발": ["https://dev.com/", "https://after.com/"],
        "개발 / 깊은 곳": ["https://deep.com/?a=1&b=2"], "가져온 북마크": ["https://loose.com/"],
    }
    bar = next(b for b in admin.get(f"{V}/board").json()["bookmarks"] if b["url"] == "https://bar.com/")
    assert bar["title"] == "바 & 링크" and bar["icon"] and not bar["pending"]
    assert len(queued) == 4  # 아이콘이 든 항목은 다시 접속하지 않는다
    assert send(admin, CHROME.encode()).json()["added"] == 0  # 두 번 가져와도 늘지 않는다


def test_import_reuses_category_and_checks_space(admin):
    cat(admin, "개발")
    assert send(admin, CHROME.encode()).json()["categories"] == 3
    assert send(admin, CHROME.encode(), space="work").status_code == 403


def test_import_refuses_other_files(admin):
    assert send(admin, b"<html><p>hello</p></html>").status_code == 422
    assert send(admin, b"\x00\xff\x89PNG").status_code == 422
    assert TestClient(app).post(f"{V}/import", content=b"x", headers={"Content-Type": "text/html"}).status_code == 401
    big = admin.post(f"{V}/import", content=b"x", headers={"Content-Type": "text/html", "Content-Length": "99999999"})
    assert big.status_code == 413


def test_export_round_trip(admin, other):
    a = cat(admin, '따옴표 "<b>"')
    mark(admin, a, 'https://a.com/?x=1&y="><script>', title="<script>alert(1)</script>", is_favorite=True)
    r = admin.get(f"{V}/export")
    assert "attachment" in r.headers["content-disposition"] and "<script>" not in r.text
    assert send(other, r.content).json()["added"] == 1
    mine, theirs = (c.get(f"{V}/board").json() for c in (admin, other))
    assert mine["categories"][0]["name"] == theirs["categories"][0]["name"]
    for key in ("url", "title", "is_favorite"):
        assert mine["bookmarks"][0][key] == theirs["bookmarks"][0][key]


def test_parser_survives_broken_html():
    assert [x.url for x in transfer.parse('</DL></DL><A HREF="https://a.com">a<A HREF="https://b.com">b')] == ["https://a.com", "https://b.com"]
