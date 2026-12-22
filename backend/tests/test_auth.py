"""Registration, login and token tests against the real PostgreSQL database."""

from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import text

from app.core.config import get_settings
from app.modules.auth.security import create_access_token

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
ME = "/api/v1/users/me"

PASSWORD = "correct horse battery staple"  # 28 characters, a passphrase
NEW_USER = {"email": "Asha.Rao@Example.com", "password": PASSWORD, "display_name": "Asha Rao"}


def register(client, **overrides):
    return client.post(REGISTER, json={**NEW_USER, **overrides})


def login(client, email="asha.rao@example.com", password=PASSWORD):
    return client.post(LOGIN, data={"username": email, "password": password})


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def row_for(db, email):
    return db.execute(
        text("SELECT id, email, display_name, password_hash, is_active FROM users WHERE email = :e"),
        {"e": email},
    ).mappings().one_or_none()


# ---------- Registration ----------

def test_register_creates_user_in_postgres(client, db):
    response = register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "asha.rao@example.com"  # stored lower-cased
    assert body["display_name"] == "Asha Rao"
    assert body["is_active"] is True
    assert "password" not in body and "password_hash" not in body

    row = row_for(db, "asha.rao@example.com")  # read back with plain SQL
    assert row is not None
    assert str(row["id"]) == body["id"]
    assert row["password_hash"].startswith("$argon2id$")
    assert PASSWORD not in row["password_hash"]


def test_register_duplicate_email_is_rejected(client, db):
    assert register(client).status_code == 201

    response = register(client, email="ASHA.RAO@example.com")  # same email, other case

    assert response.status_code == 409
    assert response.json()["detail"] == "An account with this email already exists."
    count = db.execute(text("SELECT count(*) FROM users WHERE email = 'asha.rao@example.com'")).scalar()
    assert count == 1


def test_register_rejects_short_password_and_names_the_rule(client, db):
    response = register(client, password="short pass")

    assert response.status_code == 422
    assert "at least 15 characters" in response.text
    assert row_for(db, "asha.rao@example.com") is None


def test_register_rejects_invalid_email(client):
    assert register(client, email="not-an-email").status_code == 422


def test_register_rejects_blank_display_name(client):
    assert register(client, display_name="   ").status_code == 422


# ---------- Login ----------

def test_login_returns_jwt_for_the_user(client):
    user_id = register(client).json()["id"]

    response = login(client, email="ASHA.RAO@example.com")  # any letter case works

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == get_settings().access_token_expire_minutes * 60
    claims = jwt.decode(body["access_token"], options={"verify_signature": False})
    assert claims["sub"] == user_id


def test_login_wrong_password_and_unknown_email_look_identical(client):
    register(client)

    wrong_password = login(client, password="this is the wrong password")
    unknown_email = login(client, email="nobody@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json() == {"detail": "Incorrect email or password."}


def test_login_rejected_for_inactive_user(client, db):
    register(client)
    db.execute(text("UPDATE users SET is_active = false WHERE email = 'asha.rao@example.com'"))

    assert login(client).status_code == 401


# ---------- Current user (/users/me) ----------

def test_me_with_valid_token_returns_public_info(client):
    user_id = register(client).json()["id"]
    token = login(client).json()["access_token"]

    response = client.get(ME, headers=auth_header(token))

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == user_id
    assert body["email"] == "asha.rao@example.com"
    assert set(body) == {"id", "email", "display_name", "is_active", "created_at"}


def test_me_without_token_is_rejected(client):
    response = client.get(ME)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_me_with_garbage_token_is_rejected(client):
    response = client.get(ME, headers=auth_header("not.a.real.token"))
    assert response.status_code == 401
    assert response.json() == {"detail": "Could not validate credentials."}


def test_me_with_expired_token_is_rejected(client):
    user_id = register(client).json()["id"]
    settings = get_settings()
    past = datetime.now(UTC) - timedelta(hours=2)
    expired = jwt.encode(
        {"sub": user_id, "type": "access", "iat": past, "exp": past + timedelta(minutes=30)},
        settings.secret_key,
        algorithm=settings.jwt_algorithm,
    )
    assert client.get(ME, headers=auth_header(expired)).status_code == 401


def test_me_with_token_signed_by_another_key_is_rejected(client):
    user_id = register(client).json()["id"]
    now = datetime.now(UTC)
    forged = jwt.encode(
        {"sub": user_id, "type": "access", "iat": now, "exp": now + timedelta(minutes=30)},
        "an-attacker-chosen-secret-key-that-is-long-enough",
        algorithm="HS256",
    )
    assert client.get(ME, headers=auth_header(forged)).status_code == 401


def test_me_with_unsigned_token_is_rejected(client):
    user_id = register(client).json()["id"]
    now = datetime.now(UTC)
    unsigned = jwt.encode(
        {"sub": user_id, "type": "access", "iat": now, "exp": now + timedelta(minutes=30)},
        None,
        algorithm="none",
    )
    assert client.get(ME, headers=auth_header(unsigned)).status_code == 401


def test_me_with_token_for_deleted_user_is_rejected(client, db):
    register(client)
    token = login(client).json()["access_token"]
    db.execute(text("DELETE FROM users WHERE email = 'asha.rao@example.com'"))

    assert client.get(ME, headers=auth_header(token)).status_code == 401


def test_me_with_token_for_deactivated_user_is_rejected(client, db):
    user_id = register(client).json()["id"]
    token, _ = create_access_token(user_id)
    db.execute(text("UPDATE users SET is_active = false WHERE id = :id"), {"id": user_id})

    assert client.get(ME, headers=auth_header(token)).status_code == 401
