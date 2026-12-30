import pytest
from fastapi.testclient import TestClient

from app import starter
from app.main import app

from conftest import PASSWORD

URLS = ["https://svrforum.com/", "https://github.com/zardkim/onelink"]
SITES = starter.SITES


@pytest.fixture(autouse=True)
def sites(clean, monkeypatch):
    monkeypatch.setattr(starter, "SITES", SITES)


def shown(client):
    return [b["url"] for b in client.get("/api/v1/board").json()["bookmarks"] if b["is_favorite"]]


def test_every_new_account_starts_with_the_sites(admin, other):
    assert shown(admin) == shown(other) == URLS
    assert admin.post("/api/v1/admin/users", json={"username": "third", "password": PASSWORD, "role": "user"}).status_code == 201
    third = TestClient(app)
    assert third.post("/api/v1/auth/login", json={"username": "third", "password": PASSWORD}).status_code == 200
    assert shown(third) == URLS


def test_deleted_sites_do_not_come_back(admin):
    for b in admin.get("/api/v1/board").json()["bookmarks"]:
        assert admin.delete(f"/api/v1/bookmarks/{b['id']}").status_code < 300
    admin.post("/api/v1/auth/login", json={"username": "boss", "password": PASSWORD})
    assert shown(admin) == []
