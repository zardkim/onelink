from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.main import app

PASSWORD = "correct-horse-1"

V = "/api/v1"


def test_first_account_is_admin_and_setup_closes(client):
    assert client.get(f"{V}/auth/config").json() == {"needs_setup": True, "signup_enabled": False, "site_name": "OneLink"}
    assert client.post(f"{V}/auth/signup", json={"username": "aa", "password": PASSWORD}).status_code == 403
    r = client.post(f"{V}/setup", json={"username": "boss", "password": PASSWORD})
    assert r.json()["role"] == "admin" and "password_hash" not in r.json()
    assert client.get(f"{V}/auth/config").json()["needs_setup"] is False
    assert client.post(f"{V}/setup", json={"username": "two", "password": PASSWORD}).status_code == 409


def test_concurrent_setup_makes_one_admin(client):
    def go(i):
        return TestClient(app).post(f"{V}/setup", json={"username": f"user{i}", "password": PASSWORD}).status_code
    with ThreadPoolExecutor(6) as pool:
        assert sorted(pool.map(go, range(6))) == [201] + [409] * 5


def test_signup_is_optional_and_never_admin(admin):
    c = TestClient(app)
    r = c.post(f"{V}/auth/signup", json={"username": "guest", "password": PASSWORD, "role": "admin"})
    assert r.status_code == 201 and r.json()["role"] == "user"
    assert c.get(f"{V}/admin/users").status_code == 403
    assert c.post(f"{V}/auth/signup", json={"username": "GUEST", "password": PASSWORD}).status_code == 409
    admin.put(f"{V}/admin/settings", json={"signup_enabled": False, "allow_lan": False, "check_hours": 6})
    assert TestClient(app).post(f"{V}/auth/signup", json={"username": "late", "password": PASSWORD}).status_code == 403
    assert c.get(f"{V}/auth/me").status_code == 200  # 이미 가입한 사람은 계속 쓴다
    assert admin.post(f"{V}/admin/users", json={"username": "added", "password": PASSWORD}).status_code == 201


def test_login_logout_and_rate_limit(admin):
    c = TestClient(app)
    assert c.get(f"{V}/auth/me").status_code == 401
    r = c.post(f"{V}/auth/login", json={"username": "Boss", "password": PASSWORD})
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "secure" not in cookie
    r = TestClient(app).post(f"{V}/auth/login", json={"username": "boss", "password": PASSWORD},
                             headers={"X-Forwarded-Proto": "https"})
    assert "secure" in r.headers["set-cookie"].lower()
    token = c.cookies["onelink_session"]
    c.post(f"{V}/auth/logout")
    assert TestClient(app, cookies={"onelink_session": token}).get(f"{V}/auth/me").status_code == 401
    codes = [c.post(f"{V}/auth/login", json={"username": "boss", "password": "x"}).status_code for _ in range(11)]
    assert codes == [401] * 10 + [429]


def test_password_change_logs_out_other_devices(admin):
    phone = TestClient(app)
    phone.post(f"{V}/auth/login", json={"username": "boss", "password": PASSWORD})
    assert admin.put(f"{V}/me/password", json={"current": "nope", "new": "another-pass-2"}).status_code == 400
    assert admin.put(f"{V}/me/password", json={"current": PASSWORD, "new": "another-pass-2"}).status_code == 204
    assert admin.get(f"{V}/auth/me").status_code == 200
    assert phone.get(f"{V}/auth/me").status_code == 401


def test_last_admin_is_kept(admin, other):
    me = admin.get(f"{V}/auth/me").json()["id"]
    guest = other.get(f"{V}/auth/me").json()["id"]
    assert admin.delete(f"{V}/admin/users/{me}").status_code == 409
    assert admin.patch(f"{V}/admin/users/{me}", json={"role": "user"}).status_code == 409
    assert admin.patch(f"{V}/admin/users/{me}", json={"is_active": False}).status_code == 409
    assert admin.patch(f"{V}/admin/users/{guest}", json={"is_active": False}).status_code == 200
    assert other.get(f"{V}/auth/me").status_code == 401
    assert admin.delete(f"{V}/admin/users/{guest}").status_code == 204


def test_cross_site_requests_are_refused(admin):
    def post(**headers):
        return admin.post(f"{V}/categories", json={"name": "a", "color": "#112233"}, headers=headers).status_code
    assert post(**{"Sec-Fetch-Site": "cross-site"}) == 403
    assert post(**{"Sec-Fetch-Site": "same-site"}) == 403
    assert post(Origin="http://evil.test") == 403
    assert post(Origin="http://testserver") == 201
    # 프록시가 Host를 바꿔도 브라우저가 같은 사이트라고 알려 주면 받는다
    assert post(**{"Sec-Fetch-Site": "same-origin", "Origin": "https://links.test"}) == 201


def test_validation_message_is_korean_and_hides_input(client):
    r = client.post(f"{V}/setup", json={"username": "boss", "password": "short-pw"})
    assert r.status_code == 422 and r.json() == {"detail": "비밀번호: 10자 이상 입력해 주세요."}


def test_site_name(admin, other):
    now = lambda: other.get(f"{V}/auth/config").json()["site_name"]  # noqa: E731
    base = {"signup_enabled": True, "allow_lan": False, "check_hours": 6}
    put = lambda c, **extra: c.put(f"{V}/admin/settings", json={**base, **extra})  # noqa: E731
    assert now() == "OneLink" and admin.get(f"{V}/admin/settings").json()["site_name"] == "OneLink"
    assert put(admin, site_name="  우리집 링크 ").json()["site_name"] == "우리집 링크" and now() == "우리집 링크"
    assert put(admin).json()["site_name"] == "우리집 링크"  # 보내지 않으면 그대로 둔다
    assert put(admin, site_name=" ").status_code == 422 and put(admin, site_name="가" * 31).status_code == 422
    assert put(other, site_name="x").status_code == 403 and now() == "우리집 링크"
