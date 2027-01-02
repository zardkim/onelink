import os
import tempfile

os.environ["DATA_DIR"] = tempfile.mkdtemp(prefix="onelink-test-")

import pytest
from fastapi.testclient import TestClient

from app import auth, favicons, starter, tagging
from app.db import Base, engine, migrate
from app.main import app

PASSWORD = "correct-horse-1"


@pytest.fixture(scope="session", autouse=True)
def schema():
    migrate()


@pytest.fixture(autouse=True)
def clean(monkeypatch):
    monkeypatch.setattr(favicons, "enqueue", lambda _id: None)
    monkeypatch.setattr(tagging, "enqueue", lambda _id: None)
    monkeypatch.setattr(starter, "SITES", [])  # 처음 넣는 사이트는 test_starter.py에서만 본다
    auth.login_limit.clear()
    auth.signup_limit.clear()
    for limit in (auth.pairing_limit, auth.check_limit, auth.ai_limit, auth.check_all_limit, auth.photo_limit, auth.icon_limit, auth.web_limit):
        limit.clear()
    yield
    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def admin(client):
    r = client.post("/api/v1/setup", json={"username": "boss", "password": PASSWORD, "signup_enabled": True})
    assert r.status_code == 201
    return client


@pytest.fixture
def other(admin):
    c = TestClient(app)
    assert c.post("/api/v1/auth/signup", json={"username": "guest", "password": PASSWORD}).status_code == 201
    return c
