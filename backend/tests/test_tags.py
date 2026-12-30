from test_board import V, cat, mark

from app import transfer


def tags(c, id_):
    return next(b["tags"] for b in c.get(f"{V}/board").json()["bookmarks"] if b["id"] == id_)


def test_tags_are_tidied(admin):
    home = cat(admin)
    row = admin.post(f"{V}/bookmarks", json={"category_id": home, "url": "https://a.example", "tags": ["#영화", " 가족  모임 ", "NAS,nas", "", "#"]}).json()
    assert row["tags"] == ["영화", "가족 모임", "NAS"]
    admin.patch(f"{V}/bookmarks/{row['id']}", json={"title": "이름"})
    assert tags(admin, row["id"]) == ["영화", "가족 모임", "NAS"]
    assert admin.patch(f"{V}/bookmarks/{row['id']}", json={"tags": []}).json()["tags"] == []
    assert admin.patch(f"{V}/bookmarks/{row['id']}", json={"tags": ["x" * 101]}).status_code == 422
    assert len(admin.patch(f"{V}/bookmarks/{row['id']}", json={"tags": [str(i) for i in range(50)]}).json()["tags"]) == 20


def test_tags_survive_trash_merge_and_files(admin):
    home = cat(admin)
    a = admin.post(f"{V}/bookmarks", json={"category_id": home, "url": "https://a.example/", "title": "A", "tags": ["하나"]}).json()["id"]
    b = admin.post(f"{V}/bookmarks", json={"category_id": home, "url": "https://a.example/", "title": "A", "tags": ["둘", "하나"]}).json()["id"]
    assert admin.post(f"{V}/duplicates/merge", json={"keep": a, "remove": [b]}).status_code == 204
    assert tags(admin, a) == ["하나", "둘"]
    html = admin.get(f"{V}/export").text
    assert 'TAGS="하나,둘"' in html
    admin.delete(f"{V}/bookmarks/{a}")
    item = admin.get(f"{V}/admin/trash").json()["items"][0]["id"]
    admin.post(f"{V}/admin/trash/{item}/restore")
    assert ["하나", "둘"] in [x["tags"] for x in admin.get(f"{V}/board").json()["bookmarks"]]


def test_mark_without_tags(admin):
    assert tags(admin, mark(admin, cat(admin), "https://b.example")) == []
    assert transfer.Link("f", "https://x").tags == ""
