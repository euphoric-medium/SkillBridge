"""Check a running deployment from the outside, the way a browser reaches it.

The proxy is responsible for HTTPS, the upload limit and rate limiting (see
docs/DEPLOYMENT.md, section 7). Writing them in a config file doesn't prove
they work, so this script tries each one against the live site.

    python tools/check_deployment.py https://skillbridge.example.org
    python tools/check_deployment.py https://skillbridge.example.org --skip-rate-limit

It creates nothing: the oversized upload and the sign-in attempts have no
valid token or account. The rate-limit check makes about 25 failed sign-in
attempts, so it can lock you out of signing in from this address for a minute.
Exit code 0 when every check passes, 1 otherwise. Standard library only.
"""

import argparse
import http.client
import json
import ssl
import sys
from dataclasses import dataclass
from urllib.parse import urlencode, urlsplit

TIMEOUT = 30
OVERSIZED_BYTES = 7 * 1024 * 1024        # above the app's 5 MB limit and the proxy's ~6 MB
RATE_LIMIT_ATTEMPTS = 25
PRIVATE_PATHS = ("/.env", "/backend/.env", "/storage/resumes/", "/backend/storage/resumes/", "/resumes/",
                 "/backend/app/main.py", "/.git/config")
DOCS_PATHS = ("/docs", "/redoc", "/openapi.json", "/api/docs", "/api/openapi.json")


@dataclass
class Result:
    name: str
    ok: bool
    detail: str


@dataclass
class Response:
    status: int
    headers: dict
    body: bytes


def request(base: str, method: str, path: str, body: bytes | None = None, headers: dict | None = None,
            context: ssl.SSLContext | None = None) -> Response:
    """One request without following redirects. Raises OSError when the connection fails."""
    parts = urlsplit(base)
    if parts.scheme == "https":
        connection = http.client.HTTPSConnection(parts.hostname, parts.port, timeout=TIMEOUT,
                                                 context=context or ssl.create_default_context())
    else:
        connection = http.client.HTTPConnection(parts.hostname, parts.port, timeout=TIMEOUT)
    try:
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        return Response(response.status, {k.lower(): v for k, v in response.getheaders()}, response.read())
    finally:
        connection.close()


def check_tls(base: str) -> Result:
    try:
        response = request(base, "GET", "/")
    except ssl.SSLError as error:
        return Result("HTTPS certificate", False, f"TLS failed: {error.reason or error}")
    except OSError as error:
        return Result("HTTPS certificate", False, f"cannot connect: {error}")
    return Result("HTTPS certificate", response.status == 200, f"GET / answered {response.status}")


def check_http_redirect(base: str) -> Result:
    host = urlsplit(base).hostname
    try:
        response = request(f"http://{host}", "GET", "/api/v1/jobs")
    except OSError:
        return Result("HTTP redirects to HTTPS", True, "port 80 is closed: nothing is served over plain HTTP")
    location = response.headers.get("location", "")
    ok = response.status in (301, 302, 307, 308) and location.startswith(f"https://{host}")
    return Result("HTTP redirects to HTTPS", ok, f"{response.status} -> {location or 'no Location header'}")


def check_headers(base: str) -> Result:
    response = request(base, "GET", "/")
    missing = []
    hsts = response.headers.get("strict-transport-security", "")
    if urlsplit(base).scheme == "https" and "max-age=" not in hsts:
        missing.append("Strict-Transport-Security")
    if response.headers.get("x-content-type-options", "").lower() != "nosniff":
        missing.append("X-Content-Type-Options: nosniff")
    return Result("Security headers", not missing, "missing: " + ", ".join(missing) if missing else "present")


def check_api_reachable(base: str) -> Result:
    response = request(base, "GET", "/api/v1/users/me")
    return Result("API behind /api/", response.status == 401,
                  f"GET /api/v1/users/me without a token answered {response.status} (expected 401)")


def check_upload_limit(base: str) -> Result:
    body = b"\0" * OVERSIZED_BYTES
    headers = {"Content-Type": "application/octet-stream", "Content-Length": str(len(body))}
    try:
        response = request(base, "POST", "/api/v1/resumes", body=body, headers=headers)
    except OSError as error:
        # nginx may answer 413 and close the connection before the body is fully sent.
        return Result("Upload size limit", True, f"connection closed while sending 7 MB ({type(error).__name__})")
    return Result("Upload size limit", response.status == 413,
                  f"a 7 MB upload answered {response.status} (expected 413)")


def check_rate_limit(base: str) -> Result:
    form = urlencode({"username": "rate-limit-check@example.invalid", "password": "not-a-real-password"}).encode()
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    statuses = []
    for _ in range(RATE_LIMIT_ATTEMPTS):
        statuses.append(request(base, "POST", "/api/v1/auth/login", body=form, headers=headers).status)
        if statuses[-1] in (429, 503):  # nginx limit_req answers 503 unless limit_req_status is set
            break
    limited = statuses[-1] in (429, 503)
    detail = (f"limited after {len(statuses)} attempts ({statuses[-1]})" if limited
              else f"{len(statuses)} sign-in attempts, none limited")
    return Result("Sign-in rate limit", limited, detail)


def check_private_paths(base: str) -> Result:
    # The React app answers unknown paths with its own index page; that is not a leak.
    index = request(base, "GET", "/").body
    exposed = []
    for path in PRIVATE_PATHS:
        response = request(base, "GET", path)
        if response.status == 200 and response.body != index:
            exposed.append(path)
    return Result("Private files not served", not exposed,
                  "served: " + ", ".join(exposed) if exposed else f"{len(PRIVATE_PATHS)} paths checked")


def check_docs_hidden(base: str) -> Result:
    index = request(base, "GET", "/").body
    exposed = []
    for path in DOCS_PATHS:
        response = request(base, "GET", path)
        if response.status == 200 and response.body != index:
            exposed.append(path)
    return Result("API docs not public", not exposed,
                  "served: " + ", ".join(exposed) if exposed else f"{len(DOCS_PATHS)} paths checked")


def run(base: str, rate_limit: bool = True) -> list[Result]:
    checks = [check_tls, check_http_redirect, check_headers, check_api_reachable, check_private_paths,
              check_docs_hidden, check_upload_limit]
    if rate_limit:
        checks.append(check_rate_limit)
    results = []
    for check in checks:
        try:
            results.append(check(base))
        except OSError as error:
            results.append(Result(check.__name__, False, f"request failed: {error}"))
        if check is check_tls and not results[-1].ok:
            break  # nothing else can be checked without a working HTTPS connection
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("url", help="the site's https:// address, e.g. https://skillbridge.example.org")
    parser.add_argument("--skip-rate-limit", action="store_true", help="don't make repeated sign-in attempts")
    args = parser.parse_args(argv)

    parts = urlsplit(args.url)
    if parts.scheme != "https" or not parts.hostname:
        parser.error("give the deployed site's https:// address")
    base = f"https://{parts.netloc}"

    results = run(base, rate_limit=not args.skip_rate_limit)
    for result in results:
        print(f"{'PASS' if result.ok else 'FAIL'}  {result.name}: {result.detail}")
    failed = [r for r in results if not r.ok]
    print(json.dumps({"passed": len(results) - len(failed), "failed": len(failed)}))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
