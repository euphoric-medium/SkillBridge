"""Application settings, loaded from environment variables and the .env file.

Every configurable value lives here so the rest of the code never reads
os.environ directly. Nothing secret has a default value.
"""

import logging
import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

# backend/ folder, so .env is found no matter where the app is started from.
BACKEND_DIR = Path(__file__).resolve().parents[2]
# The repository (backend/, frontend/, docs/). Resumes must be stored outside it.
REPO_DIR = BACKEND_DIR.parent
# Read in development and tests only. A deployment refuses to start if it exists.
ENV_FILE = BACKEND_DIR / ".env"

# APP_ENV values. "staging" and "production" are deployments: the app refuses to
# start there unless the settings are safe (see check_settings). Only "production"
# hides the sample job listings, so a demo deployment uses "staging".
APP_ENVIRONMENTS = ("development", "test", "staging", "production")
DEPLOYED_ENVIRONMENTS = ("staging", "production")

MIN_SECRET_KEY_LENGTH = 32
JWT_ALGORITHMS = ("HS256", "HS384", "HS512")
MAX_TOKEN_MINUTES = 24 * 60
# Test databases are recognised by name: tests use only these, deployments never.
TEST_DATABASE_SUFFIX = "_test"
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}
# Where resume files are kept (app/modules/resumes/storage.py).
STORAGE_BACKENDS = ("local", "database")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SkillBridge API"
    # One of APP_ENVIRONMENTS. No default: a missing APP_ENV must never mean
    # "development", which skips every deployment check.
    app_env: str = ""
    log_level: str = "INFO"       # one of LOG_LEVELS

    # Comma-separated string, e.g. "http://localhost:5173,http://127.0.0.1:5173"
    cors_origins: str = "http://localhost:5173"

    # Empty means "no database configured yet".
    database_url: str = ""
    # Used only by the test suite (tests/conftest.py), never by the app.
    test_database_url: str = ""

    # --- Authentication (JWT) ---
    # Signs the access tokens. Must be long and random, and kept only in .env.
    # Empty means "not configured": the auth endpoints then refuse to work.
    secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # --- Resume uploads ---
    # "local" keeps the files in RESUME_STORAGE_DIR; "database" in the resume_files table.
    resume_storage_backend: str = "local"
    # Folder for uploaded resume files ("local" only). Must NOT be inside frontend/ or
    # any folder a web server publishes. Empty means backend/storage/resumes.
    resume_storage_dir: str = ""
    resume_max_size_mb: int = 5

    # --- Embeddings (PRD FR-MAT-01; model chosen for OD-19) ---
    # Pinned to one Hugging Face commit so every embedding comes from the same weights.
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_model_revision: str = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
    embedding_dimension: int = 384
    # Where downloaded model weights are kept. Empty means backend/storage/models.
    embedding_cache_dir: str = ""
    # CPU threads for the model. 0 lets ONNX Runtime choose; 1 suits a small shared server.
    embedding_threads: int = Field(default=0, ge=0)
    # Allow a one-time download of the weights when they are not in the cache yet.
    embedding_allow_download: bool = True
    # Texts per model call. Small batches use less memory and, on CPU, are no slower.
    embedding_batch_size: int = Field(default=8, ge=1)

    # --- Password hashing (app/modules/auth/security.py) ---
    # Each Argon2 hash or check takes about 64 MB for a moment, so only this many run at
    # once. Others wait up to PASSWORD_HASH_WAIT_SECONDS for a turn, then get a 503.
    password_hash_concurrency: int = Field(default=2, ge=1, le=16)
    password_hash_wait_seconds: float = Field(default=10, gt=0, le=60)

    # --- Rate limits (app/core/rate_limit.py) ---
    rate_limit_enabled: bool = True
    # Proxies in front of the app that append to X-Forwarded-For: 1 behind one
    # proxy (nginx, Render). 0 ignores the header and uses the connection's address.
    trusted_proxy_hops: int = Field(default=0, ge=0, le=5)
    # A header that the edge in front of the app always sets to the client's address and
    # overwrites if a client sends it, e.g. CF-Connecting-IP behind Cloudflare (Render).
    # Used instead of X-Forwarded-For when present. Empty: not used.
    client_ip_header: str = Field(default="", pattern=r"^[A-Za-z0-9-]*$")
    # Sign-in and registration, per client address: `burst` at once, then `per_minute`.
    rate_limit_auth_per_minute: int = Field(default=10, ge=1)
    rate_limit_auth_burst: int = Field(default=6, ge=1)
    # Resume uploads and matching runs, per signed-in user.
    rate_limit_heavy_per_minute: int = Field(default=6, ge=1)
    rate_limit_heavy_burst: int = Field(default=4, ge=1)

    @property
    def embedding_cache_path(self) -> Path:
        if self.embedding_cache_dir:
            return Path(self.embedding_cache_dir).resolve()
        return BACKEND_DIR / "storage" / "models"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resume_storage_path(self) -> Path:
        if self.resume_storage_dir:
            return Path(self.resume_storage_dir).resolve()
        return BACKEND_DIR / "storage" / "resumes"

    @property
    def resume_max_size_bytes(self) -> int:
        return self.resume_max_size_mb * 1024 * 1024


    @property
    def is_deployed(self) -> bool:
        return self.app_env in DEPLOYED_ENVIRONMENTS


class ConfigurationError(Exception):
    """The settings are unsafe or invalid. The message never contains a secret value."""


def database_name(url: str) -> str | None:
    """The database name in a connection URL, or None if the URL can't be read."""
    try:
        return make_url(url).database
    except ArgumentError:
        return None


def is_test_database(url: str) -> bool:
    name = database_name(url)
    return bool(name) and name.endswith(TEST_DATABASE_SUFFIX)


def _is_inside(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def _storage_problems(settings: Settings) -> list[str]:
    if not settings.resume_storage_dir:
        return ["RESUME_STORAGE_DIR is not set: give an absolute path outside the code folder."]
    folder = Path(settings.resume_storage_dir)
    if not folder.is_absolute():
        return ["RESUME_STORAGE_DIR must be an absolute path."]
    folder = folder.resolve()
    if _is_inside(folder, REPO_DIR.resolve()):
        return ["RESUME_STORAGE_DIR is inside the code folder: resumes must be stored outside it."]
    # On Linux the folder must be private to the app's user (chmod 700).
    if os.name == "posix" and folder.is_dir() and folder.stat().st_mode & 0o077:
        return ["RESUME_STORAGE_DIR can be read by other users: run chmod 700 on it."]
    return []


def settings_problems(settings: Settings) -> list[str]:
    """Everything wrong with these settings, as messages safe to log (no secret values)."""
    problems: list[str] = []
    if not settings.app_env:
        problems.append(f"APP_ENV is not set: set it to one of {', '.join(APP_ENVIRONMENTS)}.")
    elif settings.app_env not in APP_ENVIRONMENTS:
        problems.append(f"APP_ENV must be one of {', '.join(APP_ENVIRONMENTS)} (got {settings.app_env!r}).")
    if settings.log_level.upper() not in LOG_LEVELS:
        problems.append(f"LOG_LEVEL must be one of {', '.join(LOG_LEVELS)} (got {settings.log_level!r}).")
    if settings.jwt_algorithm not in JWT_ALGORITHMS:
        problems.append(f"JWT_ALGORITHM must be one of {', '.join(JWT_ALGORITHMS)} (got {settings.jwt_algorithm!r}).")
    if not 1 <= settings.access_token_expire_minutes <= MAX_TOKEN_MINUTES:
        problems.append(f"ACCESS_TOKEN_EXPIRE_MINUTES must be between 1 and {MAX_TOKEN_MINUTES}.")
    if settings.database_url and database_name(settings.database_url) is None:
        problems.append("DATABASE_URL is not a valid database URL.")
    if settings.app_env == "test" and settings.database_url and not is_test_database(settings.database_url):
        problems.append(f"APP_ENV=test needs a database whose name ends in {TEST_DATABASE_SUFFIX!r}.")
    if settings.resume_storage_backend not in STORAGE_BACKENDS:
        problems.append(f"RESUME_STORAGE_BACKEND must be one of {', '.join(STORAGE_BACKENDS)} "
                        f"(got {settings.resume_storage_backend!r}).")
    if not settings.is_deployed:
        return problems

    if ENV_FILE.exists():
        problems.append(f"{ENV_FILE.name} exists in the backend folder: deployments take settings "
                        "from the environment only. Remove the file.")

    if len(settings.secret_key) < MIN_SECRET_KEY_LENGTH:
        problems.append(f"SECRET_KEY is missing or shorter than {MIN_SECRET_KEY_LENGTH} characters.")
    if not settings.database_url:
        problems.append("DATABASE_URL is not set.")
    elif is_test_database(settings.database_url):
        problems.append(f"DATABASE_URL points at a test database (name ends in {TEST_DATABASE_SUFFIX!r}).")
    if settings.resume_storage_backend == "local":
        problems.extend(_storage_problems(settings))
    origins = settings.cors_origin_list
    if not origins:
        problems.append("CORS_ORIGINS is empty: list the frontend's https:// origin.")
    for origin in origins:
        parts = urlsplit(origin)
        if origin == "*" or parts.scheme != "https" or not parts.hostname:
            problems.append(f"CORS_ORIGINS entry {origin!r} must be an https:// origin, not a wildcard.")
        elif parts.hostname in _LOCAL_HOSTS:
            problems.append(f"CORS_ORIGINS entry {origin!r} points at this machine, not the deployed frontend.")
    if settings.embedding_allow_download:
        problems.append(
            "EMBEDDING_ALLOW_DOWNLOAD must be false: download the model once during deployment "
            "(python -m app.modules.ai.embeddings.download)."
        )
    return problems


def check_settings(settings: Settings) -> None:
    """Refuse to start with invalid settings, or, when deployed, unsafe ones."""
    problems = settings_problems(settings)
    if problems:
        raise ConfigurationError(
            f"Invalid configuration for APP_ENV={settings.app_env!r}:\n- " + "\n- ".join(problems)
        )


def log_level_number(settings: Settings) -> int:
    return logging.getLevelNamesMapping()[settings.log_level.upper()]


@lru_cache
def get_settings() -> Settings:
    """Return one shared Settings instance (read once, then cached)."""
    return Settings()
