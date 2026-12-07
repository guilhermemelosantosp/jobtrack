from datetime import date

import pytest
from sqlmodel import select

from app.modules.applications import service
from app.modules.applications.models import ApplicationStatus, StatusEvent
from app.modules.applications.schemas import ApplicationCreate, ApplicationUpdate
from app.modules.catalog.models import Area, Platform
from app.modules.catalog.seed import seed_catalog
from app.modules.companies.models import Company


def make_data(session, **overrides) -> ApplicationCreate:
    """Valid input for the real example from the spec: 'Analista de TI I — Foresea — Gupy'."""
    seed_catalog(session)  # idempotent: safe to call in every test
    area = session.exec(select(Area).where(Area.name == "Infraestrutura")).one()
    platform = session.exec(select(Platform).where(Platform.name == "Gupy")).one()
    values = {
        "job_title": "Analista de TI I",
        "company_name": "Foresea",
        "area_id": area.id,
        "platform_id": platform.id,
        "job_url": "https://foresea.gupy.io/jobs/123",
    }
    values.update(overrides)
    return ApplicationCreate(**values)


def test_create_application_creates_first_status_event(session):
    application = service.create_application(session, make_data(session))

    events = service.list_status_events(session, application.id)
    assert application.status == ApplicationStatus.applied
    assert len(events) == 1
    assert events[0].from_status is None
    assert events[0].to_status == ApplicationStatus.applied


def test_applied_at_defaults_to_today_in_app_timezone(session, monkeypatch):
    monkeypatch.setattr(service, "today", lambda: date(2026, 12, 3))

    application = service.create_application(session, make_data(session))

    assert application.applied_at == date(2026, 12, 3)


def test_company_is_reused_case_insensitively(session):
    service.create_application(session, make_data(session, job_url=None))
    service.create_application(session, make_data(session, company_name="FORESEA", job_url=None))

    assert len(session.exec(select(Company)).all()) == 1


def test_duplicate_job_url_points_to_existing_application(session):
    first = service.create_application(session, make_data(session))

    with pytest.raises(service.DuplicateJobUrlError) as error:
        service.create_application(session, make_data(session, job_title="Outra vaga"))

    assert error.value.existing_id == first.id


def test_unknown_area_is_rejected(session):
    with pytest.raises(service.InvalidReferenceError):
        service.create_application(session, make_data(session, area_id=9999))


def test_update_keeps_own_url_and_changes_fields(session):
    application = service.create_application(session, make_data(session))
    changes = make_data(session, job_title="Analista de TI II", location="São Paulo - SP")

    updated = service.update_application(
        session, application.id, ApplicationUpdate(**changes.model_dump())
    )

    assert updated.job_title == "Analista de TI II"
    assert updated.location == "São Paulo - SP"


def test_delete_removes_application_and_its_history(session):
    application = service.create_application(session, make_data(session))

    service.delete_application(session, application.id)

    with pytest.raises(service.ApplicationNotFoundError):
        service.get_application(session, application.id)
    assert session.exec(select(StatusEvent)).all() == []


def test_list_returns_most_recent_first(session):
    older = service.create_application(
        session, make_data(session, job_url=None, applied_at="2026-11-01")
    )
    newer = service.create_application(
        session, make_data(session, job_url=None, applied_at="2026-12-01")
    )

    assert [a.id for a in service.list_applications(session)] == [newer.id, older.id]
