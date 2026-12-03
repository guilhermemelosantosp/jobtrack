from sqlmodel import select

from app.modules.catalog.models import Area, Platform
from app.modules.catalog.seed import AREAS, PLATFORMS, seed_catalog


def test_seed_creates_all_platforms_and_areas(session):
    created = seed_catalog(session)

    assert created == {"platforms": len(PLATFORMS), "areas": len(AREAS)}
    names = set(session.exec(select(Platform.name)).all())
    assert {"Gupy", "LinkedIn", "Indicação"} <= names


def test_seed_is_idempotent(session):
    seed_catalog(session)

    created_again = seed_catalog(session)

    assert created_again == {"platforms": 0, "areas": 0}
    assert len(session.exec(select(Area)).all()) == len(AREAS)


def test_seed_keeps_user_added_entries(session):
    session.add(Platform(name="Remotar"))
    session.commit()

    seed_catalog(session)

    names = set(session.exec(select(Platform.name)).all())
    assert "Remotar" in names
    assert len(names) == len(PLATFORMS) + 1
