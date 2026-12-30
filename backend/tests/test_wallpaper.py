import io

from PIL import Image

from app import config

V = "/api/v1"


def picture(size=(3000, 1000), kind="JPEG", mode="RGB", **extra):
    out = io.BytesIO()
    Image.new(mode, size, "#3366aa").save(out, kind, **extra)
    return out.getvalue()


def put(c, body, kind="image/jpeg"):
    return c.put(f"{V}/me/photo", content=body, headers={"Content-Type": kind})


def files():
    return sorted(p.name for p in config.WALLPAPER_DIR.glob("*"))


def test_desktop_style(admin):
    assert admin.get(f"{V}/auth/me").json()["desktop"] == "mac"
    assert admin.patch(f"{V}/me/settings", json={"desktop": "windows"}).json()["desktop"] == "windows"
    assert admin.patch(f"{V}/me/settings", json={"desktop": "linux"}).status_code == 422
    # 다른 설정을 바꿔도 그대로 남는다
    assert admin.patch(f"{V}/me/settings", json={"wallpaper": "sea"}).json()["desktop"] == "windows"


def test_builtin_wallpaper(admin):
    me = admin.get(f"{V}/auth/me").json()
    assert (me["wallpaper"], me["photo"]) == ("hills", None) and "layout" not in me
    # 예전 화면이 보내는 값은 무시한다
    me = admin.patch(f"{V}/me/settings", json={"layout": "basic", "wallpaper": "sea"}).json()
    assert me["wallpaper"] == "sea"
    assert admin.patch(f"{V}/me/settings", json={"wallpaper": "../x"}).status_code == 422


def test_photo_is_redrawn_without_metadata(admin):
    exif = Image.Exif()
    exif[0x010E] = "secret place"
    exif[0x0112] = 6  # 옆으로 누운 사진
    me = put(admin, picture(exif=exif)).json()
    assert me["wallpaper"] == "photo"
    r = admin.get(f"{V}/me/photo/{me['photo']}.jpg")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and b"secret" not in r.content
    with Image.open(io.BytesIO(r.content)) as image:
        assert image.height == 2560 and image.width < 900 and not image.getexif()


def test_one_photo_each_and_only_mine(admin, other):
    first = put(admin, picture()).json()["photo"]
    second = put(admin, picture((400, 300), "PNG", "RGBA"), "image/png").json()["photo"]
    theirs = put(other, picture((500, 300), "WEBP"), "image/webp").json()["photo"]
    assert first != second and len(files()) == 2
    assert admin.get(f"{V}/me/photo/{first}.jpg").status_code == 404
    assert other.get(f"{V}/me/photo/{second}.jpg").status_code == 404
    me = admin.delete(f"{V}/me/photo").json()
    assert (me["wallpaper"], me["photo"]) == ("hills", None)
    user = next(u for u in admin.get(f"{V}/admin/users").json() if u["username"] == "guest")
    assert files() == [f"{user['id']}-{theirs}.jpg"]
    assert admin.delete(f"{V}/admin/users/{user['id']}").status_code == 204 and files() == []


def test_not_a_photo(admin):
    for body in (b"", b"<svg xmlns='http://www.w3.org/2000/svg'/>", picture()[:200], picture((20, 20), "GIF", "P")):
        assert put(admin, body).status_code == 422
    assert admin.get(f"{V}/auth/me").json()["photo"] is None
