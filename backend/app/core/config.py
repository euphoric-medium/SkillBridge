"""Application settings, loaded from environment variables and the .env file.

Every configurable value lives here so the rest of the code never reads
os.environ directly. Nothing secret has a default value.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ folder, so .env is found no matter where the app is started from.
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SkillBridge API"
    app_env: str = "development"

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


@lru_cache
def get_settings() -> Settings:
    """Return one shared Settings instance (read once, then cached)."""
    return Settings()
