from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_db_reports_not_configured(monkeypatch):
    from app.api.routes import health
    from app.core.database import DatabaseNotConfiguredError

    def no_db():
        raise DatabaseNotConfiguredError("not set")

    monkeypatch.setattr(health, "get_engine", no_db)
    response = client.get("/health/db")
    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "not configured"}


def test_health_db_reports_unreachable(monkeypatch):
    from sqlalchemy import create_engine

    from app.api.routes import health

    # Nothing listens on this port, so connecting fails.
    bad_engine = create_engine("postgresql+psycopg://u:p@127.0.0.1:59999/x")
    monkeypatch.setattr(health, "get_engine", lambda: bad_engine)
    response = client.get("/health/db")
    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unreachable"}
