from test_board import V, cat, ids, mark
from test_classify import claude, turn_on  # noqa: F401


def plan(c, **body):
    r = c.post(f"{V}/organize/plan", json={"space": "personal", "together": 0, **body})
    assert r.status_code == 200
    return {g["site"]: g for g in r.json()["groups"]}, r.json()


def ask(c, *groups, space="personal"):
    return c.post(f"{V}/organize/ask", json={"space": space, "groups": list(groups)})


def move(c, *moves, space="personal", remove=()):
    return c.post(f"{V}/organize/move", json={"space": space, "moves": list(moves), "remove": list(remove)})


def test_plan_groups_by_site_without_ai(admin):
    pile, dev = cat(admin, "가져온 북마크"), cat(admin, "개발")
    a, b = mark(admin, pile, "https://docs.docker.com"), mark(admin, dev, "https://hub.docker.com")
    shop, unknown = mark(admin, pile, "https://coupang.com"), mark(admin, pile, "https://unknown.example.com")
    settled = mark(admin, dev, "https://unknown2.example.org")
    assert admin.get(f"{V}/organize").json() == {"ai": None, "parallel": 3, "batch": 20}
    groups, whole = plan(admin)
    assert groups["docker.com"] == {"site": "docker.com", "ids": [a, b], "ask": False, "by_site": False, "category_id": dev, "new_name": None}
    assert groups["coupang.com"]["new_name"] == "쇼핑"
    assert (groups["example.com"]["category_id"], groups["example.com"]["new_name"], groups["example.com"]["ask"]) == (None, None, False)
    assert groups["example.org"]["category_id"] == dev and groups["example.org"]["ids"] == [settled]  # 모르는 것은 옮기지 않는다
    assert "개발" not in whole["names"] and "쇼핑" in whole["names"] and whole["kept"] == []
    assert ask(admin, [unknown]).status_code == 409


def test_address_comes_before_topic(admin, claude):
    pile, dev, own = cat(admin, "가져온 북마크"), cat(admin, "개발"), cat(admin, "우리 회사")
    aa = [mark(admin, c, f"https://{h}.aa.com/x") for h, c in (("a", pile), ("b", dev), ("c", pile))]
    git = [mark(admin, dev, f"https://github.com/{n}") for n in "ab"]
    corp = mark(admin, own, "https://mail.corp.co.kr"), mark(admin, pile, "https://wiki.corp.co.kr")
    lan = [mark(admin, pile, f"http://192.168.0.1:{n}") for n in (80, 81)]
    one = mark(admin, pile, "https://coupang.com")
    turn_on(admin)
    r = admin.post(f"{V}/organize/plan", json={"space": "personal"}).json()  # 따로 정하지 않으면 두 개부터 모은다
    groups = {g["site"]: g for g in r["groups"]}
    assert groups["aa.com"] == {"site": "aa.com", "ids": aa, "ask": False, "by_site": True, "category_id": None, "new_name": "aa.com"}
    assert groups["github.com"]["new_name"] == "github.com" and groups["github.com"]["ids"] == git
    assert groups["corp.co.kr"]["category_id"] == own and groups["corp.co.kr"]["ids"] == [corp[1]]  # 이름을 바꾼 주소 카테고리
    assert groups["192.168.0.1"]["new_name"] == "서버·NAS" and groups["192.168.0.1"]["ids"] == lan
    assert groups["coupang.com"]["new_name"] == "쇼핑" and groups["coupang.com"]["ids"] == [one]
    assert plan(admin, together=3)[0]["github.com"]["category_id"] == dev
    # 옮긴 뒤에는 그대로 있고, 새 북마크도 따라간다
    move(admin, {"name": "aa.com", "ids": aa})
    made = next(c["id"] for c in admin.get(f"{V}/categories").json() if c["name"] == "aa.com")
    groups, whole = plan(admin, together=5)
    assert groups["aa.com"]["category_id"] == made and made not in whole["kept"]
    r = admin.post(f"{V}/bookmarks/suggest", json={"url": "https://d.aa.com", "ask": True}).json()
    assert (r["category_id"], r["source"]) == (made, "history") and claude.requests == []


def test_narrow_categories_are_merged_and_own_ones_kept(admin, claude):
    tools, agents, builders, family = (cat(admin, n) for n in ("AI 도구", "AI 에이전트", "AI 웹사이트 빌더", "우리 가족"))
    for n, (c, url) in enumerate([(tools, "https://chatgpt.com"), (tools, "https://claude.ai"), (agents, "https://crewai.com"),
                                  (builders, "https://lovable.dev"), (builders, "https://builder.example.com")]):
        mark(admin, c, url, title=f"제목 {n}")
    mark(admin, family, "https://github.com/family")
    turn_on(admin)
    groups, whole = plan(admin)
    assert whole["kept"] == [family] and "github.com" not in groups
    assert {groups[s]["category_id"] for s in ("chatgpt.com", "claude.ai", "crewai.com", "lovable.dev")} == {tools}
    assert groups["example.com"]["ask"]
    # AI가 고르지 못해도 지금 카테고리의 주제는 안다
    claude.answer = {"what": "?", "category": "기타"}
    assert ask(admin, groups["example.com"]["ids"]).json() == [{"category_id": tools, "new_name": None}]
    # 직접 고르면 자기 기준의 카테고리도 정리한다
    assert plan(admin, category_id=family)[0]["github.com"]["new_name"] == "개발"


def test_ask_in_batches(admin, claude):
    pile = cat(admin, "가져온 북마크")
    one, two = mark(admin, pile, "https://a.knit.com/x?token=secret", title="뜨개 무늬"), mark(admin, pile, "https://b.knit.com", title="실")
    bread, lan = mark(admin, pile, "https://bread.example.org", title="홈"), mark(admin, pile, "http://192.168.0.1", title="비밀 장비")
    turn_on(admin)
    claude.answer = {"answers": [{"site": 1, "what": "강의", "category": "교육"}, {"site": 2, "what": "빵", "category": "요리·건강"},
                                 {"site": 9, "what": "?", "category": "AI"}]}
    r = ask(admin, [one, two], [bread], [lan], [9999]).json()
    assert [x["new_name"] for x in r] == ["교육", "요리·건강", None, None]
    body = str(claude.requests[-1][1])
    assert "'knit.com'" in body or '"knit.com"' in body
    assert "뜨개 무늬" in body and "실" in body and "손뜨개 모음" in body  # 제목이 '홈'이면 설명을 읽어 보낸다
    assert not [x for x in ("secret", "192.168", "비밀 장비", "가져온") if x in body]
    # 빠진 사이트만 한 번 더 묻는다
    claude.requests.clear()
    claude.answer = {"answers": [{"site": 1, "what": "강의", "category": "교육"}]}
    ask(admin, [one, two], [bread])
    assert len(claude.requests) == 2 and "뜨개 무늬" not in str(claude.requests[1][1]["messages"])
    claude.status = 429
    r = ask(admin, [bread])
    assert r.status_code == 400 and "한도" in r.json()["detail"]


def test_one_category_follows_the_same_site_elsewhere(admin):
    pile, craft = cat(admin, "가져온 북마크"), cat(admin, "취미")
    mark(admin, craft, "https://a.knit.com")
    b = mark(admin, pile, "https://b.knit.com")
    groups, _ = plan(admin, category_id=pile)
    assert groups["knit.com"] == {"site": "knit.com", "ids": [b], "ask": False, "by_site": False, "category_id": craft, "new_name": None}


def test_move_removes_only_empty_categories(admin, other):
    a, b, c, theirs = cat(admin, "가"), cat(admin, "나"), cat(admin, "다"), cat(other)
    x, y = mark(admin, a, "https://x.example.com"), mark(admin, b, "https://y.example.com")
    r = move(admin, {"category_id": c, "ids": [x]}, remove=[a, b, theirs, 9999])
    assert r.json() == {"moved": 1, "removed": 1}
    assert [q["id"] for q in admin.get(f"{V}/categories").json()] == [b, c]
    assert ids(admin, b) == [y] and len(other.get(f"{V}/categories").json()) == 1


def test_move(admin):
    a, b = cat(admin, "가"), cat(admin, "나")
    one, two, three, four = (mark(admin, a, f"https://{n}.example.com") for n in range(4))
    old = mark(admin, b, "https://old.example.com")
    r = move(admin, {"category_id": b, "ids": [two, one, 9999]}, {"name": "새것", "color": "#15803d", "ids": [three]},
             {"name": "나", "ids": [four]})
    assert r.json() == {"moved": 4, "removed": 0}
    assert ids(admin, b) == [old, two, one, four] and ids(admin, a) == []
    made = admin.get(f"{V}/board").json()["categories"][-2]  # 맨 뒤는 히든 카테고리
    assert made["name"] == "새것" and made["color"] == "#15803d" and ids(admin, made["id"]) == [three]
    # 하나라도 잘못되면 아무것도 옮기지 않는다
    assert move(admin, {"category_id": a, "ids": [one]}, {"category_id": 9999, "ids": [two]}).status_code == 404
    assert move(admin, {"category_id": a, "ids": [one]}, {"ids": [two]}).status_code == 422
    assert ids(admin, a) == []
    assert move(admin, {"category_id": a, "ids": [one]}, space="work").status_code == 403


def test_other_users(admin, other):
    mine, theirs = cat(admin), cat(other)
    b = mark(admin, mine)
    assert plan(other)[0] == {}
    assert other.post(f"{V}/organize/plan", json={"space": "personal", "category_id": mine}).status_code == 404
    assert ask(other, [b], space="work").status_code == 403
    assert move(other, {"category_id": theirs, "ids": [b]}).json() == {"moved": 0, "removed": 0}
    assert move(other, {"category_id": mine, "ids": [b]}).status_code == 404
    assert ids(admin, mine) == [b]
