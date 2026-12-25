"""Low-level security helpers: password hashing (Argon2) and JWT tokens.

Nothing here touches the database or HTTP; that keeps it easy to test and reuse.
"""

import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import MIN_SECRET_KEY_LENGTH, get_settings

# argon2-cffi's defaults follow the RFC 9106 recommended (Argon2id) profile.
_hasher = PasswordHasher()


# ---------- Passwords ----------

class PasswordHashingBusyError(Exception):
    """Every hashing slot stayed taken for PASSWORD_HASH_WAIT_SECONDS. The request should be retried."""


@lru_cache
def _hashing_slots() -> threading.BoundedSemaphore:
    return threading.BoundedSemaphore(get_settings().password_hash_concurrency)


@contextmanager
def _hashing_slot() -> Iterator[None]:
    """Hold one of the few hashing slots while Argon2 runs.

    Each hash or check uses about 64 MB of memory for a moment. Without a cap, a
    burst of sign-ins (from many addresses, so the rate limits don't help) could
    use more memory than a small server has. Requests beyond the cap wait for a
    slot, briefly, instead.
    """
    slots = _hashing_slots()
    if not slots.acquire(timeout=get_settings().password_hash_wait_seconds):
        raise PasswordHashingBusyError
    try:
        yield
    finally:
        slots.release()


def hash_password(password: str) -> str:
    """Return an Argon2id hash. A random salt is generated and stored inside it."""
    with _hashing_slot():
        return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    with _hashing_slot():
        try:
            return _hasher.verify(password_hash, password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False


def password_needs_rehash(password_hash: str) -> bool:
    """True if the hash was made with older/weaker settings than the current ones."""
    return _hasher.check_needs_rehash(password_hash)


@lru_cache
def _dummy_hash() -> str:
    return hash_password("not-a-real-password-used-only-for-timing")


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
