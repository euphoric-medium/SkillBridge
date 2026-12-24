"""Shared test fixtures.

`db` gives each test a session on the REAL PostgreSQL database inside a
transaction that is rolled back at the end. The app's own commits become
savepoints, so writes really reach PostgreSQL (and can be checked with SQL),
but nothing is left behind after the test.
"""

from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.database import DatabaseNotConfiguredError, get_db, get_engine
from app.main import app
from app.modules.resumes import processing


@pytest.fixture
def db():
    try:
        connection = get_engine().connect()
    except (DatabaseNotConfiguredError, OperationalError):
        pytest.skip("PostgreSQL is not configured or not reachable")

    transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
        expire_on_commit=False,
    )
    app.dependency_overrides[get_db] = lambda: session
    # The tests share the development database, which may already hold real
    # resumes. Tests that look at whole tables leave these out.
    session.info["existing_resume_ids"] = set(session.execute(text("SELECT id FROM resumes")).scalars())

    # Background resume processing normally opens its own session; in tests it
    # must use this one, or it couldn't see the not-yet-committed test data.
    @contextmanager
    def test_session_scope():
        yield session

    original_scope = processing.session_scope
    processing.session_scope = test_session_scope
    try:
        yield session
    finally:
        processing.session_scope = original_scope
        app.dependency_overrides.pop(get_db, None)
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db):
    return TestClient(app)


@pytest.fixture
def make_user(client):
    """Register and log in a user; returns that user's Authorization header."""
    created = []

    def _make(email: str, password: str = "a long test passphrase 123") -> dict:
        response = client.post(
            "/api/v1/auth/register",
            json={"email": email, "password": password, "display_name": email.split("@")[0]},
        )
        assert response.status_code == 201, response.text
        login = client.post("/api/v1/auth/login", data={"username": email, "password": password})
        created.append(email)
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    return _make
