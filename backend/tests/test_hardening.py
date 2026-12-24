"""Production hardening: stricter settings checks, test database isolation,
the migration check at startup and the request body size limit."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import main as app_main
from app.core import config
from app.core.config import BACKEND_DIR, ConfigurationError, Settings, check_settings, settings_problems
from app.core.database import get_engine
from app.core.limits import MULTIPART_OVERHEAD_BYTES
from app.core.migrations import applied_heads, check_database_schema, expected_heads
from tests.test_deployment import STORAGE_DIR, deployed, no_env_file, schema_is_current  # noqa: F401

DEV_URL = "postgresql+psycopg://app:pw@localhost:5432/skillbridge_db"
TEST_URL = "postgresql+psycopg://app:pw@localhost:5432/skillbridge_test"


# ---------- settings checked in every environment ----------

@pytest.mark.parametrize("algorithm", ["none", "RS256", "hs256", ""])
def test_only_hmac_jwt_algorithms_are_accepted(algorithm):
    with pytest.raises(ConfigurationError, match="JWT_ALGORITHM"):
        check_settings(Settings(_env_file=None, app_env="development", jwt_algorithm=algorithm))


@pytest.mark.parametrize("minutes", [0, -5, 24 * 60 + 1])
def test_token_lifetime_must_be_sensible(minutes):
    with pytest.raises(ConfigurationError, match="ACCESS_TOKEN_EXPIRE_MINUTES"):
        check_settings(Settings(_env_file=None, app_env="development", access_token_expire_minutes=minutes))


def test_an_unreadable_database_url_is_refused():
    with pytest.raises(ConfigurationError, match="not a valid database URL"):
        check_settings(Settings(_env_file=None, app_env="development", database_url="not a url"))


# ---------- test and deployed databases never mix ----------

def test_the_test_environment_refuses_a_database_not_named_test():
    with pytest.raises(ConfigurationError, match="APP_ENV=test needs a database"):
        check_settings(Settings(_env_file=None, app_env="test", database_url=DEV_URL))
    check_settings(Settings(_env_file=None, app_env="test", database_url=TEST_URL))


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_a_deployment_refuses_a_test_database(app_env):
    problems = settings_problems(deployed(app_env=app_env, database_url=TEST_URL))
    assert problems == ["DATABASE_URL points at a test database (name ends in '_test')."]


def test_the_suite_itself_runs_on_the_test_database(test_database):
    settings = config.get_settings()
    assert settings.app_env == "test"
    assert config.is_test_database(settings.database_url)
    with get_engine().connect() as connection:
        assert connection.execute(text("SELECT current_database()")).scalar_one().endswith("_test")


def _run_pytest_with(env_overrides: dict) -> subprocess.CompletedProcess:
    """Start a separate pytest run (collect only) with these environment variables."""
    # No test is collected when conftest stops the run.
    env = {**os.environ, **env_overrides}
    return subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider", "tests/test_health.py"],
        cwd=BACKEND_DIR, env=env, capture_output=True, text=True, timeout=120,
    )


@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_pytest_refuses_to_start_in_a_deployment(app_env):
    result = _run_pytest_with({"APP_ENV": app_env})
    assert result.returncode != 0  # stopped while loading conftest, before any test
    assert f"Refusing to run the tests with APP_ENV={app_env}" in result.stdout + result.stderr


def test_pytest_refuses_a_test_url_not_named_test():
    result = _run_pytest_with({"TEST_DATABASE_URL": DEV_URL})
    assert result.returncode != 0  # stopped while loading conftest, before any test
    assert "must name a database ending in '_test'" in result.stdout + result.stderr


def test_pytest_refuses_a_test_url_equal_to_database_url():
    result = _run_pytest_with({"TEST_DATABASE_URL": TEST_URL, "DATABASE_URL": TEST_URL})
    assert result.returncode != 0  # stopped while loading conftest, before any test
    assert "same database as DATABASE_URL" in result.stdout + result.stderr


def test_pytest_never_falls_back_to_database_url():
    """No test database configured: the app gets no database at all, not DATABASE_URL."""
    probe = (
        "import os; print('DB=' + os.environ['DATABASE_URL'] + ';ENV=' + os.environ['APP_ENV'])"
    )
    conftest_dir = BACKEND_DIR / "tests"
    env = {**os.environ, "TEST_DATABASE_URL": "", "DATABASE_URL": DEV_URL}
    # Runs the same switch conftest runs, in a fresh interpreter, without the real .env.
    code = (
        "import pytest, sys; sys.path[:0] = [r'%s', r'%s'];"
        "from app.core import config; config.Settings.model_config['env_file'] = None;"
        "import conftest; %s" % (BACKEND_DIR, conftest_dir, probe)
    )
    result = subprocess.run([sys.executable, "-c", code], cwd=BACKEND_DIR, env=env,
                            capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
    assert "DB=;ENV=test" in result.stdout


# ---------- deployment-only checks ----------

def test_a_deployment_refuses_a_dot_env_file(no_env_file):  # noqa: F811
    no_env_file.write_text("SECRET_KEY=whatever\n", encoding="utf-8")
    problems = settings_problems(deployed())
    assert len(problems) == 1 and ".env exists" in problems[0]
    assert settings_problems(Settings(_env_file=None, app_env="development")) == []


@pytest.mark.parametrize(("folder", "expected"), [
    ("", "RESUME_STORAGE_DIR is not set"),
    ("storage/resumes", "must be an absolute path"),
    (str(BACKEND_DIR / "storage" / "resumes"), "inside the code folder"),
    (str(BACKEND_DIR.parent / "frontend" / "dist" / "resumes"), "inside the code folder"),
])
def test_a_deployment_needs_private_resume_storage_outside_the_code(folder, expected):
    problems = settings_problems(deployed(resume_storage_dir=folder))
    assert len(problems) == 1 and expected in problems[0]


@pytest.mark.skipif(os.name != "posix", reason="file permissions are checked on Linux only")
def test_a_deployment_refuses_resume_storage_others_can_read(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "REPO_DIR", tmp_path / "repo")
    folder = tmp_path / "resumes"
    folder.mkdir(mode=0o755)
    folder.chmod(0o755)
    assert "chmod 700" in settings_problems(deployed(resume_storage_dir=str(folder)))[0]
    folder.chmod(0o700)
    assert settings_problems(deployed(resume_storage_dir=str(folder))) == []


def test_api_docs_are_off_when_deployed_and_on_in_development(monkeypatch):
    monkeypatch.setattr(app_main, "get_settings", lambda: deployed())
    deployed_client = TestClient(app_main.create_app())
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert deployed_client.get(path).status_code == 404
    assert deployed_client.get("/health").status_code == 200

    monkeypatch.setattr(app_main, "get_settings", lambda: Settings(_env_file=None, app_env="development"))
    assert TestClient(app_main.create_app()).get("/openapi.json").status_code == 200


# ---------- migrations ----------

def test_a_deployment_refuses_to_start_on_an_old_schema(monkeypatch):
    def outdated():
        raise ConfigurationError("The database is not at the latest migration")

    monkeypatch.setattr(app_main, "check_database_schema", outdated)
    monkeypatch.setattr(app_main, "get_settings", lambda: deployed())
    with pytest.raises(ConfigurationError, match="latest migration"):
        app_main.create_app()
    # Development and tests don't check (the database may not exist yet).
    monkeypatch.setattr(app_main, "get_settings", lambda: Settings(_env_file=None, app_env="development"))
    app_main.create_app()


def test_the_test_database_is_at_the_latest_migration(test_database):
    assert applied_heads() == expected_heads()
    check_database_schema()


def test_the_schema_check_names_the_fix(monkeypatch):
    from app.core import migrations

    monkeypatch.setattr(migrations, "applied_heads", lambda: {"0123abcd"})
    with pytest.raises(ConfigurationError, match="alembic upgrade head"):
        migrations.check_database_schema()
    monkeypatch.setattr(migrations, "applied_heads", lambda: set())
    with pytest.raises(ConfigurationError, match="applied: none"):
        migrations.check_database_schema()


# ---------- request body size limit ----------

LIMIT = config.get_settings().resume_max_size_bytes + MULTIPART_OVERHEAD_BYTES


@pytest.fixture
def raw_client():
    """No database needed: an oversized body is refused before any route runs."""
    return TestClient(app_main.app)


def test_a_declared_oversized_body_is_refused_before_it_is_read(raw_client):
    response = raw_client.post(
        "/api/v1/resumes",
        content=b"x" * (LIMIT + 1),
        headers={"Content-Type": "application/octet-stream", "Origin": "http://localhost:5173"},
    )
    assert response.status_code == 413
    limit_mb = config.get_settings().resume_max_size_mb
    assert response.json()["detail"] == f"The file is larger than the {limit_mb} MB limit."
    # The browser can read the answer: the 413 still has CORS headers.
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_an_oversized_body_without_a_length_is_cut_off(raw_client):
    def chunks():
        for _ in range(LIMIT // 65536 + 2):
            yield b"x" * 65536

    response = raw_client.post("/api/v1/resumes", content=chunks(),
                               headers={"Content-Type": "multipart/form-data; boundary=zzz"})
    assert response.status_code == 413


def test_bodies_up_to_the_limit_reach_the_app(raw_client):
    # /health only answers GET, so 405 shows the body got past the limit. No database needed.
    for size in (1000, LIMIT):
        assert raw_client.post("/health", content=b"x" * size).status_code == 405
