"""In-app rate limits: the client address, the counters, and the four limited routes."""

import uuid

import pytest

from app.core import rate_limit
from app.core.config import get_settings
from app.core.rate_limit import RULES, RateLimiter, client_ip, limiter
from app.main import app

ORIGIN = "http://localhost:5173"
LOGIN = "/api/v1/auth/login"
REGISTER = "/api/v1/auth/register"
MATCHES = "/api/v1/matches"
RESUMES = "/api/v1/resumes"
BAD_LOGIN = {"username": "nobody@example.com", "password": "not the right password"}


def scope(peer="10.0.0.2", *forwarded: str) -> dict:
    return {"client": (peer, 1234), "headers": [(b"x-forwarded-for", value.encode()) for value in forwarded]}


# ---------- which address is the client's ----------

def test_without_trusted_proxies_the_header_is_ignored():
    assert client_ip(scope("198.51.100.7", "203.0.113.1"), 0) == "198.51.100.7"


def test_the_address_our_proxy_appended_is_used():
    assert client_ip(scope("10.0.0.2", "203.0.113.1"), 1) == "203.0.113.1"


def test_addresses_the_client_wrote_itself_are_ignored():
    # The client sent "X-Forwarded-For: 1.1.1.1, 2.2.2.2"; our one proxy appended the real address.
    assert client_ip(scope("10.0.0.2", "1.1.1.1, 2.2.2.2, 203.0.113.1"), 1) == "203.0.113.1"
    # Sent as separate headers, the entries still count in order.
    assert client_ip(scope("10.0.0.2", "1.1.1.1", "203.0.113.1"), 1) == "203.0.113.1"


def test_two_trusted_proxies():
    assert client_ip(scope("10.0.0.2", "1.1.1.1, 203.0.113.1, 10.0.0.9"), 2) == "203.0.113.1"


def test_a_request_that_skipped_our_proxies_uses_the_connection_address():
    assert client_ip(scope("198.51.100.7"), 1) == "198.51.100.7"
    assert client_ip(scope("198.51.100.7", "203.0.113.1"), 2) == "198.51.100.7"


def edge(*pairs: tuple[str, str], peer="10.0.0.2") -> dict:
    return {"client": (peer, 1234), "headers": [(name.encode(), value.encode()) for name, value in pairs]}


def test_the_edge_header_is_used_when_set():
    request = edge(("cf-connecting-ip", "203.0.113.1"), ("x-forwarded-for", "1.1.1.1, 203.0.113.1, 172.70.1.1"))
    assert client_ip(request, 1, "CF-Connecting-IP") == "203.0.113.1"
    assert client_ip(request, 1) == "172.70.1.1"  # without it, the Cloudflare address at the end


def test_without_the_edge_header_forwarded_for_is_used():
    assert client_ip(edge(("x-forwarded-for", "203.0.113.1")), 1, "CF-Connecting-IP") == "203.0.113.1"
    assert client_ip(edge(("cf-connecting-ip", "garbage"), ("x-forwarded-for", "203.0.113.1")), 1,
                      "CF-Connecting-IP") == "203.0.113.1"


def test_only_a_valid_header_name_can_be_configured():
    from pydantic import ValidationError

    from app.core.config import Settings
    with pytest.raises(ValidationError):
        Settings(_env_file=None, client_ip_header="X-Real-IP: 1.2.3.4")
    assert Settings(_env_file=None, client_ip_header="CF-Connecting-IP").client_ip_header == "CF-Connecting-IP"


def test_inventing_an_edge_header_does_not_get_around_the_limit_behind_the_edge(client, limits_on, monkeypatch):
    """Cloudflare overwrites CF-Connecting-IP, so the value the app sees is always the real one."""
    monkeypatch.setattr(get_settings(), "client_ip_header", "CF-Connecting-IP")
    real = {"CF-Connecting-IP": "203.0.113.1", "X-Forwarded-For": "198.51.100.9, 203.0.113.1, 172.70.1.1"}
    statuses = [client.post(LOGIN, data=BAD_LOGIN, headers={**real, "X-Forwarded-For": f"198.51.100.{n}, 203.0.113.1, "
                                                                                     f"172.70.1.{n}"}).status_code
                for n in range(5)]
    assert statuses == [401, 401, 401, 429, 429]  # Cloudflare's varying addresses don't give new counters


def test_addresses_are_normalised():
    assert client_ip(scope("10.0.0.2", "2001:DB8::0001"), 1) == "2001:db8::1"
    assert client_ip(scope("10.0.0.2", " 203.0.113.1 ,"), 1) == "203.0.113.1"


# ---------- the counters ----------

class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


def test_a_burst_is_allowed_then_one_request_per_interval():
    clock = Clock()
    counter = RateLimiter(clock)
    assert [counter.hit("k", per_minute=6, burst=3) for _ in range(3)] == [0, 0, 0]
    wait = counter.hit("k", per_minute=6, burst=3)
    assert wait == pytest.approx(10)            # one request every 10 seconds at 6 a minute
    clock.now += 9.9
    assert counter.hit("k", per_minute=6, burst=3) > 0
    clock.now += 0.2
    assert counter.hit("k", per_minute=6, burst=3) == 0
    assert counter.hit("k", per_minute=6, burst=3) > 0


def test_a_quiet_client_gets_its_whole_burst_back_and_no_more():
    clock = Clock()
    counter = RateLimiter(clock)
    for _ in range(3):
        counter.hit("k", 6, 3)
    clock.now += 3600
    assert [counter.hit("k", 6, 3) for _ in range(4)][:3] == [0, 0, 0]
    assert counter.hit("k", 6, 3) > 0


def test_each_key_has_its_own_counter():
    counter = RateLimiter(Clock())
    assert counter.hit("a", 1, 1) == 0
    assert counter.hit("a", 1, 1) > 0
    assert counter.hit("b", 1, 1) == 0


def test_idle_counters_are_dropped_when_too_many_are_kept(monkeypatch):
    monkeypatch.setattr(rate_limit, "MAX_TRACKED_CLIENTS", 10)
    clock = Clock()
    counter = RateLimiter(clock)
    for n in range(10):
        counter.hit(f"old{n}", 60, 1)
    clock.now += 60  # all refilled
    counter.hit("busy", 60, 2)
    counter.hit("new", 60, 1)
    assert set(counter._buckets) == {"busy", "new"}


# ---------- the routes ----------

@pytest.fixture
def limits_on(monkeypatch):
    settings = get_settings()
    for name, value in {"rate_limit_enabled": True, "trusted_proxy_hops": 1,
                        "rate_limit_auth_per_minute": 10, "rate_limit_auth_burst": 3,
                        "rate_limit_heavy_per_minute": 6, "rate_limit_heavy_burst": 2}.items():
        monkeypatch.setattr(settings, name, value)
    limiter.reset()


def via_proxy(address: str, spoofed: str | None = None) -> dict:
    """Headers as our proxy would pass them on: whatever the client sent, then the address it saw."""
    return {"X-Forwarded-For": f"{spoofed}, {address}" if spoofed else address, "Origin": ORIGIN}


def test_the_limited_routes_exist():
    paths = app.openapi()["paths"]
    routes = {(method.upper(), path) for path, operations in paths.items() for method in operations}
    assert set(RULES) <= routes  # a renamed route would otherwise lose its limit without notice


def test_sign_in_is_limited_per_address(client, limits_on):
    statuses = [client.post(LOGIN, data=BAD_LOGIN, headers=via_proxy("203.0.113.1")).status_code for _ in range(4)]
    assert statuses == [401, 401, 401, 429]


def test_the_429_explains_itself_and_reaches_the_browser(client, limits_on):
    for _ in range(3):
        client.post(LOGIN, data=BAD_LOGIN, headers=via_proxy("203.0.113.1"))
    response = client.post(LOGIN, data=BAD_LOGIN, headers=via_proxy("203.0.113.1"))
    assert response.status_code == 429
    assert 1 <= int(response.headers["retry-after"]) <= 6
    assert response.json()["detail"].startswith("Too many requests. Please wait")
    assert response.headers["access-control-allow-origin"] == ORIGIN  # the frontend can show the message
    assert response.headers["x-content-type-options"] == "nosniff"


def test_inventing_forwarded_addresses_does_not_get_around_the_limit(client, limits_on):
    statuses = [client.post(LOGIN, data=BAD_LOGIN, headers=via_proxy("203.0.113.1", f"198.51.100.{n}")).status_code
                for n in range(5)]
    assert statuses[-2:] == [429, 429]


def test_other_addresses_are_not_affected(client, limits_on):
    for _ in range(4):
        client.post(LOGIN, data=BAD_LOGIN, headers=via_proxy("203.0.113.1"))
    assert client.post(LOGIN, data=BAD_LOGIN, headers=via_proxy("203.0.113.2")).status_code == 401


def test_sign_in_and_registration_are_counted_separately(client, limits_on):
    for _ in range(4):
        client.post(LOGIN, data=BAD_LOGIN, headers=via_proxy("203.0.113.1"))
    email = f"rate.{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(REGISTER, headers=via_proxy("203.0.113.1"),
                           json={"email": email, "password": "a long test passphrase 123", "display_name": "Rate"})
    assert response.status_code == 201


def test_registration_is_limited(client, limits_on):
    statuses = [client.post(REGISTER, json={}, headers=via_proxy("203.0.113.1")).status_code for _ in range(4)]
    assert statuses == [422, 422, 422, 429]


def test_matching_is_limited_per_user_not_per_address(client, make_user, limits_on, monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_enabled", False)  # creating the accounts isn't counted
    first, second = make_user("rate.one@example.com"), make_user("rate.two@example.com")
    monkeypatch.setattr(get_settings(), "rate_limit_enabled", True)
    body = {"resume_id": str(uuid.uuid4())}
    same_address = via_proxy("203.0.113.1")
    statuses = [client.post(MATCHES, json=body, headers={**first, **same_address}).status_code for _ in range(3)]
    assert statuses == [404, 404, 429]
    # Someone else behind the same address (a college network) can still match.
    assert client.post(MATCHES, json=body, headers={**second, **same_address}).status_code == 404


def test_requests_without_a_valid_token_are_counted_by_address(client, limits_on):
    headers = {**via_proxy("203.0.113.1"), "Authorization": "Bearer not-a-token"}
    statuses = [client.post(MATCHES, json={}, headers=headers).status_code for _ in range(3)]
    assert statuses == [401, 401, 429]


def test_a_limited_upload_is_refused_before_its_body_is_read(client, make_user, limits_on, monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_enabled", False)
    user = make_user("rate.upload@example.com")
    monkeypatch.setattr(get_settings(), "rate_limit_enabled", True)
    headers = {**user, **via_proxy("203.0.113.1")}
    for _ in range(2):
        client.post(RESUMES, files={"file": ("a.txt", b"not a resume", "text/plain")}, headers=headers)
    huge = b"x" * (get_settings().resume_max_size_bytes + 2 * 1024 * 1024)
    response = client.post(RESUMES, content=huge, headers={**headers, "Content-Type": "application/octet-stream"})
    assert response.status_code == 429  # not 413: the limit is checked first


def test_other_routes_are_never_limited(client, limits_on):
    assert all(client.get("/health").status_code == 200 for _ in range(20))
    assert all(client.get("/api/v1/jobs").status_code == 401 for _ in range(20))


def test_limits_can_be_turned_off(client, limits_on, monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_enabled", False)
    assert {client.post(LOGIN, data=BAD_LOGIN).status_code for _ in range(8)} == {401}


def test_the_default_limits_leave_normal_use_alone(client, make_user, monkeypatch):
    """Register, sign in, sign in again on another device, upload twice and match three times."""
    settings = get_settings()
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    defaults = type(settings).model_fields
    for name in ("trusted_proxy_hops", "rate_limit_auth_per_minute", "rate_limit_auth_burst",
                 "rate_limit_heavy_per_minute", "rate_limit_heavy_burst"):
        monkeypatch.setattr(settings, name, defaults[name].default)
    user = make_user("rate.normal@example.com")
    again = client.post(LOGIN, data={"username": "rate.normal@example.com", "password": "a long test passphrase 123"})
    assert again.status_code == 200
    for _ in range(2):
        response = client.post(RESUMES, files={"file": ("a.txt", b"not a resume", "text/plain")}, headers=user)
        assert response.status_code == 415
    for _ in range(3):
        assert client.post(MATCHES, json={"resume_id": str(uuid.uuid4())}, headers=user).status_code == 404


def test_the_test_client_runs_without_limits_by_default(client):
    assert {client.post(LOGIN, data=BAD_LOGIN).status_code for _ in range(10)} == {401}

