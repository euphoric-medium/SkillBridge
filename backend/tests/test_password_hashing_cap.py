"""Only a few Argon2 hashes run at once, so a burst of sign-ins can't run the server out of memory."""

import threading
import time

import pytest

from app.core.config import get_settings
from app.modules.auth import security
from app.modules.auth.security import (
    PasswordHashingBusyError,
    hash_password,
    spend_verification_time,
    verify_password,
)

LOGIN = "/api/v1/auth/login"
REGISTER = "/api/v1/auth/register"


class SlowHasher:
    """Stands in for Argon2: takes a moment and records how many calls overlap."""

    def __init__(self, seconds=0.1):
        self.seconds = seconds
        self.running = 0
        self.most = 0
        self.lock = threading.Lock()

    def _work(self):
        with self.lock:
            self.running += 1
            self.most = max(self.most, self.running)
        time.sleep(self.seconds)
        with self.lock:
            self.running -= 1

    def hash(self, password):
        self._work()
        return "$argon2id$fake"

    def verify(self, password_hash, password):
        self._work()
        if password != "right":
            raise security.VerifyMismatchError
        return True

    def check_needs_rehash(self, password_hash):
        return False


@pytest.fixture
def cap(monkeypatch):
    """Use the slow stand-in and a fresh semaphore built from the (changeable) settings."""
    hasher = SlowHasher()
    monkeypatch.setattr(security, "_hasher", hasher)
    security._hashing_slots.cache_clear()
    security._dummy_hash.cache_clear()

    def configure(concurrency=2, wait=5.0):
        monkeypatch.setattr(get_settings(), "password_hash_concurrency", concurrency)
        monkeypatch.setattr(get_settings(), "password_hash_wait_seconds", wait)
        security._hashing_slots.cache_clear()
        return hasher

    yield configure
    security._hashing_slots.cache_clear()
    security._dummy_hash.cache_clear()


def run_together(target, count):
    errors = []

    def wrapped():
        try:
            target()
        except Exception as error:  # noqa: BLE001 - collected and checked by the test
            errors.append(error)

    threads = [threading.Thread(target=wrapped) for _ in range(count)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return errors


def test_no_more_than_the_cap_run_at_once(cap):
    hasher = cap(concurrency=2)
    errors = run_together(lambda: verify_password("wrong", "$argon2id$fake"), 8)
    assert errors == []
    assert hasher.most == 2


def test_hashing_and_checking_share_the_same_slots(cap):
    hasher = cap(concurrency=1)
    run_together(lambda: hash_password("x"), 3)
    run_together(lambda: verify_password("right", "h"), 3)
    assert hasher.most == 1


def test_unknown_emails_go_through_the_same_slots(cap):
    """The dummy check for an unknown email costs the same as a real one, slot included."""
    hasher = cap(concurrency=1)
    errors = run_together(lambda: spend_verification_time("anything"), 4)
    assert errors == [] and hasher.most == 1


def test_a_request_that_waits_too_long_is_told_to_retry(cap):
    hasher = cap(concurrency=1, wait=0.05)
    hasher.seconds = 0.5
    holder = threading.Thread(target=lambda: hash_password("x"))
    holder.start()
    time.sleep(0.1)  # the only slot is taken
    with pytest.raises(PasswordHashingBusyError):
        verify_password("right", "h")
    holder.join()
    assert verify_password("right", "h") is True  # free again afterwards


def test_a_failed_check_gives_its_slot_back(cap):
    cap(concurrency=1, wait=0.2)
    for _ in range(5):
        assert verify_password("wrong", "h") is False
    assert hash_password("x")


def test_the_defaults_suit_a_small_server():
    settings = type(get_settings()).model_fields
    assert settings["password_hash_concurrency"].default == 2    # about 128 MB at most
    assert settings["password_hash_wait_seconds"].default == 10


def test_a_busy_sign_in_answers_503_with_retry_after(client, monkeypatch):
    def busy(*args, **kwargs):
        raise PasswordHashingBusyError

    monkeypatch.setattr(security, "_hashing_slot", busy)
    for path, kwargs in [(LOGIN, {"data": {"username": "a@example.com", "password": "whatever it is"}}),
                         (REGISTER, {"json": {"email": "busy@example.com", "password": "a long test passphrase 1",
                                              "display_name": "Busy"}})]:
        response = client.post(path, headers={"Origin": "http://localhost:5173"}, **kwargs)
        assert response.status_code == 503, path
        assert response.headers["retry-after"] == "5"
        assert "try again" in response.json()["detail"]
        assert response.headers["access-control-allow-origin"] == "http://localhost:5173"  # readable by the page


def test_sign_in_still_works_with_the_real_hasher(client, make_user):
    headers = make_user("hashcap.ok@example.com")
    assert client.get("/api/v1/users/me", headers=headers).status_code == 200
