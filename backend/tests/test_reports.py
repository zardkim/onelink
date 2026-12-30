from test_board import V


def test_reports_reach_the_admin(admin, other):
    def send(address, **more):
        return other.post(f"{V}/app-reports", json={"address": address, "device": "iPhone, iOS 26.0", **more})
    # 주소의 뒷부분은 남기지 않는다
    assert send("MyApp://open?user=secret", name="내 앱").status_code == 204
    assert send("myapp://other").status_code == 204
    assert send("itms-apps://apps.apple.com/kr/app/id429865523?token=1", name="DS finder").status_code == 204
    got = admin.get(f"{V}/admin/app-reports").json()
    assert {(r["address"], r["name"], r["count"]) for r in got} == {("myapp://", "내 앱", 2), ("itms-apps://apps.apple.com/kr/app/id429865523", "DS finder", 1)}
    assert len(admin.delete(f"{V}/admin/app-reports/{got[0]['id']}").json()) == 1
    for bad in ("https://a.com", "javascript:alert(1)", "", "plain"):
        assert send(bad).status_code == 422
    assert other.get(f"{V}/admin/app-reports").status_code == 403
