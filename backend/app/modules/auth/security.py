"""Low-level security helpers: password hashing (Argon2) and JWT tokens.

Nothing here touches the database or HTTP; that keeps it easy to test and reuse.
"""

from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import get_settings

# argon2-cffi's defaults follow the RFC 9106 recommended (Argon2id) profile.
_hasher = PasswordHasher()

MIN_SECRET_KEY_LENGTH = 32


# ---------- Passwords ----------

def hash_password(password: str) -> str:
    """Return an Argon2id hash. A random salt is generated and stored inside it."""
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    """True if the hash was made with older/weaker settings than the current ones."""
    return _hasher.check_needs_rehash(password_hash)


@lru_cache
def _dummy_hash() -> str:
    return _hasher.hash("not-a-real-password-used-only-for-timing")


def spend_verification_time(password: str) -> None:
    """Do a real Argon2 check against a dummy hash.

    Used when the email doesn't exist, so a failed login takes about as long
    either way and response timing doesn't reveal which emails are registered.
    """
    verify_password(password, _dummy_hash())


# ---------- JWT access tokens ----------

class InvalidTokenError(Exception):
    """The token is missing a field, badly signed, malformed or expired."""


def _signing_key() -> str:
    key = get_settings().secret_key
    if len(key) < MIN_SECRET_KEY_LENGTH:
        # A server misconfiguration, not a client error: surfaces as a 500.
        raise RuntimeError(
            f"SECRET_KEY is missing or shorter than {MIN_SECRET_KEY_LENGTH} characters. "
            "Set it in backend/.env (see .env.example)."
        )
    return key


def create_access_token(subject: str) -> tuple[str, int]:
    """Create a signed token for a user id. Returns (token, lifetime in seconds)."""
    settings = get_settings()
    lifetime = timedelta(minutes=settings.access_token_expire_minutes)
    now = datetime.now(UTC)
    payload = {
        "sub": subject,          # who the token is for (the user's UUID)
        "type": "access",
        "iat": now,              # issued at
        "exp": now + lifetime,   # expiry: PyJWT rejects the token after this
    }
    token = jwt.encode(payload, _signing_key(), algorithm=settings.jwt_algorithm)
    return token, int(lifetime.total_seconds())


def decode_access_token(token: str) -> str:
    """Verify the signature and expiry, and return the subject (user id)."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            _signing_key(),
            algorithms=[settings.jwt_algorithm],  # never trust the token's own "alg"
            options={"require": ["exp", "iat", "sub"]},
        )
    except jwt.PyJWTError as error:
        raise InvalidTokenError from error
    if payload.get("type") != "access":
        raise InvalidTokenError
    return payload["sub"]
