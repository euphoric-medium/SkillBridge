"""Shared test fixtures.

`db` gives each test a session on the REAL PostgreSQL database inside a
transaction that is rolled back at the end. The app's own commits become
savepoints, so writes really reach PostgreSQL (and can be checked with SQL),
but nothing is left behind after the test.
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.core.database import DatabaseNotConfiguredError, get_db, get_engine
from app.main import app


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
    try:
        yield session
    finally:
        app.dependency_overrides.pop(get_db, None)
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db):
    return TestClient(app)
