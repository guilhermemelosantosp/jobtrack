from sqlmodel import select

from app.modules.applications import service
from app.modules.applications.schemas import ApplicationCreate
from app.modules.catalog.models import Area, Platform
from app.modules.catalog.seed import seed_catalog


def create(session, **overrides):
    seed_catalog(session)
    area = session.exec(select(Area).where(Area.name == "Infraestrutura")).one()
    platform = session.exec(select(Platform).where(Platform.name == "Gupy")).one()
    values = {
        "job_title": "Analista de TI I",
        "company_name": "Foresea",
        "area_id": area.id,
        "platform_id": platform.id,
    }
    values.update(overrides)
    return service.create_application(session, ApplicationCreate(**values))


def test_list_page_shows_empty_state(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "Nenhuma candidatura cadastrada" in response.text


def test_list_page_shows_names_and_portuguese_status(client, session):
    create(session, applied_at="2026-12-03")

    html = client.get("/").text

    assert "Analista de TI I" in html
    assert "Foresea" in html
    assert "Gupy" in html
    assert "Inscrito" in html
    assert "03/12/2026" in html


def test_list_page_escapes_html_in_user_input(client, session):
    create(session, job_title="<script>alert('xss')</script>")

    html = client.get("/").text

    assert "<script>alert('xss')</script>" not in html
    assert "&lt;script&gt;" in html
