"""Shared pytest fixtures."""

import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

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
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
