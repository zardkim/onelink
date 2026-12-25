from app import classify
from test_board import V, cat, ids, mark
from test_classify import claude, turn_on  # noqa: F401


def review(c, bookmark, **body):
    return c.post(f"{V}/bookmarks/{bookmark}/suggest", json=body)


def move(c, *moves, space="personal"):
    return c.post(f"{V}/organize/move", json={"space": space, "moves": list(moves)})


def test_rules_without_ai(admin):
    dev, etc, code = cat(admin, "개발"), cat(admin, "기타"), cat(admin, "코딩 개발")
    assert admin.get(f"{V}/organize").json() == {"ai": None, "parallel": 3}
    assert review(admin, mark(admin, etc, "https://github.com/a")).json()["category_id"] == dev
    assert review(admin, mark(admin, code, "https://stackoverflow.com/a")).json()["category_id"] == code  # 지금도 맞다
    assert review(admin, mark(admin, etc, "https://coupang.com")).json()["new_name"] == "쇼핑"
    r = review(admin, mark(admin, etc, "https://unknown.example.com")).json()
    assert (r["category_id"], r["new_name"], r["source"]) == (None, None, None)
    assert classify.fits("https://github.com", "개발") and not classify.fits("https://github.com", "기타")


def test_ai_sees_current_category_and_earlier_names(admin, claude):
    etc, hobby = cat(admin, "읽을거리"), cat(admin, "취미")
    b = mark(admin, etc, "https://knit.example.com/a?token=secret", title="도안")
    turn_on(admin)
    assert admin.get(f"{V}/organize").json()["ai"] == "Claude"
    claude.answer = {"category": "-1", "new_name": None}
    assert review(admin, b, names=["뜨개질", "취미"]).json()["new_name"] == "뜨개질"
    body = str(claude.requests[-1][1])
    assert "current" in body and "secret" not in body and '"-1": "뜨개질"' in body and '"-2"' not in body
    claude.answer = {"category": "new", "new_name": "취미"}
    assert review(admin, b).json()["category_id"] == hobby
    claude.answer = {"category": str(etc), "new_name": None}
    assert review(admin, b).json()["category_id"] == etc
    sent = len(claude.requests)
    assert review(admin, mark(admin, etc, "http://192.168.0.1")).status_code == 200
    assert len(claude.requests) == sent  # 내부망 주소는 보내지 않는다
    claude.status = 429
    r = review(admin, b)
    assert r.status_code == 400 and "한도" in r.json()["detail"]


def test_ai_is_not_offered_the_unsorted_pile(admin, claude):
    pile = cat(admin, "가져온 북마크")
    b = mark(admin, pile, "https://knit.example.com", title="도안")
    turn_on(admin)
    claude.answer = {"category": "new", "new_name": "뜨개질"}
    assert review(admin, b).json()["new_name"] == "뜨개질"
    body = str(claude.requests[-1][1])
    assert "가져온" not in body and '"current"' not in body
    assert classify.is_vague("Other") and classify.is_vague("기타 등등") and not classify.is_vague("Mother's recipes")


def test_move(admin):
    a, b = cat(admin, "가"), cat(admin, "나")
    one, two, three, four = (mark(admin, a, f"https://{n}.example.com") for n in range(4))
    old = mark(admin, b, "https://old.example.com")
    r = move(admin, {"category_id": b, "ids": [two, one, 9999]}, {"name": "새것", "color": "#15803d", "ids": [three]},
             {"name": "나", "ids": [four]})
    assert r.json() == {"moved": 4}
    assert ids(admin, b) == [old, two, one, four] and ids(admin, a) == []
    made = admin.get(f"{V}/board").json()["categories"][-1]
    assert made["name"] == "새것" and made["color"] == "#15803d" and ids(admin, made["id"]) == [three]
    # 하나라도 잘못되면 아무것도 옮기지 않는다
    assert move(admin, {"category_id": a, "ids": [one]}, {"category_id": 9999, "ids": [two]}).status_code == 404
    assert move(admin, {"category_id": a, "ids": [one]}, {"ids": [two]}).status_code == 422
    assert ids(admin, a) == []
    assert move(admin, {"category_id": a, "ids": [one]}, space="work").status_code == 403


def test_other_users(admin, other):
    mine, theirs = cat(admin), cat(other)
    b = mark(admin, mine)
    assert review(other, b).status_code == 404
    assert move(other, {"category_id": theirs, "ids": [b]}).json() == {"moved": 0}
    assert move(other, {"category_id": mine, "ids": [b]}).status_code == 404
    assert ids(admin, mine) == [b]
