import json
import secrets
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import create_app
from app.models import GoogleIdentity, User
from app.repositories.database import database_engine
from app.services import students

EMAIL = "owner@example.org"
CALLBACK = "/auth/google/callback"


@pytest.fixture(scope="module")
def key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def browser(tmp_path, monkeypatch, key):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "client")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", secrets.token_hex())
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://testserver")
    app = create_app(f"sqlite:///{tmp_path}/google.db")
    claims = {"sub": "one", "email": EMAIL.upper(), "email_verified": True,
              "aud": "client", "iss": "https://accounts.google.com",
              "exp": int(time.time()) + 600, "iat": int(time.time())}

    def respond(request):
        if request.url.host == "oauth2.googleapis.com":
            data = parse_qs(request.content.decode())
            assert data["code_verifier"] == [client.cookies["oauth_flow"]]
            assert data["redirect_uri"] == ["https://testserver" + CALLBACK]
            if data["code"] == ["bad"]:
                return httpx.Response(400)
            signing_key = key
            if claims.get("forged"):
                signing_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
            token = jwt.encode(claims, signing_key, algorithm="RS256", headers={"kid": "test"})
            return httpx.Response(200, json={"id_token": token})
        assert request.url.host == "www.googleapis.com"
        jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
        return httpx.Response(200, json={"keys": [dict(jwk, kid="test", alg="RS256")]})

    app.state.google.transport = httpx.MockTransport(respond)
    with TestClient(app, base_url="https://testserver", follow_redirects=False) as client:
        client.claims = claims
        yield client


def start(browser, password=None):
    if password is None:
        result = browser.post("/auth/google")
    else:
        result = browser.post("/auth/google/link", data={"password": password})
    assert result.status_code == 303
    query = parse_qs(urlsplit(result.headers["location"]).query)
    assert query["code_challenge_method"] == ["S256"]
    browser.claims["nonce"] = query["nonce"][0]
    return {"state": query["state"][0], "code": "test"}


def local(browser, email=EMAIL):
    account = {"email": email, "password": secrets.token_hex()}
    assert browser.post("/register", data=account).status_code == 303
    assert browser.post("/login", data=account).status_code == 303
    return account


@pytest.mark.parametrize("again", [True], ids=["AC-15 verified login and replay"])
def test_ac_15_google(browser, again):
    params = start(browser)
    verifier = browser.cookies["oauth_flow"]
    result = browser.get(CALLBACK, params=params)
    assert result.status_code == 303
    assert "secure" in result.headers["set-cookie"].lower()
    assert browser.get("/groups").status_code == 200
    browser.post("/logout")
    browser.cookies.set("oauth_flow", verifier, domain="testserver.local", path=CALLBACK)
    assert browser.get(CALLBACK, params=params).status_code == 401
    assert browser.get("/groups").status_code == 401
    if again:
        assert browser.get(CALLBACK, params=start(browser)).status_code == 303
    with Session(browser.app.state.engine) as db:
        assert list(db.scalars(select(User.email))) == [EMAIL]


@pytest.mark.parametrize("case", ["collision", "replace", "relink"], ids=lambda x: "AC-15 " + x)
def test_ac_15_link(browser, case):
    account = local(browser)
    old = browser.cookies["session"]
    assert browser.get(CALLBACK, params=start(browser)).status_code == 409
    assert browser.post("/auth/google/link", data={"password": secrets.token_hex()}).status_code == 401
    assert browser.get(CALLBACK, params=start(browser, account["password"])).status_code == 303
    with Session(browser.app.state.engine) as db:
        with pytest.raises(students.AuthenticationRequired):
            students.require_user(db, old)
        user_id = students.require_user(db, browser.cookies["session"])
        assert db.get(GoogleIdentity, "one").user_id == user_id
    if case == "replace":
        browser.claims["sub"] = "two"
        assert browser.get(CALLBACK, params=start(browser, account["password"])).status_code == 409
        browser.post("/logout")
        assert browser.get(CALLBACK, params=start(browser)).status_code == 409
        browser.claims["sub"] = "one"
    elif case == "relink":
        assert browser.get(CALLBACK, params=start(browser, account["password"])).status_code == 303
    browser.post("/logout")
    assert browser.get(CALLBACK, params=start(browser)).status_code == 303
    with Session(browser.app.state.engine) as db:
        assert students.require_user(db, browser.cookies["session"]) == user_id
        assert list(db.scalars(select(User.id))) == [user_id]
    browser.post("/logout")
    assert browser.post("/login", data=account).status_code == 303


@pytest.mark.parametrize("case", ["forged", "state", "nonce", "aud", "iss", "exp", "email_verified", "azp",
                                  "denied", "bad", "expired", "missing", "disabled", "conflict"],
                         ids=lambda x: "AC-15 " + x)
def test_ac_15_reject(browser, case, monkeypatch):
    params = start(browser)
    status = 401
    if case == "state":
        params["state"] = "wrong"
    elif case == "denied":
        params["error"] = "access_denied"
    elif case == "bad":
        params["code"] = "bad"
    elif case == "expired":
        monkeypatch.setattr("app.services.google.time.time", lambda: 10**10)
    elif case == "missing":
        browser.cookies.clear()
    elif case == "disabled":
        browser.app.state.google.enabled = False
        assert browser.post("/auth/google").status_code == 503
    elif case == "conflict":
        monkeypatch.setattr("app.repositories.google.bind", lambda *args: False)
        status = 409
    else:
        browser.claims[case] = {"email_verified": False, "exp": 1}.get(case, "wrong")
    assert browser.get(CALLBACK, params=params).status_code == status
    with Session(browser.app.state.engine) as db:
        assert db.scalar(select(User)) is None
    assert "session" not in browser.cookies


@pytest.mark.parametrize("case", ["logout", "other", "revoked", "mismatch", "taken"],
                         ids=lambda x: "AC-15 " + x)
def test_ac_15_wrong_account(browser, case):
    assert browser.post("/auth/google/link", data={"password": "invalid"}).status_code == 401
    if case == "taken":
        browser.claims["email"] = "first@example.org"
        assert browser.get(CALLBACK, params=start(browser)).status_code == 303
        browser.claims["email"] = EMAIL
    account = local(browser)
    params = start(browser, account["password"])
    if case == "logout":
        browser.post("/logout")
    if case == "other":
        local(browser, "other@example.org")
    if case == "revoked":
        with Session(browser.app.state.engine) as db:
            students.sign_out(db, browser.cookies["session"])
    if case == "mismatch":
        browser.claims["email"] = "another@example.org"
    assert browser.get(CALLBACK, params=params).status_code == 401
    with Session(browser.app.state.engine) as db:
        assert (db.scalar(select(GoogleIdentity)) is None) == (case != "taken")


def test_production_settings(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("PUBLIC_BASE_URL", "http://localhost")
    with pytest.raises(RuntimeError):
        create_app()
    for url in ["sqlite://", "postgresql://example.org/db"]:
        with pytest.raises(RuntimeError):
            database_engine(url)
    engine = database_engine("postgresql://example.org/db?sslmode=require")
    assert engine.url.drivername == "postgresql+psycopg"
    engine.dispose()


def test_health_and_origin(tmp_path):
    with TestClient(create_app(f"sqlite:///{tmp_path}/health.db")) as client:
        assert client.get("/health").text == "ok"
        assert client.post("/logout", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403


def test_upgrade_preserves_existing_login(tmp_path):
    from app.models import Base, Course, LoginSession, StudyGroup
    from app.repositories.database import initialize
    from app.repositories.migrations import v001_groups
    from app.schemas import Credentials

    engine = database_engine(f"sqlite:///{tmp_path}/legacy.db")
    Base.metadata.create_all(engine, tables=[
        model.__table__ for model in (User, LoginSession, Course, StudyGroup)
    ])
    v001_groups.upgrade(engine)
    credentials = Credentials(email=EMAIL, password=secrets.token_urlsafe())
    with Session(engine) as db:
        students.register(db, credentials)
        token = students.sign_in(db, credentials)
        user_id = students.require_user(db, token)
    initialize(engine)
    initialize(engine)
    with Session(engine) as db:
        assert students.require_user(db, token) == user_id
        assert db.scalar(select(GoogleIdentity)) is None
        assert len(students.list_groups(db, token)) == 2
    engine.dispose()


@pytest.mark.parametrize("path", ["/account"], ids=["AC-15 connected sign-in methods"])
def test_ac_15_account_page(browser, path):
    assert browser.get(path).status_code == 401
    account = local(browser)
    page = browser.get(path)
    assert EMAIL in page.text and "Link Google account" in page.text
    assert 'action="/auth/google/link"' in page.text
    params = start(browser, account["password"])
    assert browser.get(CALLBACK, params=params).status_code == 303
    linked = browser.get(path)
    assert "Connected" in linked.text and EMAIL in linked.text
    assert 'action="/auth/google/link"' not in linked.text
    assert account["password"] not in linked.text
    browser.post("/logout")
    assert EMAIL not in browser.get(path).text
