"""Application settings, loaded from environment variables and the .env file.

Every configurable value lives here so the rest of the code never reads
os.environ directly. Nothing secret has a default value.
"""

import logging
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ folder, so .env is found no matter where the app is started from.
BACKEND_DIR = Path(__file__).resolve().parents[2]

# APP_ENV values. "staging" and "production" are deployments: the app refuses to
# start there unless the settings are safe (see check_settings). Only "production"
# hides the sample job listings, so a demo deployment uses "staging".
APP_ENVIRONMENTS = ("development", "test", "staging", "production")
DEPLOYED_ENVIRONMENTS = ("staging", "production")

MIN_SECRET_KEY_LENGTH = 32
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
_LOCAL_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SkillBridge API"
    app_env: str = "development"  # one of APP_ENVIRONMENTS
    log_level: str = "INFO"       # one of LOG_LEVELS

    # Comma-separated string, e.g. "http://localhost:5173,http://127.0.0.1:5173"
    cors_origins: str = "http://localhost:5173"

    # Empty means "no database configured yet".
    database_url: str = ""

    # --- Authentication (JWT) ---
    # Signs the access tokens. Must be long and random, and kept only in .env.
    # Empty means "not configured": the auth endpoints then refuse to work.
    secret_key: str = ""
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # --- Resume uploads ---
    # Folder for uploaded resume files. Must NOT be inside frontend/ or any
    # folder a web server publishes. Empty means backend/storage/resumes.
    resume_storage_dir: str = ""
    resume_max_size_mb: int = 5

    # --- Embeddings (PRD FR-MAT-01; model chosen for OD-19) ---
    # Pinned to one Hugging Face commit so every embedding comes from the same weights.
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    embedding_model_revision: str = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
    embedding_dimension: int = 384
    # Where downloaded model weights are kept. Empty means backend/storage/models.
    embedding_cache_dir: str = ""
    embedding_device: str = "cpu"
    # Allow a one-time download of the weights when they are not in the cache yet.
    embedding_allow_download: bool = True
    embedding_batch_size: int = 32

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


def settings_problems(settings: Settings) -> list[str]:
    """Everything wrong with these settings, as messages safe to log (no secret values)."""
    problems: list[str] = []
    if settings.app_env not in APP_ENVIRONMENTS:
        problems.append(f"APP_ENV must be one of {', '.join(APP_ENVIRONMENTS)} (got {settings.app_env!r}).")
    if settings.log_level.upper() not in LOG_LEVELS:
        problems.append(f"LOG_LEVEL must be one of {', '.join(LOG_LEVELS)} (got {settings.log_level!r}).")
    if not settings.is_deployed:
        return problems

    if len(settings.secret_key) < MIN_SECRET_KEY_LENGTH:
        problems.append(f"SECRET_KEY is missing or shorter than {MIN_SECRET_KEY_LENGTH} characters.")
    if not settings.database_url:
        problems.append("DATABASE_URL is not set.")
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
