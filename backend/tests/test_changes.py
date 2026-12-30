from test_board import V, cat, mark


def rev(c):
    return c.get(f"{V}/board/rev").json()["rev"]


def test_rev_follows_the_board(admin, other):
    a = cat(admin)
    now, theirs = rev(admin), rev(other)
    assert admin.get(f"{V}/board").json()["rev"] == now == rev(admin)
    b = mark(admin, a)
    assert (after := rev(admin)) != now and admin.get(f"{V}/board").json()["rev"] == after
    # 다른 사용자의 화면은 다시 받지 않는다
    assert rev(other) == theirs
    # 방문 기록, 분류 제안, 실패한 요청으로는 바뀌지 않는다
    admin.post(f"{V}/bookmarks/{b}/visit")
    admin.post(f"{V}/bookmarks/suggest", json={"url": "https://a.example", "title": "", "space": "personal"})
    assert admin.patch(f"{V}/bookmarks/9999", json={"title": "x"}).status_code == 404
    assert rev(admin) == after
    admin.delete(f"{V}/bookmarks/{b}")
    assert rev(admin) != after


def test_extension_bumps_and_trash_reaches_everyone(admin, other, client):
    a = cat(other)
    b = mark(other, a)
    code = other.post(f"{V}/extension/pairing-code").json()["code"]
    token = client.post(f"{V}/extension/pair", json={"code": code, "name": "Chrome"}).json()["token"]
    before = rev(other)
    assert client.post(f"{V}/bookmarks", json={"category_id": a, "url": "https://ext.example"}, headers={"Authorization": f"Bearer {token}"}).status_code == 201
    assert (after := rev(other)) != before
    other.delete(f"{V}/bookmarks/{b}")
    after = rev(other)
    item = admin.get(f"{V}/admin/trash").json()["items"][0]["id"]
    admin.post(f"{V}/admin/trash/{item}/restore")
    assert rev(other) != after


def test_signed_out(admin):
    admin.cookies.clear()
    assert admin.get(f"{V}/board/rev").status_code == 401
