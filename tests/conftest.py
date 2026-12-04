"""Shared pytest fixtures."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from app.core.db import get_session
from app.main import create_app

# Register every table in SQLModel.metadata (same reason as in migrations/env.py).
from app.modules.applications import models as _applications  # noqa: F401
from app.modules.catalog import models as _catalog  # noqa: F401
from app.modules.companies import models as _companies  # noqa: F401


@pytest.fixture
def session():
    """A fresh in-memory SQLite database with all tables, per test."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(session):
    """HTTP client for the app, wired to the same in-memory test database."""
    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as test_client:
        yield test_client
