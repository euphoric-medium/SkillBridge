"""The User table: one row per SkillBridge account.

Registration (app/modules/auth) creates rows here. Emails are stored
lower-cased, so "A@x.com" and "a@x.com" are the same account.
"""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    # Random UUID instead of 1, 2, 3...: IDs can't be guessed or counted.
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)

    # 320 = the maximum length of an email address. unique + index creates one
    # unique index, so lookups by email are fast and duplicates are rejected.
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)

    # Name shown in the app (PRD FR-AUTH-01). Set at registration.
    display_name: Mapped[str] = mapped_column(String(100))

    # Only ever an Argon2 hash, never the plain password.
    password_hash: Mapped[str] = mapped_column(String(255))

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=true())

    # Set by PostgreSQL itself, in UTC-aware timestamps.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    # onupdate refreshes this whenever the row is changed through SQLAlchemy.
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:  # no email or hash in logs
        return f"<User id={self.id}>"
