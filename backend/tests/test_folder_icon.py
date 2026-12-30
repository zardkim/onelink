import io
from datetime import timedelta

import pytest
from PIL import Image
from sqlalchemy import select, update

from app.db import SessionLocal, utcnow
from app.models import IconImage
from app.routers import board
from app.safe_http import FetchError, Response

V = "/api/v1"


def picture(size=(600, 300), color="#3366aa", kind="PNG", mode="RGBA"):
    out = io.BytesIO()
    Image.new(mode, size, color).save(out, kind)
    return out.getvalue()


def cat(c, name="개발"):
    return c.post(f"{V}/categories", json={"name": name, "color": "#2f6fde"}).json()


def put(c, body):
    return c.post(f"{V}/icons", content=body, headers={"Content-Type": "image/png"})


def saved(c, id_):
    return next(x["icon"] for x in c.get(f"{V}/board").json()["categories"] if x["id"] == id_)


def age():
    with SessionLocal() as db:
        db.execute(update(IconImage).values(created_at=utcnow() - timedelta(days=2)))
        db.commit()


def count():
    with SessionLocal() as db:
        return len(db.scalars(select(IconImage.digest)).all())


def test_library_name(admin):
    row = cat(admin)
    assert row["icon"] == ""
    assert admin.patch(f"{V}/categories/{row['id']}", json={"icon": "code"}).json()["icon"] == "code"
    admin.patch(f"{V}/categories/{row['id']}", json={"name": "코딩"})
    assert saved(admin, row["id"]) == "code"
    assert admin.patch(f"{V}/categories/{row['id']}", json={"icon": ""}).json()["icon"] == ""
    for bad in ("../x", "img:1", "A B", "x" * 40):
        assert admin.patch(f"{V}/categories/{row['id']}", json={"icon": bad}).status_code == 422


def test_upload_is_private_and_shrunk(admin, other):
    row, icon = cat(admin), put(admin, picture()).json()["icon"]
    assert admin.patch(f"{V}/categories/{row['id']}", json={"icon": icon}).status_code == 200
    url = f"{V}/favicons/custom/{icon[4:]}.png"
    got = admin.get(url)
    assert got.headers["content-type"] == "image/png" and Image.open(io.BytesIO(got.content)).size == (192, 96)
    assert other.get(url).status_code == 404
    assert other.patch(f"{V}/categories/{cat(other)['id']}", json={"icon": icon}).status_code == 404
    admin.cookies.clear()
    assert admin.get(url).status_code == 401


def test_transparent_border_is_cut(admin):
    big = Image.new("RGBA", (400, 400))
    big.paste("#c00", (150, 150, 250, 250))
    out = io.BytesIO()
    big.save(out, "PNG")
    icon = put(admin, out.getvalue()).json()["icon"]
    assert Image.open(io.BytesIO(admin.get(f"{V}/favicons/custom/{icon[4:]}.png").content)).size == (100, 100)


@pytest.mark.parametrize("body", [b"", b"<svg xmlns='http://www.w3.org/2000/svg'/>", b"hello", picture()[:60]])
def test_not_an_image(admin, body):
    assert put(admin, body).status_code == 422
    assert count() == 0


def test_link(admin, monkeypatch):
    asked = []

    def fetch(url, **options):
        asked.append((url, options["allow_lan"]))
        if "down" in url:
            raise FetchError("x")
        if "page" in url:
            return Response(url, 200, "text/html", b"<html>", {})
        return Response(url, 404 if "gone" in url else 200, "image/png", picture(), {})

    monkeypatch.setattr(board, "fetch", fetch)
    link = lambda url: admin.post(f"{V}/icons/link", json={"url": url})  # noqa: E731
    assert link("https://a.example/logo.png").json()["icon"].startswith("img:")
    assert asked == [("https://a.example/logo.png", False)]
    for bad in ("https://a.example/down", "https://a.example/gone", "https://a.example/page", "file:///etc/passwd"):
        assert link(bad).status_code == 422
    assert "웹 페이지" in link("https://a.example/page").json()["detail"]


def test_unused_images_are_swept_but_trash_keeps_them(admin):
    keep, drop = cat(admin), cat(admin, "지울 것")
    a, b, c = (put(admin, picture(color=x)).json()["icon"] for x in ("#111", "#222", "#333"))
    admin.patch(f"{V}/categories/{keep['id']}", json={"icon": a})
    admin.patch(f"{V}/categories/{drop['id']}", json={"icon": b})
    admin.delete(f"{V}/categories/{drop['id']}")
    age()
    put(admin, picture(color="#444"))
    assert count() == 3  # a, b, 새것. 저장하지 않은 c는 지워진다
    assert admin.get(f"{V}/favicons/custom/{c[4:]}.png").status_code == 404
    item = admin.get(f"{V}/admin/trash").json()["items"][0]["id"]
    assert admin.post(f"{V}/admin/trash/{item}/restore").status_code < 300
    assert b in [x["icon"] for x in admin.get(f"{V}/board").json()["categories"]]
