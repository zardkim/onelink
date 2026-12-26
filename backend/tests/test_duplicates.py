import pytest

from test_board import V, cat, mark


def groups(c):
    return [(g["kind"], [i["id"] for i in g["items"]]) for g in c.get(f"{V}/duplicates").json()["groups"]]


def merge(c, keep, *remove):
    return c.post(f"{V}/duplicates/merge", json={"keep": keep, "remove": list(remove)}).status_code


def keep_all(c, index=0):
    g = c.get(f"{V}/duplicates").json()["groups"][index]
    body = {"key": g["key"], "space": g["space"], "ids": [i["id"] for i in g["items"]]}
    assert c.post(f"{V}/duplicates/keep-all", json=body).status_code == 204


def urls(c):
    return {b["id"]: b["url"] for b in c.get(f"{V}/board").json()["bookmarks"]}


def test_merge_keeps_favorite_and_everything_else(admin):
    a, b = cat(admin), cat(admin, "뉴스")
    first = mark(admin, a, "https://a.com/x?utm_source=n")
    second = mark(admin, b, "https://A.com/x/", is_favorite=True)
    others = [mark(admin, a, u) for u in ("https://a.com/x?id=1", "https://a.com/X", "https://a.com:8443/x", "https://a.com/x#/y")]
    assert groups(admin) == [("same", [first, second])]
    assert merge(admin, first, second) == 204
    board = {x["id"]: x for x in admin.get(f"{V}/board").json()["bookmarks"]}
    assert set(board) == {first, *others}
    assert board[first]["is_favorite"] and board[first]["url"] == "https://a.com/x?utm_source=n"
    assert groups(admin) == []


def test_similar_comes_after_same(admin):
    a = cat(admin)
    x = mark(admin, a, "https://a.com")
    y = mark(admin, a, "https://a.com/")
    z = mark(admin, a, "http://www.a.com")
    assert groups(admin) == [("same", [x, y])]
    merge(admin, y, x)
    assert groups(admin) == [("similar", [y, z])]
    keep_all(admin)
    assert groups(admin) == []


def test_keep_all_until_something_new(admin):
    a = cat(admin)
    x, y = mark(admin, a), mark(admin, a)
    keep_all(admin)
    assert groups(admin) == []
    z = mark(admin, a)
    assert groups(admin) == [("same", [x, y, z])]
    admin.delete(f"{V}/bookmarks/{z}")
    assert groups(admin) == []
    # 지운 번호가 다시 쓰여도 새 항목으로 본다
    assert groups(admin) == [] and mark(admin, a) == z
    assert groups(admin) == [("same", [x, y, z])]


def test_keep_all_does_not_hide_unseen_item(admin):
    a = cat(admin)
    x, y = mark(admin, a), mark(admin, a)
    g = admin.get(f"{V}/duplicates").json()["groups"][0]
    mark(admin, a)
    admin.post(f"{V}/duplicates/keep-all", json={"key": g["key"], "space": "personal", "ids": [x, y]})
    assert len(groups(admin)[0][1]) == 3


def test_spaces_are_separate(admin):
    admin.patch(f"{V}/me/settings", json={"work_enabled": True})
    p, w = mark(admin, cat(admin)), mark(admin, cat(admin, space="work"))
    assert groups(admin) == []
    assert merge(admin, p, w) == 409
    w2 = mark(admin, cat(admin, "둘", "work"))
    assert groups(admin) == [("same", [w, w2])]
    admin.patch(f"{V}/me/settings", json={"work_enabled": False})
    assert groups(admin) == [] and merge(admin, w, w2) == 404


def test_merge_refuses_anything_doubtful(admin, other):
    a = cat(admin)
    x, y, z = mark(admin, a), mark(admin, a), mark(admin, a, "https://else.com")
    theirs = mark(other, cat(other))
    before = urls(admin)
    assert merge(admin, x, y, z) == 409
    assert merge(admin, x, y, theirs) == 404
    assert merge(admin, x, x) == 422 and merge(admin, x) == 422
    assert merge(admin, x, y, 99999) == 404
    assert urls(admin) == before and len(urls(other)) == 1
    # 화면을 연 뒤 다른 기기에서 주소를 고친 경우
    admin.patch(f"{V}/bookmarks/{y}", json={"url": "https://changed.com"})
    assert merge(admin, x, y) == 409 and len(urls(admin)) == 3


@pytest.mark.parametrize("url, similar", [("https://example.com/", False), ("http://www.example.com", True)])
def test_lookup_tells_where(admin, url, similar):
    a = cat(admin)
    b = mark(admin, a)
    assert admin.get(f"{V}/bookmarks/lookup", params={"url": url}).json() == [
        {"id": b, "category_id": a, "category": "개발", "title": "example.com", "url": "https://example.com", "similar": similar}]


def test_same_name_on_one_site(admin):
    a, b = cat(admin), cat(admin, "뉴스")
    first = mark(admin, a, "https://www.shop.com/", title="멋진 가게")
    second = mark(admin, b, "https://m.shop.com/main?x=1", title=" 멋진  가게 ")
    mark(admin, a, "https://other.com/", title="멋진 가게")
    mark(admin, a, "https://www.shop.com/a", title="로그인"), mark(admin, a, "https://www.shop.com/b", title="로그인")
    mark(admin, a, "http://192.168.0.2:5000/", title="DSM"), mark(admin, a, "http://192.168.0.2:5001/", title="DSM")
    assert groups(admin) == [("title", [first, second])]
    keep_all(admin)
    r = admin.get(f"{V}/duplicates").json()
    assert r["groups"] == [] and r["kept"] == {"personal": 1, "work": 0}
    assert admin.post(f"{V}/duplicates/show-kept", json={"space": "personal"}).status_code == 204
    assert merge(admin, first, second) == 204 and groups(admin) == []
    x, y = mark(admin, a, "https://x.com/1", title="하나"), mark(admin, a, "https://x.com/2", title="둘")
    assert merge(admin, x, y) == 409
