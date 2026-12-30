import json
from types import SimpleNamespace

from app.db import SessionLocal
from app.models import Setting
from app.routers import reports
from test_board import V


def test_reports_reach_the_admin_and_github(admin, other, monkeypatch):
    sent, status = [], [201]

    def request(method, url, *, content, headers, extensions):
        sent.append((method, url, json.loads(content), headers["Authorization"]))
        return SimpleNamespace(status=status[0], content=json.dumps({"html_url": f"https://github.com/zardkim/onelink/issues/{len(sent)}"}).encode())
    monkeypatch.setattr(reports.httpcore, "request", request)
    monkeypatch.setattr(reports, "last_error", "")

    def send(address, **more):
        return other.post(f"{V}/app-reports", json={"address": address, "device": "iPhone, iOS 26.0", **more})
    # 토큰이 없으면 서버에만 남고, 주소의 뒷부분은 남기지 않는다
    assert send("MyApp://open?user=secret", name="내 `앱`\n@x").json() == {"auto": False}
    assert send("myapp://other").json() == {"auto": False}
    assert send("itms-apps://apps.apple.com/kr/app/id429865523?token=1", name="DS finder").status_code == 200
    got = admin.get(f"{V}/admin/app-reports").json()
    assert {(r["address"], r["count"]) for r in got["items"]} == {("myapp://", 2), ("itms-apps://apps.apple.com/kr/app/id429865523", 1)}
    assert not got["auto"] and not sent
    # 토큰을 넣으면 기다리던 것을 한 번씩만 올린다
    status[0] = 401
    got = admin.put(f"{V}/admin/app-reports/token", json={"token": "github_pat_abc"}).json()
    assert got["auto"] and "토큰" in got["error"] and len(sent) == 1
    status[0] = 201
    assert send("myapp://again").json() == {"auto": True}
    got = admin.get(f"{V}/admin/app-reports").json()
    assert all(r["issue"].startswith("https://github.com/") for r in got["items"]) and not got["error"] and len(sent) == 3
    assert send("myapp://again").json() == {"auto": True} and len(sent) == 3
    text = json.dumps(sent, ensure_ascii=False)
    assert "secret" not in text and "token=1" not in text and "내 앱 @x" in text and sent[0][1].endswith("zardkim/onelink/issues")
    # 토큰은 암호화해 두고 돌려주지 않는다
    with SessionLocal() as db:
        assert "github_pat" not in db.get(Setting, "github_token").value
    assert "github_pat" not in admin.get(f"{V}/admin/app-reports").text
    assert not admin.put(f"{V}/admin/app-reports/token", json={"token": ""}).json()["auto"]
    assert len(admin.delete(f"{V}/admin/app-reports/{got['items'][0]['id']}").json()["items"]) == 1
    for bad in ("https://a.com", "javascript:alert(1)", "", "plain"):
        assert send(bad).status_code == 422
    assert other.get(f"{V}/admin/app-reports").status_code == 403
    assert other.put(f"{V}/admin/app-reports/token", json={"token": "x"}).status_code == 403
