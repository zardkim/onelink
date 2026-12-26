from datetime import timedelta

from sqlalchemy import update

from app import status
from app.db import SessionLocal, utcnow
from app.models import Trash

from test_board import V, cat, mark
from test_hidden import hide, key_for, shown

T = f"{V}/admin/trash"


def board(c, headers=None):
    return c.get(f"{V}/board", headers=headers).json()


def items(c):
    return c.get(T).json()["items"]


def test_bookmark_comes_back_as_it_was(admin):
    a = cat(admin)
    b = mark(admin, a, "https://b.com/x", title="비", is_favorite=True)
    mark(admin, a, "https://c.com/")
    admin.post(f"{V}/bookmarks/{b}/visit")
    before = next(x for x in board(admin)["bookmarks"] if x["id"] == b)
    assert admin.delete(f"{V}/bookmarks/{b}").status_code == 204
    item, = items(admin)
    assert (item["kind"], item["name"], item["url"], item["category"], item["username"]) == ("bookmark", "비", "https://b.com/x", "개발", "boss")
    assert admin.post(f"{T}/{item['id']}/restore").status_code == 204
    after = next(x for x in board(admin)["bookmarks"] if x["title"] == "비")
    same = ("category_id", "url", "is_favorite", "last_visited_at", "check_enabled")
    assert {k: after[k] for k in same} == {k: before[k] for k in same} and after["visits"] > 0.9
    assert items(admin) == [] and admin.post(f"{T}/{item['id']}/restore").status_code == 404


def test_category_comes_back_with_everything(admin):
    a = cat(admin)
    for n in range(3):
        mark(admin, a, f"https://b{n}.com/")
    admin.patch(f"{V}/categories/{a}", json={"sort": "name", "descending": True})
    admin.delete(f"{V}/categories/{a}")
    assert board(admin) == {"categories": [], "bookmarks": []}
    item, = items(admin)
    assert (item["kind"], item["name"], item["count"]) == ("category", "개발", 3)
    admin.post(f"{T}/{item['id']}/restore")
    back = board(admin)
    assert [b["url"] for b in back["bookmarks"]] == [f"https://b{n}.com/" for n in range(3)]
    assert back["categories"][0]["sort"] == "name" and back["categories"][0]["descending"]


def test_bookmark_whose_category_is_gone(admin):
    a, b = cat(admin), cat(admin, "뉴스")
    x = mark(admin, a, "https://x.com/")
    admin.delete(f"{V}/bookmarks/{x}")
    admin.delete(f"{V}/categories/{a}?move_to={b}")
    assert len(items(admin)) == 1  # 옮기고 지운 빈 카테고리는 넣지 않는다
    cat(admin, "번호를 다시 쓴 곳")
    admin.post(f"{T}/{items(admin)[0]['id']}/restore")
    now = board(admin)
    home = next(c for c in now["categories"] if c["id"] == now["bookmarks"][0]["category_id"])
    assert home["name"] == "개발"


def test_only_admins(admin, other):
    x = mark(other, cat(other), "https://x.com/")
    other.delete(f"{V}/bookmarks/{x}")
    item, = items(admin)
    assert item["username"] == "guest"
    for method, path in (("get", ""), ("post", f"/{item['id']}/restore"), ("delete", f"/{item['id']}"), ("delete", "")):
        assert getattr(other, method)(T + path).status_code == 403
    admin.post(f"{T}/{item['id']}/restore")
    assert shown(other) == {"https://x.com/"} and shown(admin) == set()
    other.delete(f"{V}/bookmarks/{board(other)['bookmarks'][0]['id']}")
    assert admin.delete(f"{T}/{items(admin)[0]['id']}").status_code == 204 and items(admin) == []


def test_merged_duplicates_and_expiry(admin):
    a = cat(admin)
    x, y = mark(admin, a, "https://x.com/"), mark(admin, a, "https://x.com")
    admin.post(f"{V}/duplicates/merge", json={"keep": x, "remove": [y]})
    assert len(items(admin)) == 1
    mark(admin, a, "https://z.com/"), admin.delete(f"{V}/categories/{a}")
    with SessionLocal() as db:
        db.execute(update(Trash).where(Trash.kind == "bookmark").values(deleted_at=utcnow() - timedelta(days=31)))
        db.commit()
    status.tidy()
    assert [i["kind"] for i in items(admin)] == ["category"]
    assert admin.delete(T).status_code == 204 and items(admin) == []


def test_hidden_items_stay_hidden(admin):
    secret = cat(admin, "비밀")
    x = mark(admin, secret, "https://secret.com/")
    hide(admin, secret)
    admin.delete(f"{V}/bookmarks/{x}", headers=key_for(admin, secret))
    text = admin.get(T).text
    assert "secret.com" not in text and "비밀" not in text and '"hidden":true' in text
    # 숨김을 풀었어도 되돌린 것은 숨긴 카테고리로 간다
    admin.delete(f"{V}/categories/{secret}/pin", headers=key_for(admin, secret))
    admin.post(f"{T}/{items(admin)[0]['id']}/restore")
    assert shown(admin) == set()
    new = next(c for c in board(admin)["categories"] if c["hidden"])
    assert shown(admin, key_for(admin, new["id"])) == {"https://secret.com/"}
    admin.delete(f"{V}/categories/{new['id']}", headers=key_for(admin, new["id"]))
    admin.post(f"{T}/{items(admin)[0]['id']}/restore")
    assert shown(admin) == set() and any(c["hidden"] for c in board(admin)["categories"])
