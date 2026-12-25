"""Check a running deployment from the outside, the way a browser reaches it.

HTTPS, security headers, the upload limit and rate limiting are set up partly
in the proxy and partly in the app (see docs/DEPLOYMENT.md). Writing them in a
config file doesn't prove they work, so this script tries each one against the
live site.

    python tools/check_deployment.py https://skillbridge.example.org
    python tools/check_deployment.py https://skillbridge.example.org --api-url https://api.example.org
    python tools/check_deployment.py --api-url https://api.example.org      # the API alone
    python tools/check_deployment.py https://skillbridge.example.org --skip-rate-limit

The first form is for a site that serves the React app and the API from one
address. With --api-url the API is checked at its own address.

It creates nothing: the oversized upload, the sign-in attempts and the matching
requests have no valid token or account. The rate-limit checks make up to 25
failed sign-in attempts and up to 15 matching requests, so this address can't
sign in or match for about a minute afterwards.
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
MATCH_LIMIT_ATTEMPTS = 15
INVENTED_ADDRESSES = ("198.51.100.23", "198.51.100.24", "198.51.100.25")  # documentation range
DISGUISE_HEADERS = ("X-Forwarded-For", "CF-Connecting-IP")  # what a client could try to pass off as its address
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
        return Result(f"HTTPS certificate ({host(base)})", False, f"TLS failed: {error.reason or error}")
    except OSError as error:
        return Result(f"HTTPS certificate ({host(base)})", False, f"cannot connect: {error}")
    return Result(f"HTTPS certificate ({host(base)})", response.status < 500, f"GET / answered {response.status}")


def host(base: str) -> str:
    return urlsplit(base).hostname or base


def check_http_redirect(base: str) -> Result:
    host = urlsplit(base).hostname
    try:
        response = request(f"http://{host}", "GET", "/api/v1/jobs")
    except OSError:
        return Result(f"HTTP redirects to HTTPS ({host})", True, "port 80 is closed: nothing is served over plain HTTP")
    location = response.headers.get("location", "")
    ok = response.status in (301, 302, 307, 308) and location.startswith(f"https://{host}")
    return Result(f"HTTP redirects to HTTPS ({host})", ok, f"{response.status} -> {location or 'no Location header'}")


def check_headers(base: str) -> Result:
    response = request(base, "GET", "/")
    missing = []
    hsts = response.headers.get("strict-transport-security", "")
    if urlsplit(base).scheme == "https" and "max-age=" not in hsts:
        missing.append("Strict-Transport-Security")
    if response.headers.get("x-content-type-options", "").lower() != "nosniff":
        missing.append("X-Content-Type-Options: nosniff")
    return Result("Security headers", not missing, "missing: " + ", ".join(missing) if missing else "present")


def check_api_headers(base: str) -> Result:
    """The headers the app adds to its own answers (app/core/security_headers.py)."""
    response = request(base, "GET", "/api/v1/users/me")
    expected = {"x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "cache-control": "no-store"}
    missing = [f"{name}: {value}" for name, value in expected.items()
               if response.headers.get(name, "").lower() != value]
    if "default-src 'none'" not in response.headers.get("content-security-policy", ""):
        missing.append("Content-Security-Policy: default-src 'none'")
    if urlsplit(base).scheme == "https" and "max-age=" not in response.headers.get("strict-transport-security", ""):
        missing.append("Strict-Transport-Security")
    return Result("API security headers", not missing,
                  "missing: " + ", ".join(missing) if missing else f"present on a {response.status} answer")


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


def _until_limited(base: str, path: str, body: bytes, headers: dict, attempts: int) -> list[int]:
    statuses = []
    for _ in range(attempts):
        statuses.append(request(base, "POST", path, body=body, headers=headers).status)
        if statuses[-1] in (429, 503):
            break
    return statuses


def _limited(statuses: list[int], what: str) -> tuple[bool, str]:
    if statuses[-1] == 429:
        return True, f"limited after {len(statuses)} {what} (429)"
    if statuses[-1] == 503:  # nginx limit_req, unless limit_req_status is set
        return False, f"answered 503 after {len(statuses)} {what}: the limit should answer 429"
    return False, f"{len(statuses)} {what}, none limited"


def _disguise_detail(base: str, path: str, body: bytes, headers: dict, allowed: int,
                     detail: str) -> tuple[bool, str]:
    """Once limited, requests claiming other addresses must stay limited.

    Three tries, each with a different invented address in every header a client might use to
    pass one off. A try got through if it got the answer an allowed request gets (`allowed`);
    an edge that refuses the forged header outright (Cloudflare answers 403) is fine. The
    counter refills over time, so one try may get through honestly; two or more means the
    app believed the invented address.
    """
    answers = [request(base, "POST", path, body=body,
                       headers={**headers, **{name: address for name in DISGUISE_HEADERS}}).status
               for address in INVENTED_ADDRESSES]
    escaped = answers.count(allowed)
    if escaped >= 2:
        return False, (f"{detail}, but {escaped} of {len(answers)} requests claiming another address got through: "
                       "the app believes a client-written address (TRUSTED_PROXY_HOPS or CLIENT_IP_HEADER)")
    refused = sum(status not in (allowed, 429) for status in answers)
    note = f" ({refused} refused before the app with {sorted(set(answers) - {allowed, 429})})" if refused else ""
    return True, f"{detail}; invented addresses are still limited{note}"


def check_rate_limit(base: str) -> Result:
    """Sign-in is limited, and inventing a forwarded address doesn't get round it."""
    path = "/api/v1/auth/login"
    form = urlencode({"username": "rate-limit-check@example.invalid", "password": "not-a-real-password"}).encode()
    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    statuses = _until_limited(base, path, form, headers, RATE_LIMIT_ATTEMPTS)
    ok, detail = _limited(statuses, "sign-in attempts")
    if ok:
        ok, detail = _disguise_detail(base, path, form, headers, statuses[0], detail)
    return Result("Sign-in rate limit", ok, detail)


def check_match_rate_limit(base: str) -> Result:
    """Matching runs are limited too. Without a token they are counted by address and answer 401 until then."""
    path, body, headers = "/api/v1/matches", b"{}", {"Content-Type": "application/json"}
    statuses = _until_limited(base, path, body, headers, MATCH_LIMIT_ATTEMPTS)
    ok, detail = _limited(statuses, "matching requests")
    if ok:
        ok, detail = _disguise_detail(base, path, body, headers, statuses[0], detail)
    return Result("Matching rate limit", ok, detail)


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


def run(site: str | None, api: str | None = None, rate_limit: bool = True) -> list[Result]:
    """Check the site (React app), the API, or both. With only `site`, the API is under its /api/."""
    api = api or site
    checks = []
    if site:
        checks += [(check_tls, site), (check_http_redirect, site), (check_headers, site),
                   (check_private_paths, site)]
    if api != site:
        checks += [(check_tls, api), (check_http_redirect, api), (check_private_paths, api)]
    checks += [(check_api_reachable, api), (check_api_headers, api), (check_docs_hidden, api),
               (check_upload_limit, api)]
    if rate_limit:
        checks += [(check_rate_limit, api), (check_match_rate_limit, api)]
    results = []
    failed_tls = set()
    for check, base in checks:
        if base in failed_tls:
            continue  # nothing else can be checked at this address without a working HTTPS connection
        try:
            results.append(check(base))
        except OSError as error:
            results.append(Result(check.__name__, False, f"request failed: {error}"))
        if check is check_tls and not results[-1].ok:
            failed_tls.add(base)
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("url", nargs="?", help="the site's https:// address, e.g. https://skillbridge.example.org")
    parser.add_argument("--api-url", help="the API's own https:// address, when it isn't under the site's /api/")
    parser.add_argument("--skip-rate-limit", action="store_true",
                        help="don't make repeated sign-in and matching requests")
    args = parser.parse_args(argv)
    if not args.url and not args.api_url:
        parser.error("give the site's https:// address, the API's (--api-url), or both")

    def https_base(url: str | None, what: str) -> str | None:
        if url is None:
            return None
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname:
            parser.error(f"give the deployed {what}'s https:// address")
        return f"https://{parts.netloc}"

    site, api = https_base(args.url, "site"), https_base(args.api_url, "API")
    results = run(site, api, rate_limit=not args.skip_rate_limit)
    for result in results:
        print(f"{'PASS' if result.ok else 'FAIL'}  {result.name}: {result.detail}")
    failed = [r for r in results if not r.ok]
    print(json.dumps({"passed": len(results) - len(failed), "failed": len(failed)}))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
