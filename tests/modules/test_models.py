from datetime import date

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine, select

from app.modules.applications.models import Application, ApplicationStatus
from app.modules.catalog.models import Area, Platform
from app.modules.companies.models import Company


@pytest.fixture
def session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_create_application_with_lookups(session):
    company = Company(name="Foresea")
    area = Area(name="Infraestrutura")
    platform = Platform(name="Gupy")
    session.add_all([company, area, platform])
    session.commit()

    application = Application(
        job_title="Analista de TI I",
        company_id=company.id,
        area_id=area.id,
        platform_id=platform.id,
        applied_at=date(2026, 12, 3),
    )
    session.add(application)
    session.commit()

    saved = session.exec(select(Application)).one()
    assert saved.id is not None
    assert saved.status == ApplicationStatus.applied
    assert saved.created_at is not None


def test_company_name_is_unique_case_insensitive(session):
    session.add(Company(name="Foresea"))
    session.commit()

    session.add(Company(name="FORESEA"))
    with pytest.raises(IntegrityError):
        session.commit()
