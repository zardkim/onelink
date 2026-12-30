import pytest

V = "/api/v1"


def cat(c, name="개발", space="personal"):
    r = c.post(f"{V}/categories", json={"name": name, "color": "#2f6fde", "space": space})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def mark(c, category, url="https://example.com", **extra):
    r = c.post(f"{V}/bookmarks", json={"category_id": category, "url": url, **extra})
    assert r.status_code == 201, r.text
    return r.json()["id"]


def ids(c, category):
    return [b["id"] for b in c.get(f"{V}/board").json()["bookmarks"] if b["category_id"] == category]


def test_create_edit_delete(admin):
    a = cat(admin)
    b = mark(admin, a, "www.example.com/path")
    row = admin.get(f"{V}/board").json()["bookmarks"][0]
    assert row["url"] == "https://www.example.com/path" and row["title"] == "example.com" and row["pending"]
    r = admin.patch(f"{V}/bookmarks/{b}", json={"title": "예제", "is_favorite": True}).json()
    assert r["title"] == "예제" and r["is_favorite"]
    assert admin.delete(f"{V}/bookmarks/{b}").status_code == 204
    assert admin.get(f"{V}/board").json()["bookmarks"] == []


def test_dangerous_url_is_refused(admin):
    a = cat(admin)
    r = admin.post(f"{V}/bookmarks", json={"category_id": a, "url": "javascript:alert(1)"})
    assert r.status_code == 422 and "http" in r.json()["detail"]
    b = mark(admin, a)
    assert admin.patch(f"{V}/bookmarks/{b}", json={"url": "data:text/html,x"}).status_code == 422


def test_other_users_items_look_missing(admin, other):
    mine, theirs = cat(admin), cat(other, "남의 것")
    b = mark(admin, mine)
    calls = [
        ("patch", f"bookmarks/{b}", {"title": "x"}), ("delete", f"bookmarks/{b}", None),
        ("patch", f"categories/{mine}", {"name": "x"}), ("delete", f"categories/{mine}", None),
        ("post", "bookmarks", {"category_id": mine, "url": "https://a.com"}),
        ("put", "bookmarks/order", {"category_id": theirs, "ids": [b]}),
        ("put", "bookmarks/order", {"category_id": mine, "ids": []}),
        ("put", "categories/order", {"space": "personal", "ids": [mine]}),
        ("delete", f"categories/{theirs}?move_to={mine}", None),
    ]
    for method, path, body in calls:
        r = other.request(method, f"{V}/{path}", json=body)
        assert r.status_code == 404, (method, path, r.status_code)
    assert other.get(f"{V}/bookmarks/lookup", params={"url": "https://example.com"}).json() == []
    assert [c["name"] for c in other.get(f"{V}/board").json()["categories"] if not c["hidden"]] == ["남의 것"]
    assert ids(admin, mine) == [b]


@pytest.mark.parametrize("path", ["board", "categories", "admin/users", "bookmarks/lookup?url=a.com", "favicons/x.png"])
def test_login_required(client, path):
    assert client.get(f"{V}/{path}").status_code == 401


def test_order_and_move(admin):
    a, b = cat(admin, "A"), cat(admin, "B")
    x, y, z = (mark(admin, a, f"https://{n}.com") for n in "xyz")
    admin.put(f"{V}/bookmarks/order", json={"category_id": a, "ids": [z, x]})
    assert ids(admin, a) == [z, x, y]  # 목록에 없던 항목도 사라지지 않는다
    admin.put(f"{V}/bookmarks/order", json={"category_id": b, "ids": [x]})
    assert ids(admin, a) == [z, y] and ids(admin, b) == [x]
    admin.put(f"{V}/categories/order", json={"space": "personal", "ids": [b, a]})
    assert [c["id"] for c in admin.get(f"{V}/categories").json()] == [b, a]


def test_delete_category_moves_or_removes(admin):
    a, b = cat(admin, "A"), cat(admin, "B")
    x, y = mark(admin, a), mark(admin, b)
    assert admin.delete(f"{V}/categories/{a}?move_to={b}").status_code == 204
    assert ids(admin, b) == [y, x]
    admin.delete(f"{V}/categories/{b}")
    left = admin.get(f"{V}/board").json()
    assert left["bookmarks"] == [] and [c["hidden"] for c in left["categories"]] == [True]


def test_work_space_hides_but_keeps_data(admin):
    assert admin.post(f"{V}/categories", json={"name": "w", "color": "#000000", "space": "work"}).status_code == 403
    admin.patch(f"{V}/me/settings", json={"work_enabled": True})
    w = cat(admin, "업무", "work")
    b = mark(admin, w)
    assert admin.get(f"{V}/bookmarks/lookup", params={"url": "example.com"}).json() == []
    assert len(admin.get(f"{V}/bookmarks/lookup", params={"url": "example.com/", "space": "work"}).json()) == 1
    admin.patch(f"{V}/me/settings", json={"work_enabled": False})
    left = admin.get(f"{V}/board").json()
    assert left["bookmarks"] == [] and [c["hidden"] for c in left["categories"]] == [True]
    assert admin.patch(f"{V}/bookmarks/{b}", json={"title": "x"}).status_code == 404
    admin.patch(f"{V}/me/settings", json={"work_enabled": True})
    assert ids(admin, w) == [b]


def test_favicon_is_only_for_owner(admin, other):
    from app import favicons
    from app.db import SessionLocal
    from app.models import Bookmark
    b = mark(admin, cat(admin))
    with SessionLocal() as db:
        db.get(Bookmark, b).favicon_id = favicons.store(db, b"png-bytes")
        db.commit()
    icon = admin.get(f"{V}/board").json()["bookmarks"][0]["icon"]
    assert admin.get(icon).content == b"png-bytes"
    assert other.get(icon).status_code == 404


def test_category_sort(admin, other):
    one, two, theirs = cat(admin, "하나"), cat(admin, "둘"), cat(other)
    sorts = lambda c: {x["id"]: x["sort"] for x in c.get(f"{V}/board").json()["categories"] if not x["hidden"]}  # noqa: E731
    assert sorts(admin) == {one: "manual", two: "manual"}
    assert admin.patch(f"{V}/categories/{one}", json={"sort": "name"}).json()["sort"] == "name"
    assert admin.patch(f"{V}/categories/{one}", json={"sort": "color"}).status_code == 422
    assert other.patch(f"{V}/categories/{one}", json={"sort": "name"}).status_code == 404
    assert admin.put(f"{V}/categories/sort", json={"space": "personal", "sort": "visits"}).status_code == 204
    assert sorts(admin) == {one: "visits", two: "visits"} and sorts(other) == {theirs: "manual"}
    assert admin.put(f"{V}/categories/sort", json={"space": "work", "sort": "name"}).status_code == 403


def test_sort_direction(admin):
    a, b = cat(admin), cat(admin, "뉴스")
    now = lambda: {c["id"]: (c["sort"], c["descending"]) for c in admin.get(f"{V}/board").json()["categories"] if not c["hidden"]}  # noqa: E731
    patch = lambda **body: admin.patch(f"{V}/categories/{a}", json=body).status_code  # noqa: E731
    assert patch(sort="name") == 200 and now()[a] == ("name", False)
    assert patch(sort="newest") == 200 and now()[a] == ("newest", True)
    assert patch(sort="newest", descending=False) == 200 and now()[a] == ("newest", False)
    admin.put(f"{V}/categories/sort", json={"space": "personal", "sort": "name", "descending": True})
    assert now() == {a: ("name", True), b: ("name", True)}
    admin.put(f"{V}/categories/sort", json={"space": "personal", "sort": "visits"})
    assert now()[b] == ("visits", True)


def test_new_category_with_icon(admin):
    r = admin.post(f"{V}/categories", json={"name": "영화", "color": "#2f6fde", "icon": "film"})
    assert r.status_code == 201 and r.json()["icon"] == "film"
    assert cat(admin, "그냥") and admin.get(f"{V}/board").json()["categories"][-2]["icon"] == ""
    assert admin.post(f"{V}/categories", json={"name": "x", "color": "#2f6fde", "icon": "<b>"}).status_code == 422
    assert admin.post(f"{V}/categories", json={"name": "x", "color": "#2f6fde", "icon": "img:" + "0" * 64}).status_code == 404
