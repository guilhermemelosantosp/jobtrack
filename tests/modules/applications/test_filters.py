import pytest
from pydantic import ValidationError
from sqlmodel import select

from app.modules.applications import service
from app.modules.applications.models import ApplicationStatus
from app.modules.applications.schemas import ApplicationCreate, ApplicationFilters
from app.modules.catalog.models import Area, Platform
from app.modules.catalog.seed import seed_catalog


def ids(session, area_name="Infraestrutura", platform_name="Gupy"):
    seed_catalog(session)
    area = session.exec(select(Area).where(Area.name == area_name)).one()
    platform = session.exec(select(Platform).where(Platform.name == platform_name)).one()
    return area.id, platform.id


def add(session, applied_at, area="Infraestrutura", platform="Gupy"):
    area_id, platform_id = ids(session, area, platform)
    data = ApplicationCreate(
        job_title="Analista de TI I",
        company_name="Foresea",
        area_id=area_id,
        platform_id=platform_id,
        applied_at=applied_at,
    )
    return service.create_application(session, data)


def test_infra_on_gupy_in_november(session):
    target = add(session, "2026-11-10")
    add(session, "2026-12-02")
    add(session, "2026-11-12", area="DevOps")
    add(session, "2026-11-15", platform="LinkedIn")
    infra, gupy = ids(session)

    filters = ApplicationFilters(area_id=infra, platform_id=gupy, month="2026-11")
    result = service.list_applications(session, filters)

    assert [a.id for a in result] == [target.id]


def test_filter_by_status(session):
    first = add(session, "2026-11-10")
    add(session, "2026-11-11")
    service.change_status(session, first.id, ApplicationStatus.interview)

    result = service.list_applications(session, ApplicationFilters(status="interview"))

    assert [a.id for a in result] == [first.id]


def test_month_filter_handles_year_change(session):
    december = add(session, "2026-12-31")
    add(session, "2027-01-01")

    result = service.list_applications(session, ApplicationFilters(month="2026-12"))

    assert [a.id for a in result] == [december.id]


def test_without_filters_returns_everything(session):
    add(session, "2026-11-10")
    add(session, "2026-12-02")

    assert len(service.list_applications(session)) == 2
    assert len(service.list_applications(session, ApplicationFilters())) == 2


def test_blank_filters_are_ignored_and_bad_month_is_rejected():
    blank = ApplicationFilters(status="", area_id="", month="")

    assert blank.model_dump(exclude_none=True) == {}
    with pytest.raises(ValidationError):
        ApplicationFilters(month="2026-13")


def test_api_accepts_filters_as_query_parameters(client, session):
    target = add(session, "2026-11-10")
    add(session, "2026-12-02")
    infra, gupy = ids(session)

    response = client.get(
        "/api/v1/applications",
        params={"area_id": infra, "platform_id": gupy, "month": "2026-11"},
    )

    assert response.status_code == 200
    assert [a["id"] for a in response.json()] == [target.id]


def test_api_rejects_invalid_month(client):
    response = client.get("/api/v1/applications", params={"month": "novembro"})

    assert response.status_code == 422
