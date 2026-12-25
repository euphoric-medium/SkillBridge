"""Security headers on API responses: present on every kind of answer, HSTS only when deployed."""

import pytest
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from app import main as app_main
from app.core.config import get_settings
from app.core.security_headers import CONTENT_SECURITY_POLICY, SecurityHeadersMiddleware
from tests.test_deployment import deployed, no_env_file, schema_is_current  # noqa: F401

ORIGIN = "http://localhost:5173"
EXPECTED = {
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "cache-control": "no-store",
    "content-security-policy": CONTENT_SECURITY_POLICY.decode(),
    "x-frame-options": "DENY",
}


def assert_secure(response):
    for name, value in EXPECTED.items():
        assert response.headers.get(name) == value, (name, response.status_code)


@pytest.fixture
def raw_client():
    return TestClient(app_main.app)


def test_ordinary_responses_have_the_headers(raw_client):
    assert_secure(raw_client.get("/health"))
    assert_secure(raw_client.get("/api/v1/users/me"))       # 401
    assert_secure(raw_client.get("/api/v1/no-such-route"))  # 404


def test_error_responses_from_the_middleware_have_them_too(raw_client):
    too_large = raw_client.post("/api/v1/resumes", content=b"x" * (get_settings().resume_max_size_bytes + 2 * 2**20),
                                headers={"Content-Type": "application/octet-stream"})
    assert too_large.status_code == 413
    assert_secure(too_large)


def test_cors_answers_keep_working_and_have_the_headers(raw_client):
    preflight = raw_client.options("/api/v1/auth/login", headers={
        "Origin": ORIGIN, "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type"})
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == ORIGIN
    assert_secure(preflight)
    response = raw_client.get("/api/v1/users/me", headers={"Origin": ORIGIN})
    assert response.headers["access-control-allow-origin"] == ORIGIN


def test_no_hsts_in_development(raw_client):
    assert "strict-transport-security" not in raw_client.get("/health").headers


def test_hsts_when_deployed(monkeypatch):
    monkeypatch.setattr(app_main, "get_settings", lambda: deployed())
    response = TestClient(app_main.create_app()).get("/health")
    assert response.headers["strict-transport-security"] == "max-age=31536000"
    assert_secure(response)


def test_a_header_a_route_sets_itself_is_kept():
    app = FastAPI()
    app.add_middleware(SecurityHeadersMiddleware, hsts=False)

    @app.get("/cached")
    def cached():
        return JSONResponse({"ok": True}, headers={"Cache-Control": "public, max-age=60"})

    response = TestClient(app).get("/cached")
    assert response.headers["cache-control"] == "public, max-age=60"
    assert response.headers.get_list("cache-control") == ["public, max-age=60"]  # not sent twice


def test_the_development_docs_pages_can_still_load_their_scripts(raw_client):
    response = raw_client.get("/docs")
    if response.status_code == 404:
        pytest.skip("API docs are off in this environment")
    assert "content-security-policy" not in response.headers
    assert response.headers["x-content-type-options"] == "nosniff"
