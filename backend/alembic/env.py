"""Alembic migration environment.

The database URL comes from app settings (backend/.env), never from alembic.ini,
so credentials stay out of version control. app.models imports every model,
which registers its table on Base.metadata so autogenerate can see it.
"""

from logging.config import fileConfig

from alembic import context

import app.models  # noqa: F401  (registers all tables)
from app.core.database import Base, get_engine

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Generate SQL without connecting (alembic upgrade head --sql).

    Only the database type is needed here, so no credentials are used.
    """
    context.configure(
        dialect_name="postgresql",
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Connect to the database and apply migrations."""
    with get_engine().connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,  # also detect column type changes in autogenerate
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
