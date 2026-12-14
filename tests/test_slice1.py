import secrets
from unittest.mock import patch

import pytest
from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import create_app
from app.models import StudyGroup, User
from app.services import students


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(f"sqlite:///{tmp_path}/test.db")) as browser:
        yield browser


@pytest.fixture
def account():
    return {"email": "student@example.org", "password": secrets.token_urlsafe()}


def users(client):
    with Session(client.app.state.engine) as db:
        return list(db.scalars(select(User)))


def sign_in(client, account):
    assert client.post("/register", data=account).status_code == 200
    return client.post("/login", data=account)


@pytest.mark.parametrize("start", ["/"], ids=["AC-1 register and sign in"])
def test_ac_1_register(client, account, start):
    assert "Sign in" in client.get(start).text
    assert "Create account" in client.get("/register").text
    response = client.post("/register", data=account)
    assert "Account created" in response.text
    user, = users(client)
    assert user.email == account["email"]
    assert account["password"] not in user.password_hash
    assert PasswordHasher().verify(user.password_hash, account["password"])
    response = client.post("/login", data=account, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/groups"
    assert "httponly" in response.headers["set-cookie"].lower()
    assert client.cookies["session"]


@pytest.mark.parametrize("field,value", [("email", "bad"), ("password", "  ")],
                         ids=["AC-1 invalid email", "AC-1 blank password"])
def test_ac_1_invalid(client, account, field, value):
    response = client.post("/register", data={**account, field: value})
    assert response.status_code == 422
    assert 'role="alert"' in response.text
    assert not users(client)


@pytest.mark.parametrize("email", ["student@example.org", "STUDENT@example.org"],
                         ids=["AC-2 duplicate", "AC-2 case variant"])
def test_ac_2_duplicate(client, account, email):
    client.post("/register", data=account)
    response = client.post("/register", data={"email": email, "password": secrets.token_hex()})
    assert response.status_code == 409
    assert "already registered" in response.text
    user, = users(client)
    assert PasswordHasher().verify(user.password_hash, account["password"])


@pytest.mark.parametrize("email", ["student@example.org", "other@example.org"],
                         ids=["AC-3 wrong password", "AC-3 unknown account"])
def test_ac_3_rejected(client, account, email):
    client.post("/register", data=account)
    response = client.post("/login", data={"email": email, "password": secrets.token_hex()})
    assert response.status_code == 401
    assert "Incorrect email or password" in response.text
    assert "session" not in client.cookies
    assert client.get("/groups").status_code == 401


@pytest.mark.parametrize("path", ["/groups", "/"], ids=["AC-4 listing", "AC-4 home"])
def test_ac_4_listing(client, account, path):
    assert sign_in(client, account).status_code == 200
    with Session(client.app.state.engine) as db:
        groups = list(db.scalars(select(StudyGroup)))
        assert len(groups) == 2
        groups[0].name = "Updated name"
        db.commit()
        response = client.get(path)
        assert response.status_code == 200
        for group in groups:
            for field in (group.name, group.description, group.course.name):
                assert field in response.text


@pytest.mark.parametrize("token", [None, "invalid"], ids=["AC-5 anonymous", "AC-5 invalid"])
def test_ac_5_protected(client, token):
    if token:
        client.cookies.set("session", token)
    response = client.get("/groups")
    assert response.status_code == 401
    assert "Sign in to view" in response.text
    assert "Query Club" not in response.text
    with Session(client.app.state.engine) as db, pytest.raises(students.AuthenticationRequired):
        students.list_groups(db, token)


@pytest.mark.parametrize("action", ["logout", "expiry"], ids=["AC-5 revoked", "AC-5 expired"])
def test_ac_5_session_ends(client, account, action):
    sign_in(client, account)
    token = client.cookies["session"]
    if action == "logout":
        client.post("/logout")
        assert "session" not in client.cookies
        client.cookies.set("session", token)
    else:
        with patch("app.services.students.time") as clock:
            clock.time.return_value = 10**10
            assert client.get("/groups").status_code == 401
        return
    assert client.get("/groups").status_code == 401
