import ast
import json
import re
from pathlib import Path

import pytest

from app import i18n
from test_board import V, cat, mark

APP = Path(i18n.__file__).parent
KOREAN = re.compile("[가-힣]")
# 분류용 낱말, AI에 주는 지시, 로그는 사용자에게 보이지 않는다.
SKIP = {"i18n.py", "classify.py"}


def shown_texts():
    for path in APP.rglob("*.py"):
        if path.name in SKIP:
            continue
        tree = ast.parse(path.read_text("utf-8"))
        hidden = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant):
                hidden.add(node.value)
            if isinstance(node, ast.Call) and ast.unparse(node.func).startswith("log."):
                hidden.update(ast.walk(node))
            if isinstance(node, ast.JoinedStr) and node not in hidden:
                hidden.update(node.values)
                text = "".join(v.value if isinstance(v, ast.Constant) else "7" for v in node.values)
                if KOREAN.search(text):
                    yield path.name, text
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node not in hidden and KOREAN.search(node.value):
                yield path.name, node.value


@pytest.mark.parametrize("lang", i18n.MESSAGES)
def test_every_message_is_translated(lang):
    texts = [(f, s) for f, s in shown_texts() if not s.startswith(("북마크한 사이트를", '{"answers"', "[앱 연결 오류]", "휴대폰에서 앱이 열리지")) and s != "초과"
             and f not in ("safe_http.py", "favicons.py")]  # 이 둘의 오류는 안에서만 쓰인다
    assert len(texts) > 60
    assert [x for x in texts if KOREAN.search(i18n.t(x[1], lang))] == []


@pytest.mark.parametrize("lang", i18n.MESSAGES)
def test_suggested_names_are_translated(lang):
    from app.classify import TOPICS, topic_of
    assert not [x.name for x in TOPICS if KOREAN.search(i18n.t(x.name, lang))]
    # 번역한 이름으로 만든 카테고리도 다음에 같은 주제로 알아본다
    assert not [x.name for x in TOPICS if topic_of(i18n.t(x.name, lang)) is not x or topic_of(x.name) is not x]


@pytest.mark.parametrize("header, lang", [
    (None, "ko"), ("*", "ko"), ("ko-KR,ko;q=0.9,en;q=0.8", "ko"), ("en-US,en;q=0.9,ko;q=0.8", "en"), ("fr-FR,ko;q=0.5", "ko"), ("fr", "en"),
])
def test_pick(header, lang):
    assert i18n.pick(header) == lang


def test_answers_follow_the_request(admin):
    en = {"Accept-Language": "en"}
    a = cat(admin)
    assert admin.get(f"{V}/nothing", headers=en).json() == {"detail": "There is no such feature."}
    r = admin.post(f"{V}/bookmarks", json={"url": "javascript:alert(1)", "category_id": a}, headers=en)
    assert r.json()["detail"] == "Only http and https addresses can be added."
    r = admin.post(f"{V}/categories", json={"name": "", "color": "#2f6fde"}, headers=en)
    assert r.json()["detail"] == "Name: this is required."
    assert admin.post(f"{V}/categories", json={"name": "", "color": "#2f6fde"}).json()["detail"] == "이름: 내용을 입력해 주세요."
    assert admin.post(f"{V}/bookmarks/suggest", json={"url": "https://coupang.com"}, headers=en).json()["new_name"] == "Shopping"
    r = admin.post(f"{V}/bookmarks", json={"url": "https://x.com"}, headers={**en, "Origin": "https://evil.com"})
    assert r.json()["detail"] == "Requests from other sites aren't accepted."


def test_status_reason_and_setting(admin):
    from app.db import SessionLocal, utcnow
    from app.models import SiteCheck
    mark(admin, cat(admin), "https://a.com")
    with SessionLocal() as db:
        db.merge(SiteCheck(url="https://a.com", state="gone", reason="페이지가 없습니다 (404)", fail_count=2, checked_at=utcnow()))
        db.commit()
    reason = lambda **h: admin.get(f"{V}/board", headers=h).json()["bookmarks"][0]["reason"]
    assert reason() == "페이지가 없습니다 (404)" and reason(**{"Accept-Language": "en"}) == "Page not found (404)"
    assert admin.get(f"{V}/auth/me").json()["language"] == "system"
    assert admin.patch(f"{V}/me/settings", json={"language": "en"}).json()["language"] == "en"
    assert admin.patch(f"{V}/me/settings", json={"language": "../x"}).status_code == 422


def test_extension_locales_match():
    root = APP.parent.parent / "extension"
    ko, en = (json.loads((root / f"_locales/{x}/messages.json").read_text("utf-8")) for x in ("ko", "en"))
    assert ko.keys() == en.keys()
    for key in ko:
        assert not KOREAN.search(en[key]["message"])
        assert set(re.findall(r"\$\d", ko[key]["message"])) == set(re.findall(r"\$\d", en[key]["message"]))
    code = "".join(p.read_text("utf-8") for p in root.iterdir() if p.suffix in (".js", ".html", ".json"))
    used = set(re.findall(r'data-t="(\w+)"|\bt\(\'(\w+)\'|__MSG_(\w+)__', code))
    assert {x for group in used for x in group if x} == set(ko)
