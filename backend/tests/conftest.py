"""Shared test fixtures.

The tests run only against a separate test database, TEST_DATABASE_URL, whose
name must end in "_test". DATABASE_URL (development or production) is never
used: it is replaced below before the app is imported. Each of these stops the
whole run before any query:
- APP_ENV is staging or production;
- the test database's name does not end in "_test";
- it is the same database as DATABASE_URL;
- once connected, PostgreSQL reports a database whose name does not end in "_test".
Without TEST_DATABASE_URL the database tests are skipped, never run elsewhere.

`db` gives each test a session inside a transaction that is rolled back at the
end. The app's own commits become savepoints, so writes really reach
PostgreSQL (and can be checked with SQL), but nothing is left behind.
"""

import os
from contextlib import contextmanager

import pytest
from sqlalchemy.engine import make_url

from app.core.config import BACKEND_DIR, DEPLOYED_ENVIRONMENTS, TEST_DATABASE_SUFFIX, Settings, get_settings, is_test_database


def _same_database(a: str, b: str) -> bool:
    a, b = make_url(a), make_url(b)
    return (a.host, a.port or 5432, a.database) == (b.host, b.port or 5432, b.database)


def _use_test_database() -> None:
    """Point the app at the test database. Runs before the app is imported."""
    configured = Settings()  # environment and backend/.env, as the app would read them
    for app_env in (os.environ.get("APP_ENV"), configured.app_env):
        if app_env in DEPLOYED_ENVIRONMENTS:
            pytest.exit(f"Refusing to run the tests with APP_ENV={app_env}.", returncode=2)

    test_url = os.environ.get("TEST_DATABASE_URL") or configured.test_database_url
    if test_url:
        if not is_test_database(test_url):
            pytest.exit(f"TEST_DATABASE_URL must name a database ending in {TEST_DATABASE_SUFFIX!r}.", returncode=2)
        if configured.database_url and _same_database(test_url, configured.database_url):
            pytest.exit("TEST_DATABASE_URL is the same database as DATABASE_URL.", returncode=2)

    os.environ["APP_ENV"] = "test"
    os.environ["DATABASE_URL"] = test_url  # empty: no database, so the database tests skip
    get_settings.cache_clear()


_use_test_database()

from alembic import command  # noqa: E402  (after the database switch above)
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.database import DatabaseNotConfiguredError, get_db, get_engine  # noqa: E402
from app.core.rate_limit import limiter  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.resumes import processing  # noqa: E402


@pytest.fixture(autouse=True)
def no_rate_limits(monkeypatch):
    """Tests sign in far more often than people do: limits are off unless a test turns them on."""
    monkeypatch.setattr(get_settings(), "rate_limit_enabled", False)
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture(autouse=True)
def local_resume_storage(monkeypatch):
    """Resume files go to a local folder in tests, whatever .env says. Tests of the
    database backend switch it on themselves."""
    monkeypatch.setattr(get_settings(), "resume_storage_backend", "local")


@pytest.fixture(scope="session")
def test_database():
    """Check which database we are really connected to, then bring it to the latest migration."""
    try:
        with get_engine().connect() as connection:
            name = connection.execute(text("SELECT current_database()")).scalar_one()
    except (DatabaseNotConfiguredError, OperationalError):
        pytest.skip("The test database is not configured (TEST_DATABASE_URL) or not reachable")
    if not name.endswith(TEST_DATABASE_SUFFIX):
        pytest.exit(f"Connected to {name!r}, which is not a test database.", returncode=2)

    # No alembic.ini here: its logging setup would replace the app's loggers.
    config = Config()
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(config, "head")


@pytest.fixture
def db(test_database):
    connection = get_engine().connect()

    transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
        expire_on_commit=False,
    )
    app.dependency_overrides[get_db] = lambda: session
    # The test database normally has no resumes outside a test. Any that are
    # there are left out by the tests that look at whole tables.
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
