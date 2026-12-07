"""Time helpers that respect the application's timezone."""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from app.core.config import get_settings


def today() -> date:
    """Current date in the configured timezone (not the container's UTC)."""
    return datetime.now(ZoneInfo(get_settings().app_timezone)).date()


def to_local(value: datetime) -> datetime:
    """Convert a stored timestamp to the app's timezone. Naive values are treated as UTC."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(ZoneInfo(get_settings().app_timezone))
