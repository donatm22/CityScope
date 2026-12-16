from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient

from cityscope import create_user
from cityscope.business.auth.passwords import password_hasher
from cityscope.data.auth import UsernameTakenError, UserRepository
from cityscope.data.database import Database
from cityscope.main import create_app

SECRET = "test-signing-key-for-cityscope-authentication"
PASSWORD = "a long test password"


@pytest.fixture
def auth_app(tmp_path):
    database = Database(tmp_path / "auth.db")
    users = UserRepository(database.connect)
    with TestClient(create_app(database, auth_secret=SECRET)) as client:
        user = users.add("Analyst", password_hasher.hash(PASSWORD))
        yield client, user, users


def test_login_and_bearer_authentication(auth_app):
    client, user, _ = auth_app
    response = client.post(
        "/api/auth/login", json={"username": "  analyst  ", "password": PASSWORD}
    )
    assert response.status_code == 200
    assert response.headers["Cache-Control"] == "no-store"
    result = response.json()
    assert result["token_type"] == "bearer"
    assert set(result) == {"access_token", "token_type"}

    identity = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {result['access_token']}"}
    )
    assert identity.status_code == 200
    assert identity.json() == {"id": user.id, "username": "Analyst"}


@pytest.mark.parametrize("username", ["Analyst", "unknown"])
def test_wrong_credentials_return_the_same_error(auth_app, username):
    client, _, _ = auth_app
    response = client.post(
        "/api/auth/login", json={"username": username, "password": "incorrect"}
    )
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json() == {"detail": "Invalid username or password"}


@pytest.mark.parametrize(
    "changes",
    [
        {"exp": 0},
        {"aud": "other-api"},
        {"iss": "other-issuer"},
        {"sub": "deleted-user"},
        {"exp": None},
    ],
)
def test_rejects_tokens_with_invalid_claims(auth_app, changes):
    client, user, _ = auth_app
    now = datetime.now(timezone.utc)
    claims = {
        "sub": user.id,
        "iss": "cityscope",
        "aud": "cityscope-api",
        "iat": now,
        "exp": now + timedelta(minutes=30),
    }
    for key, value in changes.items():
        if value is None:
            del claims[key]
        else:
            claims[key] = value
    token = jwt.encode(claims, SECRET, algorithm="HS256")

    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


def test_rejects_tokens_signed_by_a_different_key(auth_app):
    client, user, _ = auth_app
    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": user.id,
            "iss": "cityscope",
            "aud": "cityscope-api",
            "iat": now,
            "exp": now + timedelta(minutes=30),
        },
        "a separate signing key just for this test",
        algorithm="HS256",
    )
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).status_code == 401


@pytest.mark.parametrize("authorization", [None, "Basic example", "Bearer broken.token"])
def test_rejects_missing_or_malformed_bearer_credentials(auth_app, authorization):
    client, _, _ = auth_app
    headers = {"Authorization": authorization} if authorization else {}
    response = client.get("/api/auth/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_login_validation_does_not_echo_passwords(auth_app):
    client, _, _ = auth_app
    response = client.post("/api/auth/login", json={"password": PASSWORD})
    assert response.status_code == 422
    assert response.json() == {"detail": "Invalid login request"}


def test_login_without_a_signing_key_fails_closed(tmp_path):
    with TestClient(create_app(Database(tmp_path / "disabled.db"))) as client:
        response = client.post("/api/auth/login", json={"username": "Analyst", "password": PASSWORD})
        assert response.status_code == 503
        assert client.get("/health").status_code == 200


def test_cli_provisions_a_unique_account_with_a_password_hash(tmp_path, monkeypatch):
    path = tmp_path / "provisioning.db"
    monkeypatch.setenv("CITYSCOPE_DB", str(path))
    monkeypatch.setattr("sys.argv", ["create_user", "Analyst"])
    monkeypatch.setattr(create_user, "getpass", lambda _: PASSWORD)

    create_user.main()

    users = UserRepository(Database(path).connect)
    user = users.find_by_username("analyst")
    assert user is not None
    assert user.password_hash.startswith("$argon2id$")
    assert password_hasher.verify(PASSWORD, user.password_hash)
    with pytest.raises(UsernameTakenError):
        users.add(" ANALYST ", user.password_hash)
