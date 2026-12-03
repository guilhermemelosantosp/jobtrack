"""Database engine and health check."""

import logging
from functools import lru_cache

from sqlalchemy import Engine, text
from sqlmodel import create_engine

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().sqlalchemy_url, pool_pre_ping=True)


def check_database(engine: Engine) -> bool:
    """Return True when the database answers a trivial query."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:
        logger.warning("Database check failed: %s", exc)
        return False
    return True
