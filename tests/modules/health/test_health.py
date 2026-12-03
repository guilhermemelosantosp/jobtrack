from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool
from sqlmodel import create_engine

from app.core.db import check_database, get_engine
from app.main import create_app


class BrokenEngine:
    """Fake engine whose connections always fail."""

    def connect(self):
        raise OSError("database is down")


def make_client(engine) -> TestClient:
    app = create_app()
    app.dependency_overrides[get_engine] = lambda: engine
    return TestClient(app)


def sqlite_engine():
    return create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )


def test_health_returns_ok():
    client = make_client(sqlite_engine())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_ok_when_database_reachable():
    client = make_client(sqlite_engine())

    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_ready_503_when_database_down():
    client = make_client(BrokenEngine())

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json()["database"] == "error"


def test_check_database_false_for_broken_engine():
    assert check_database(BrokenEngine()) is False
