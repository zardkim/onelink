import base64
import io
import json
import zipfile
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import update

from app.db import SessionLocal, utcnow
from app.main import app
from app.models import Bookmark, PairingCode

from test_board import V, cat, mark

EXT = {"Origin": "chrome-extension://abcdefgh", "Sec-Fetch-Site": "cross-site"}


def connect(c, name="Chrome"):
    code = c.post(f"{V}/extension/pairing-code").json()["code"]
    r = TestClient(app).post(f"{V}/extension/pair", json={"code": code.lower(), "name": name}, headers=EXT)
    assert r.status_code == 201, r.text
    return TestClient(app, headers={**EXT, "Authorization": f"Bearer {r.json()['token']}"}), code


def test_download_contains_server_address(admin):
    r = admin.post(f"{V}/extension/download", json={"server": "http://192.168.0.5:12700"})
    archive = zipfile.ZipFile(io.BytesIO(r.content))
    assert {"manifest.json", "popup.html", "options.html", "icons/icon-128.png"} <= set(archive.namelist())
    assert json.loads(archive.read("config.json")) == {"server": "http://192.168.0.5:12700"}
    assert admin.post(f"{V}/extension/download", json={"server": "javascript:alert(1)"}).status_code == 422
    assert admin.get(f"{V}/extension/download").status_code in (404, 405)
    assert TestClient(app).post(f"{V}/extension/download", json={"server": "http://a.com"}).status_code == 401


def test_files_for_self_update(admin):
    ext, _ = connect(admin)
    r = ext.get(f"{V}/extension/files").json()
    assert r["version"] == ext.get(f"{V}/extension/session").json()["latest_version"]
    manifest = json.loads(base64.b64decode(r["files"]["manifest.json"]))
    assert manifest["version"] == r["version"] and manifest["key"]  # key가 없으면 폴더가 바뀔 때 다른 확장이 된다
    assert "icons/icon-128.png" in r["files"] and "config.json" not in r["files"]
    assert not any(name.startswith(("/", ".")) or ".." in name for name in r["files"])
    assert TestClient(app).get(f"{V}/extension/files").status_code == 401


def test_pair_and_add(admin):
    ext, code = connect(admin)
    again = TestClient(app).post(f"{V}/extension/pair", json={"code": code}, headers=EXT)
    assert again.status_code == 400  # 한 번만 쓸 수 있다
    assert ext.get(f"{V}/extension/session").json()["username"] == "boss"
    category = cat(ext, "확장에서")
    r = ext.post(f"{V}/bookmarks", json={"category_id": category, "url": "https://a.com", "title": "A", "icon_url": "data:image/png;base64,x"})
    assert r.status_code == 201
    assert len(ext.get(f"{V}/bookmarks/lookup", params={"url": "https://a.com/"}).json()) == 1
    assert [c["name"] for c in admin.get(f"{V}/categories").json()] == ["확장에서"]


def test_icon_hint_keeps_only_web_addresses(admin):
    category = cat(admin)
    good = mark(admin, category, icon_url="http://nas.local/icon.png")
    bad = mark(admin, category, icon_url="chrome://favicon/x")
    with SessionLocal() as db:
        assert db.get(Bookmark, good).icon_hint == "http://nas.local/icon.png"
        assert db.get(Bookmark, bad).icon_hint is None


def test_token_cannot_do_anything_else(admin):
    category = cat(admin)
    b = mark(admin, category)
    ext, _ = connect(admin)
    assert ext.post(f"{V}/bookmarks/suggest", json={"url": "https://github.com"}).status_code == 200
    ext.cookies.update(admin.cookies)  # 쿠키가 함께 와도 권한이 늘지 않는다
    for method, path in [
        ("get", "board"), ("get", "auth/me"), ("get", "export"), ("get", "tokens"), ("get", "admin/users"), ("get", "admin/ai"), ("put", "admin/ai"),
        ("delete", f"bookmarks/{b}"), ("patch", f"bookmarks/{b}"), ("delete", f"categories/{category}"),
        ("patch", "me/settings"), ("put", "me/password"), ("post", "extension/pairing-code"), ("post", "import"),
        ("post", f"bookmarks/{b}/check"), ("post", "status/check-all"), ("get", "status"),
        ("get", "duplicates"), ("post", "duplicates/merge"), ("post", "duplicates/keep-all"),
    ]:
        assert ext.request(method, f"{V}/{path}", json={}).status_code == 401, path


def test_code_expires_and_new_code_replaces_old(admin):
    old = admin.post(f"{V}/extension/pairing-code").json()["code"]
    new = admin.post(f"{V}/extension/pairing-code").json()["code"]
    c = TestClient(app)
    assert c.post(f"{V}/extension/pair", json={"code": old}).status_code == 400
    with SessionLocal() as db:
        db.execute(update(PairingCode).values(expires_at=utcnow() - timedelta(seconds=1)))
        db.commit()
    assert c.post(f"{V}/extension/pair", json={"code": new}).status_code == 400
    codes = [c.post(f"{V}/extension/pair", json={"code": "AAAA-AAAA"}).status_code for _ in range(19)]
    assert codes[-1] == 429


def test_revoke_and_password_change_disconnect(admin, other):
    ext, _ = connect(admin)
    token = admin.get(f"{V}/tokens").json()[0]
    assert token["name"] == "Chrome" and token["created_at"].endswith("Z") and "token_hash" not in token
    assert other.get(f"{V}/tokens").json() == []
    assert other.delete(f"{V}/tokens/{token['id']}").status_code == 404
    assert admin.delete(f"{V}/tokens/{token['id']}").status_code == 204
    assert ext.get(f"{V}/categories").status_code == 401
    ext, _ = connect(admin)
    admin.put(f"{V}/me/password", json={"current": "correct-horse-1", "new": "another-pass-2"})
    assert ext.get(f"{V}/categories").status_code == 401
