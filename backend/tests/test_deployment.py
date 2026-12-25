"""Deployment readiness: startup settings checks, logging, interrupted-work recovery, lock file."""

import logging
import uuid
from pathlib import Path

import pytest
from sqlalchemy import select, update

from app import main as app_main
from app import recovery
from app.core import config
from app.core.config import (
    BACKEND_DIR,
    ConfigurationError,
    Settings,
    check_settings,
    settings_problems,
)
from app.core.logging_config import LOG_FORMAT, configure_logging
from app.modules.matching import service as matching_service
from app.modules.matching.models import MatchRun
from app.modules.resumes.models import Resume
from app.modules.users.models import User
from tests.test_matching import catalogue, confirm, fake_model, start, storage_dir, upload  # noqa: F401

# Look like real secrets so a leak would be visible; they are fixed test values.
SECRET = "test-secret-key-that-is-long-enough-0123456789"
DB_PASSWORD = "not-a-real-password-42"
# Outside the repository, like /var/lib/skillbridge/resumes. Never created.
STORAGE_DIR = str(Path(BACKEND_DIR.anchor) / "srv" / "skillbridge-resumes")


@pytest.fixture(autouse=True)
def no_env_file(monkeypatch, tmp_path):
    """The real backend/.env must not make every deployment check fail here."""
    monkeypatch.setattr(config, "ENV_FILE", tmp_path / ".env")
    return tmp_path / ".env"


@pytest.fixture(autouse=True)
def schema_is_current(monkeypatch):
    """create_app checks migrations when deployed; these settings name no real database."""
    monkeypatch.setattr(app_main, "check_database_schema", lambda: None)


def deployed(**overrides) -> Settings:
    """Settings that are safe for a deployment, then changed by `overrides`. Ignores backend/.env."""
    values = {
        "app_env": "staging",
        "secret_key": SECRET,
        "database_url": f"postgresql+psycopg://app:{DB_PASSWORD}@db.internal:5432/skillbridge",
        "cors_origins": "https://skillbridge.example",
        "embedding_allow_download": False,
        "resume_storage_dir": STORAGE_DIR,
        **overrides,
    }
    return Settings(_env_file=None, **values)


# ---------- settings checks ----------

@pytest.mark.parametrize("app_env", ["staging", "production"])
def test_safe_deployment_settings_pass(app_env):
    assert settings_problems(deployed(app_env=app_env)) == []


def test_development_defaults_pass_without_any_secret():
    settings = Settings(_env_file=None, app_env="development", secret_key="", database_url="")
    assert settings_problems(settings) == []
    check_settings(settings)


@pytest.mark.parametrize(("overrides", "expected"), [
    ({"secret_key": ""}, "SECRET_KEY"),
    ({"secret_key": "x" * 31}, "SECRET_KEY"),
    ({"database_url": ""}, "DATABASE_URL"),
    ({"cors_origins": ""}, "CORS_ORIGINS is empty"),
    ({"cors_origins": "*"}, "https:// origin"),
    ({"cors_origins": "http://skillbridge.example"}, "https:// origin"),
    ({"cors_origins": "https://localhost:5173"}, "points at this machine"),
    ({"cors_origins": "https://skillbridge.example,https://127.0.0.1"}, "points at this machine"),
    ({"embedding_allow_download": True}, "EMBEDDING_ALLOW_DOWNLOAD"),
])
def test_unsafe_deployment_settings_are_refused(overrides, expected):
    problems = settings_problems(deployed(**overrides))
    assert len(problems) == 1
    assert expected in problems[0]
    with pytest.raises(ConfigurationError, match=expected):
        check_settings(deployed(**overrides))


@pytest.mark.parametrize("app_env", ["prod", "Production"])
def test_unknown_app_env_is_refused_even_outside_deployments(app_env):
    """A typo must not silently run as a non-production app (and show sample jobs)."""
    with pytest.raises(ConfigurationError, match="APP_ENV must be one of"):
        check_settings(Settings(_env_file=None, app_env=app_env))


def test_a_missing_app_env_is_refused_not_treated_as_development(monkeypatch):
    monkeypatch.delenv("APP_ENV", raising=False)
    assert Settings(_env_file=None).app_env == ""
    with pytest.raises(ConfigurationError, match="APP_ENV is not set"):
        check_settings(Settings(_env_file=None))
    with pytest.raises(ConfigurationError, match="APP_ENV is not set"):
        check_settings(Settings(_env_file=None, app_env=""))


def test_unknown_log_level_is_refused():
    with pytest.raises(ConfigurationError, match="LOG_LEVEL"):
        check_settings(Settings(_env_file=None, log_level="LOUD"))
    check_settings(Settings(_env_file=None, log_level="warning"))  # case doesn't matter


def test_error_lists_every_problem_and_never_a_secret():
    settings = deployed(secret_key="short-" + DB_PASSWORD, cors_origins="*", embedding_allow_download=True)
    with pytest.raises(ConfigurationError) as error:
        check_settings(settings)
    message = str(error.value)
    assert message.count("\n- ") == 3
    assert DB_PASSWORD not in message
    assert "short-" not in message


def test_the_app_refuses_to_start_with_unsafe_settings(monkeypatch):
    monkeypatch.setattr(app_main, "get_settings", lambda: deployed(secret_key=""))
    with pytest.raises(ConfigurationError, match="SECRET_KEY"):
        app_main.create_app()


def test_the_app_starts_with_safe_deployment_settings(monkeypatch):
    monkeypatch.setattr(app_main, "get_settings", lambda: deployed())
    assert app_main.create_app().title == "SkillBridge API"


# ---------- logging ----------

@pytest.fixture
def app_logger():
    logger = logging.getLogger("app")
    handlers, level = list(logger.handlers), logger.level
    yield logger
    logger.handlers[:] = handlers
    logger.setLevel(level)


def test_logging_sends_app_info_lines_once_with_timestamps(app_logger):
    app_logger.handlers.clear()
    configure_logging(deployed(log_level="INFO"))
    configure_logging(deployed(log_level="INFO"))  # create_app may run more than once
    assert len(app_logger.handlers) == 1
    assert app_logger.handlers[0].formatter._fmt == LOG_FORMAT
    assert "%(asctime)s" in LOG_FORMAT
    assert logging.getLogger("app.modules.matching.service").isEnabledFor(logging.INFO)


def test_log_level_setting_is_applied(app_logger):
    configure_logging(deployed(log_level="warning"))
    assert not logging.getLogger("app.modules.matching.service").isEnabledFor(logging.INFO)
    assert logging.getLogger("app.modules.matching.service").isEnabledFor(logging.WARNING)


# ---------- recovery of interrupted work ----------

def test_recovery_fails_only_unfinished_work(db, client, make_user, catalogue):  # noqa: F811
    catalogue("Backend Developer", required=("Python",))
    owner = make_user("recovery.owner@example.com")
    user = db.scalar(select(User).where(User.email == "recovery.owner@example.com"))

    done = upload(client, owner)
    confirm(client, owner, done)
    completed_run = start(client, owner, done).json()["id"]
    pending_run = matching_service.create_run(db, user, uuid.UUID(done)).id
    processing_run = matching_service.create_run(db, user, uuid.UUID(done)).id
    db.execute(update(MatchRun).where(MatchRun.id == processing_run).values(status="processing"))

    cut_off = {}
    for status in ("uploaded", "processing"):
        resume_id = uuid.UUID(upload(client, owner))
        db.execute(update(Resume).where(Resume.id == resume_id).values(status=status))
        cut_off[status] = resume_id
    db.flush()

    resumes, runs = recovery.recover_interrupted_work(db)
    assert resumes >= 2 and runs >= 2  # the dev database may hold other unfinished rows (rolled back)

    for resume_id in cut_off.values():
        body = client.get(f"/api/v1/resumes/{resume_id}", headers=owner).json()
        assert body["status"] == "failed"
        assert body["failure_code"] == "processing_interrupted"
        assert "server restart" in body["failure_message"]
    assert client.get(f"/api/v1/resumes/{done}", headers=owner).json()["status"] == "extracted"

    for run_id in (pending_run, processing_run):
        body = client.get(f"/api/v1/matches/{run_id}", headers=owner).json()
        assert body["status"] == "failed"
        assert body["failure_message"] == recovery.RUN_INTERRUPTED_MESSAGE
        assert body["completed_at"] is not None
        assert body["results"]["items"] == []
    finished = client.get(f"/api/v1/matches/{completed_run}", headers=owner).json()
    assert finished["status"] == "completed" and len(finished["results"]["items"]) == 1

    assert recovery.recover_interrupted_work(db) == (0, 0)  # safe to run again


# ---------- dependency lock ----------

def _pins(path: Path) -> dict[str, str]:
    pins = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith(("#", "--")):
            name, _, rest = line.partition("==")
            pins.setdefault(name.strip().lower().replace("_", "-"), rest.split(";")[0].strip())
    return pins


def test_lock_file_agrees_with_requirements_txt():
    """requirements.txt pins the direct dependencies; the lock must carry the same versions."""
    locked = _pins(BACKEND_DIR / "requirements.lock")
    for line in (BACKEND_DIR / "requirements.txt").read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        name, _, version = line.partition("==")
        name = name.split("[")[0].strip().lower().replace("_", "-")
        assert locked.get(name) == version.strip(), f"{name}: regenerate requirements.lock"


def test_lock_file_has_no_pytorch():
    """The model runs on ONNX Runtime: PyTorch and its CUDA packages would only add memory and disk."""
    text = (BACKEND_DIR / "requirements.lock").read_text(encoding="utf-8")
    pinned = {line.split("==")[0] for line in text.splitlines() if "==" in line}
    assert not pinned & {"torch", "sentence-transformers", "transformers"}
    assert "--extra-index-url" not in text
    assert "nvidia" not in text and "triton" not in text
    assert (BACKEND_DIR / ".python-version").read_text(encoding="utf-8").strip() == "3.14"
