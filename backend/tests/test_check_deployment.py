"""tools/check_deployment.py, run against two local stand-in proxies (one set up
as docs/DEPLOYMENT.md says, one with nothing set up) and against the real app
on a local server. HTTPS itself can only be checked against the real site."""

import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
import uvicorn

from app.core.config import get_settings
from app.core.rate_limit import limiter
from app.main import app
from tools import check_deployment as cd

INDEX = b"<!doctype html><div id=root></div>"


API_HEADERS = [("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
               ("Cache-Control", "no-store"), ("Content-Security-Policy", "default-src 'none'")]


def make_handler(configured: bool):
    attempts = {"login": 0, "matches": 0}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, status, body=b"", headers=()):
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            if configured:
                for name, value in API_HEADERS:
                    self.send_header(name, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path == "/api/v1/users/me":
                self._send(401, b'{"detail":"Not authenticated"}')
            elif not configured and self.path in ("/docs", "/openapi.json", "/storage/resumes/"):
                self._send(200, b"leaked")
            else:
                self._send(200, INDEX)  # the React app's fallback for every other path

        def do_POST(self):
            length = int(self.headers.get("Content-Length", 0))
            if configured and length > 6 * 1024 * 1024:
                self._send(413, b"too large", [("Connection", "close")])
                return
            self.rfile.read(length)
            if self.path in ("/api/v1/auth/login", "/api/v1/matches"):
                name = self.path.rsplit("/", 1)[-1]
                attempts[name] += 1
                limited = configured and attempts[name] > 5
                self._send(429 if limited else 401)
            else:
                self._send(401)

    return Handler


@pytest.fixture(params=[True, False], ids=["configured", "unconfigured"])
def proxy(request):
    server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(request.param))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield request.param, f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


@pytest.mark.parametrize("check", [cd.check_headers, cd.check_api_headers, cd.check_private_paths,
                                   cd.check_docs_hidden, cd.check_upload_limit, cd.check_rate_limit,
                                   cd.check_match_rate_limit])
def test_each_check_passes_only_when_the_proxy_is_set_up(proxy, check):
    configured, base = proxy
    result = check(base)
    assert result.ok is configured, result.detail


def test_the_api_check_needs_the_api_behind_the_proxy(proxy):
    _, base = proxy
    assert cd.check_api_reachable(base).ok


@pytest.mark.parametrize("answers, ok", [([429, 429, 429], True), ([401, 429, 429], True), ([403, 403, 403], True),
                                         ([401, 401, 429], False), ([401, 401, 401], False)],
                         ids=["limited", "one honest refill", "edge refuses forged headers", "two escaped", "all escaped"])
def test_claiming_another_address_counts_only_real_escapes(monkeypatch, answers, ok):
    replies = iter(answers)
    monkeypatch.setattr(cd, "request", lambda *a, **k: cd.Response(next(replies), {}, b""))
    assert cd._disguise_detail("https://api.example", "/x", b"", {}, 401, "limited")[0] is ok


def test_a_limit_that_answers_503_is_reported():
    ok, detail = cd._limited([401, 401, 503], "sign-in attempts")
    assert not ok and "429" in detail


def test_a_separate_api_is_checked_at_its_own_address(proxy, monkeypatch):
    _, base = proxy
    seen = []
    for name in ("check_tls", "check_http_redirect", "check_headers", "check_private_paths", "check_api_reachable",
                 "check_api_headers", "check_docs_hidden", "check_upload_limit", "check_rate_limit",
                 "check_match_rate_limit"):
        monkeypatch.setattr(cd, name, lambda b, n=name: seen.append((n, b)) or cd.Result(n, True, ""))
    cd.run("https://site.example", "https://api.example")
    site_checks = {n for n, b in seen if b == "https://site.example"}
    api_checks = {n for n, b in seen if b == "https://api.example"}
    assert site_checks == {"check_tls", "check_http_redirect", "check_headers", "check_private_paths"}
    assert {"check_api_headers", "check_rate_limit", "check_match_rate_limit", "check_upload_limit",
            "check_docs_hidden", "check_tls"} <= api_checks


@pytest.mark.parametrize("argv", [["http://skillbridge.example.org"], ["--api-url", "http://api.example.org"], []])
def test_only_https_addresses_are_accepted(capsys, argv):
    with pytest.raises(SystemExit):
        cd.main(argv)
    assert "https://" in capsys.readouterr().err


# ---------- against the real app ----------

@pytest.fixture
def serve(test_database, monkeypatch):
    """Start the app itself on a local port with rate limits on. Returns its address."""
    settings = get_settings()
    monkeypatch.setattr(settings, "rate_limit_enabled", True)
    servers = []

    def _serve(trusted_proxy_hops: int, uvicorn_trusts_forwarded: bool, client_ip_header: str = "") -> str:
        monkeypatch.setattr(settings, "trusted_proxy_hops", trusted_proxy_hops)
        monkeypatch.setattr(settings, "client_ip_header", client_ip_header)
        limiter.reset()
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        # proxy_headers=True with this client's address trusted is what "--forwarded-allow-ips '*'" does.
        config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning",
                                proxy_headers=uvicorn_trusts_forwarded, forwarded_allow_ips="127.0.0.1")
        server = uvicorn.Server(config)
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            time.sleep(0.05)
        servers.append((server, thread))
        return f"http://127.0.0.1:{port}"

    yield _serve
    for server, thread in servers:
        server.should_exit = True
        thread.join(5)


def test_the_real_app_passes_the_api_checks(serve):
    base = serve(trusted_proxy_hops=0, uvicorn_trusts_forwarded=False)  # no proxy in front
    for check in (cd.check_api_reachable, cd.check_api_headers, cd.check_upload_limit,
                  cd.check_rate_limit, cd.check_match_rate_limit):
        result = check(base)
        assert result.ok, (result.name, result.detail)


@pytest.mark.parametrize("hops, uvicorn_trusts, header", [(1, False, ""), (0, True, ""), (0, False, "CF-Connecting-IP")],
                         ids=["one hop too many", "uvicorn trusts every forwarded address",
                              "an edge header with no edge in front"])
@pytest.mark.parametrize("check", [cd.check_rate_limit, cd.check_match_rate_limit])
def test_trusting_a_client_written_address_is_caught(serve, check, hops, uvicorn_trusts, header):
    # No proxy in front, yet a header the client wrote itself decides its address.
    result = check(serve(trusted_proxy_hops=hops, uvicorn_trusts_forwarded=uvicorn_trusts, client_ip_header=header))
    assert not result.ok and "CLIENT_IP_HEADER" in result.detail
