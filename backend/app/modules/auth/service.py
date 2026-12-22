"""Auth business logic: creating accounts and checking credentials."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.auth.schemas import RegisterRequest
from app.modules.auth.security import (
    hash_password,
    password_needs_rehash,
    spend_verification_time,
    verify_password,
)
from app.modules.users.models import User

EMAIL_UNIQUE_INDEX = "ix_users_email"


class EmailAlreadyRegisteredError(Exception):
    pass


def register_user(db: Session, data: RegisterRequest) -> User:
    if db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise EmailAlreadyRegisteredError

    user = User(
        email=data.email,
        display_name=data.display_name,
        password_hash=hash_password(data.password),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        # Two sign-ups with the same email at the same moment: the unique index
        # in PostgreSQL is the final guard, so turn its error into the same 409.
        db.rollback()
        if getattr(error.orig.diag, "constraint_name", None) == EMAIL_UNIQUE_INDEX:
            raise EmailAlreadyRegisteredError from error
        raise
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    """Return the user if the email and password are right, otherwise None.

    Callers must give the same response for every None, so nobody can tell
    whether the email or the password was wrong (PRD FR-AUTH-06).
    """
    user = db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        spend_verification_time(password)
        return None
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None

    if password_needs_rehash(user.password_hash):
        # Hash settings were strengthened since this password was saved.
        user.password_hash = hash_password(password)
        db.commit()
    return user
