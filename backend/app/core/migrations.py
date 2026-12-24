"""Startup check that the database has every migration applied.

Deployments run "alembic upgrade head" before the API starts. If that step was
skipped or failed, the API must not start against an older schema.
"""

from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import BACKEND_DIR, ConfigurationError
from app.core.database import get_engine


def expected_heads() -> set[str]:
    config = Config()
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    return set(ScriptDirectory.from_config(config).get_heads())


def applied_heads() -> set[str]:
    with get_engine().connect() as connection:
        return set(MigrationContext.configure(connection).get_current_heads())


def check_database_schema() -> None:
    """Raise ConfigurationError unless the database is at the latest migration."""
    try:
        applied = applied_heads()
    except SQLAlchemyError as error:
        # The error type only: the message could contain the connection details.
        raise ConfigurationError(f"Cannot reach the database to check migrations ({type(error).__name__}).") from None
    expected = expected_heads()
    if applied != expected:
        found = ", ".join(sorted(applied)) or "none"
        raise ConfigurationError(
            f"The database is not at the latest migration (applied: {found}; expected: "
            f"{', '.join(sorted(expected))}). Run: python -m alembic upgrade head"
        )
