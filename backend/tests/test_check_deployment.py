"""tools/check_deployment.py, run against two local stand-in proxies: one set up
as docs/DEPLOYMENT.md says, one with nothing set up. (HTTPS itself can only be
checked against the real site.)"""

import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from tools import check_deployment as cd

INDEX = b"<!doctype html><div id=root></div>"


def make_handler(configured: bool):
    attempts = {"login": 0}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def _send(self, status, body=b"", headers=()):
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            if configured:
                self.send_header("X-Content-Type-Options", "nosniff")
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
            if self.path == "/api/v1/auth/login":
                attempts["login"] += 1
                limited = configured and attempts["login"] > 5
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


@pytest.mark.parametrize("check", [cd.check_headers, cd.check_private_paths, cd.check_docs_hidden,
                                   cd.check_upload_limit, cd.check_rate_limit])
def test_each_check_passes_only_when_the_proxy_is_set_up(proxy, check):
    configured, base = proxy
    result = check(base)
    assert result.ok is configured, result.detail


def test_the_api_check_needs_the_api_behind_the_proxy(proxy):
    _, base = proxy
    assert cd.check_api_reachable(base).ok


def test_only_an_https_address_is_accepted(capsys):
    with pytest.raises(SystemExit):
        cd.main(["http://skillbridge.example.org"])
    assert "https://" in capsys.readouterr().err
