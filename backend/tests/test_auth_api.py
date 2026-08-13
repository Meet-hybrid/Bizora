"""TDD Session A: JWT auth — /auth/signup, /auth/login, /auth/me.

Contract:
- signup: 201 + bearer token; user persisted with a HASHED password;
  409 duplicate email (DB constraint); 422 short password / invalid email;
  email normalized (trimmed + lowercased)
- login: 200 + token; 401 for wrong password AND unknown email (uniform
  message — never reveal which field was wrong)
- me: 200 profile with a valid token; 401 without / with invalid / with
  expired / with a token whose user was deleted
"""
import datetime
import os

import jwt as pyjwt
from fastapi.testclient import TestClient

from application.services.auth import hash_password, verify_password
from db.repositories import UserRepository

from presentation.main import app

SIGNUP = {"email": "founder@bizora.dev", "password": "super-secret-123"}


def _signup(client, **overrides):
    return client.post("/auth/signup", json={**SIGNUP, **overrides})


def _login(client, email=SIGNUP["email"], password=SIGNUP["password"]):
    return client.post("/auth/login", json={"email": email, "password": password})


def _expired_token(user_id: str) -> str:
    now = datetime.datetime.now(datetime.timezone.utc)
    return pyjwt.encode(
        {
            "sub": user_id,
            "iat": now - datetime.timedelta(hours=2),
            "exp": now - datetime.timedelta(hours=1),
        },
        os.getenv("SECRET_KEY"),
        algorithm="HS256",
    )


def _auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


# --- signup ---------------------------------------------------------------


def test_signup_returns_201_with_bearer_token(session):
    response = _signup(TestClient(app))

    assert response.status_code == 201
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]


def test_signup_persists_user_with_hashed_password(session):
    _signup(TestClient(app))

    user = UserRepository(session).get_by_email(SIGNUP["email"])
    assert user is not None
    # Never store plaintext — the stored value must be an Argon2 hash
    assert user.hashed_password != SIGNUP["password"]
    assert verify_password(SIGNUP["password"], user.hashed_password)


def test_signup_duplicate_email_returns_409(session):
    client = TestClient(app)
    assert _signup(client).status_code == 201

    response = _signup(client)

    assert response.status_code == 409


def test_signup_rejects_short_password(session):
    response = _signup(TestClient(app), password="short")

    assert response.status_code == 422


def test_signup_rejects_invalid_email(session):
    response = _signup(TestClient(app), email="not-an-email")

    assert response.status_code == 422


def test_signup_normalizes_email(session):
    """'  Founder@Bizora.dev ' stores as founder@bizora.dev — so a later
    login with the canonical form works and duplicates are impossible."""
    client = TestClient(app)
    assert _signup(client, email="  Founder@Bizora.dev ").status_code == 201

    assert _login(client, email="founder@bizora.dev").status_code == 200

    user = UserRepository(session).get_by_email("founder@bizora.dev")
    assert user is not None


# --- login ----------------------------------------------------------------


def test_login_returns_bearer_token(session):
    client = TestClient(app)
    _signup(client)

    response = _login(client)

    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert data["access_token"]


def test_login_wrong_password_returns_401(session):
    client = TestClient(app)
    _signup(client)

    response = _login(client, password="wrong-password")

    assert response.status_code == 401


def test_login_unknown_email_returns_401_with_same_message(session):
    client = TestClient(app)
    _signup(client)

    wrong_pw = _login(client, password="wrong-password")
    unknown = _login(client, email="ghost@bizora.dev")

    assert wrong_pw.status_code == 401
    assert unknown.status_code == 401
    # Uniform message: don't leak whether the email exists
    assert wrong_pw.json()["detail"] == unknown.json()["detail"]


# --- me -------------------------------------------------------------------


def test_me_returns_profile_for_valid_token(session):
    client = TestClient(app)
    token = _signup(client).json()["access_token"]

    response = client.get("/auth/me", headers=_auth_headers(token))

    assert response.status_code == 200
    data = response.json()
    assert data["email"] == SIGNUP["email"]
    assert set(data.keys()) == {"id", "email", "name", "created_at"}


def test_me_without_token_returns_401(session):
    response = TestClient(app).get("/auth/me")

    assert response.status_code == 401


def test_me_with_invalid_token_returns_401(session):
    response = TestClient(app).get("/auth/me", headers=_auth_headers("not.a.jwt"))

    assert response.status_code == 401


def test_me_with_expired_token_returns_401(session):
    client = TestClient(app)
    token = _signup(client).json()["access_token"]
    # Re-encode the same subject with an exp in the past
    payload = pyjwt.decode(token, os.getenv("SECRET_KEY"), algorithms=["HS256"])
    expired = _expired_token(payload["sub"])

    response = client.get("/auth/me", headers=_auth_headers(expired))

    assert response.status_code == 401


def test_me_with_token_missing_sub_returns_401(session):
    """A validly-signed token WITHOUT a sub claim must be a 401, never a 500."""
    now = datetime.datetime.now(datetime.timezone.utc)
    token = pyjwt.encode(
        {"iat": now, "exp": now + datetime.timedelta(hours=1)},
        os.getenv("SECRET_KEY"),
        algorithm="HS256",
    )

    response = TestClient(app).get("/auth/me", headers=_auth_headers(token))

    assert response.status_code == 401


def test_signup_with_whitespace_name_stores_none(session):
    client = TestClient(app)
    token = _signup(client, name="   ").json()["access_token"]

    data = client.get("/auth/me", headers=_auth_headers(token)).json()

    assert data["name"] is None


def test_me_with_token_of_deleted_user_returns_401(session):
    client = TestClient(app)
    token = _signup(client).json()["access_token"]

    user = UserRepository(session).get_by_email(SIGNUP["email"])
    session.delete(user)
    session.commit()

    response = client.get("/auth/me", headers=_auth_headers(token))

    assert response.status_code == 401


# --- direct service proof (not through HTTP) ------------------------------


def test_password_hash_is_unique_per_user(session):
    """Same password hashes differently each time (Argon2 salts)."""
    h1 = hash_password("same-password")
    h2 = hash_password("same-password")
    assert h1 != h2
    assert verify_password("same-password", h1)
    assert not verify_password("different", h1)
