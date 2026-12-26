"""Rate limits for the routes that cost the most, enforced inside the app.

Some hosts (Render, for one) put their own proxy in front of the app and give
no way to add nginx-style limits there, so the app keeps its own:

- sign-in, registration and account deletion (all password checks) are counted
  per client IP address;
- resume uploads and matching runs are counted per signed-in user, so people
  sharing one address (a college network, a mobile carrier) don't block each
  other. A request without a valid token is counted by its IP address instead.

Each counter is a token bucket: `burst` requests are allowed at once, then one
more every 60 / `per_minute` seconds. Counters live in this process's memory, so
with several workers each worker counts separately; one worker is the normal
setup on a small host.

The client address comes from, in order:
1. CLIENT_IP_HEADER, when set and present: a header the edge in front of the app
   writes itself, such as Cloudflare's CF-Connecting-IP. Render runs behind
   Cloudflare, and its own proxies then add a varying number of Cloudflare
   addresses to X-Forwarded-For, so no fixed hop count finds the client there.
2. The trusted end of X-Forwarded-For. Every proxy appends the address it
   received the request from, so the last TRUSTED_PROXY_HOPS entries were
   written by proxies we trust and anything to the left of them came from the
   client and could be invented.
3. The connection's own address, with TRUSTED_PROXY_HOPS=0 or when the request
   didn't come through all of those proxies.
"""

import json
import logging
import math
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from ipaddress import ip_address

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

API = "/api/v1"
MAX_TRACKED_CLIENTS = 50_000  # past this, counters that have refilled completely are dropped


@dataclass(frozen=True)
class Rule:
    name: str       # one counter per rule and client: signing in doesn't use up registrations
    kind: str       # "auth" or "heavy": which settings apply
    per_user: bool  # count signed-in users by account instead of by address


RULES = {
    ("POST", f"{API}/auth/login"): Rule("login", "auth", per_user=False),
    ("POST", f"{API}/auth/register"): Rule("register", "auth", per_user=False),
    ("DELETE", f"{API}/users/me"): Rule("delete_account", "auth", per_user=False),
    ("POST", f"{API}/resumes"): Rule("upload", "heavy", per_user=True),
    ("POST", f"{API}/matches"): Rule("match", "heavy", per_user=True),
}


def limits(rule: Rule, settings: Settings) -> tuple[int, int]:
    """(per_minute, burst) for a rule."""
    if rule.kind == "auth":
        return settings.rate_limit_auth_per_minute, settings.rate_limit_auth_burst
    return settings.rate_limit_heavy_per_minute, settings.rate_limit_heavy_burst


def client_ip(scope: dict, trusted_hops: int, header: str = "") -> str:
    """The client's address, from a header our edge writes or the end of X-Forwarded-For."""
    if header:
        name = header.lower().encode("latin-1")
        values = [value for key, value in scope.get("headers", []) if key == name]
        if values:
            try:
                return str(ip_address(values[-1].decode("latin-1").strip()))
            except ValueError:
                pass  # not an address: fall back to X-Forwarded-For
    peer = (scope.get("client") or ("unknown",))[0]
    if trusted_hops <= 0:
        return peer
    entries = []
    for name, value in scope.get("headers", []):
        if name == b"x-forwarded-for":  # several headers count as one list, in order
            entries.extend(part.strip() for part in value.decode("latin-1").split(","))
    entries = [entry for entry in entries if entry]
    if len(entries) < trusted_hops:
        return peer  # the request didn't come through all of our proxies
    candidate = entries[-trusted_hops]
    try:
        return str(ip_address(candidate))
    except ValueError:
        return candidate  # still the value our proxy wrote, so still the client's identity


def user_id(scope: dict) -> str | None:
    """The user id in a valid Bearer token, or None. Only reads the token: no database query."""
    from app.modules.auth.security import InvalidTokenError, decode_access_token

    header = dict(scope.get("headers", [])).get(b"authorization", b"").decode("latin-1")
    scheme, _, token = header.partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        return None
    try:
        return decode_access_token(token.strip())
    except InvalidTokenError:
        return None


class RateLimiter:
    """Thread-safe token buckets, kept in memory."""

    def __init__(self, clock: Callable[[], float] = time.monotonic):
        self._clock = clock
        self._buckets: dict[str, tuple[float, float, float]] = {}  # key -> (tokens, updated, full_at)
        self._lock = threading.Lock()

    def hit(self, key: str, per_minute: int, burst: int) -> float:
        """Use one request. Returns 0 if it is allowed, otherwise the seconds until it would be."""
        rate = per_minute / 60
        with self._lock:
            now = self._clock()
            tokens, updated, _ = self._buckets.get(key, (burst, now, now))
            tokens = min(burst, tokens + (now - updated) * rate)
            wait = 0.0 if tokens >= 1 else (1 - tokens) / rate
            if not wait:
                tokens -= 1
            self._buckets[key] = (tokens, now, now + (burst - tokens) / rate)
            if len(self._buckets) > MAX_TRACKED_CLIENTS:
                self._buckets = {k: v for k, v in self._buckets.items() if v[2] > now}
            return wait

    def reset(self) -> None:
        with self._lock:
            self._buckets.clear()


limiter = RateLimiter()


class RateLimitMiddleware:
    """Pure ASGI middleware: answers 429 before the request body is read."""

    def __init__(self, app, rate_limiter: RateLimiter = limiter):
        self.app = app
        self.limiter = rate_limiter

    async def __call__(self, scope, receive, send):
        rule = RULES.get((scope.get("method"), scope.get("path"))) if scope["type"] == "http" else None
        settings = get_settings()
        if rule is None or not settings.rate_limit_enabled:
            await self.app(scope, receive, send)
            return

        user = user_id(scope) if rule.per_user else None
        client = f"user:{user}" if user else f"ip:{client_ip(scope, settings.trusted_proxy_hops, settings.client_ip_header)}"
        wait = self.limiter.hit(f"{rule.name}:{client}", *limits(rule, settings))
        if not wait:
            await self.app(scope, receive, send)
            return

        seconds = max(1, math.ceil(wait))
        logger.warning("Rate limit reached for %s (%s)", rule.name, "user" if user else "address")
        body = json.dumps({"detail": f"Too many requests. Please wait {seconds} seconds and try again."}).encode()
        await send({
            "type": "http.response.start",
            "status": 429,
            "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode()),
                        (b"retry-after", str(seconds).encode()),
                        (b"connection", b"close")],  # the unread body (perhaps a 5 MB upload) is dropped
        })
        await send({"type": "http.response.body", "body": body})
