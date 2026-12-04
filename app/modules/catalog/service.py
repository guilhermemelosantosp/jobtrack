"""Read-only access to lookup tables."""

from sqlmodel import Session, select

from app.modules.catalog.models import Area, Platform


def list_platforms(session: Session) -> list[Platform]:
    return list(session.exec(select(Platform).order_by(Platform.id)).all())


def list_areas(session: Session) -> list[Area]:
    return list(session.exec(select(Area).order_by(Area.id)).all())
