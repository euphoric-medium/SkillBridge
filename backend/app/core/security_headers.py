"""Security headers on every API response.

The API only ever returns JSON, so it can use the strictest settings without
breaking anything: the frontend reads responses with fetch(), which none of
these headers restrict.

- X-Content-Type-Options: nosniff - browsers must not guess a different type.
- Referrer-Policy: no-referrer - links followed from an API response send nothing.
- Content-Security-Policy and X-Frame-Options - a response opened directly in a
  browser can't load or run anything, and can't be framed by another site.
  Left off the development-only /docs pages, which need their own scripts.
- Cache-Control: no-store - responses carry personal data and sign-in tokens,
  so browsers and shared caches must not keep them. A route that sets its own
  Cache-Control keeps it.
- Strict-Transport-Security - only when deployed, where the site is HTTPS-only.

Not used: Cross-Origin-Resource-Policy, because the frontend may live on
another origin and a mistake there would block its own requests; CORS already
decides which sites may read the responses.
"""

HSTS = (b"strict-transport-security", b"max-age=31536000")
CONTENT_SECURITY_POLICY = b"default-src 'none'; frame-ancestors 'none'"
DOCS_PATHS = ("/docs", "/redoc")  # Swagger UI and ReDoc load scripts from a CDN


class SecurityHeadersMiddleware:
    """Pure ASGI middleware: adds each header unless the response already has it."""

    def __init__(self, app, hsts: bool):
        self.app = app
        self.hsts = hsts

    def _headers(self, path: str) -> list[tuple[bytes, bytes]]:
        headers = [
            (b"x-content-type-options", b"nosniff"),
            (b"referrer-policy", b"no-referrer"),
            (b"cache-control", b"no-store"),
        ]
        if not path.startswith(DOCS_PATHS):
            headers += [(b"content-security-policy", CONTENT_SECURITY_POLICY), (b"x-frame-options", b"DENY")]
        if self.hsts:
            headers.append(HSTS)
        return headers

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        extra = self._headers(scope.get("path", ""))

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                present = {name.lower() for name, _ in headers}
                headers += [(name, value) for name, value in extra if name not in present]
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_headers)
