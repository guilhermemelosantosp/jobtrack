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


def form_payload(session, **overrides) -> dict[str, str]:
    """What the browser sends: every field as text, blanks included."""
    seed_catalog(session)
    area = session.exec(select(Area).where(Area.name == "Infraestrutura")).one()
    platform = session.exec(select(Platform).where(Platform.name == "Gupy")).one()
    data = {
        "job_title": "Analista de TI I",
        "company_name": "Foresea",
        "area_id": str(area.id),
        "platform_id": str(platform.id),
        "job_url": "",
        "applied_at": "",
        "location": "Macaé - RJ",
        "work_mode": "",
        "seniority": "",
        "notes": "",
    }
    data.update(overrides)
    return data


def test_new_form_lists_areas_and_platforms(client, session):
    seed_catalog(session)

    html = client.get("/applications/new").text

    assert "Nova candidatura" in html
    assert "Gupy" in html
    assert "Infraestrutura" in html


def test_create_redirects_to_detail_with_history(client, session):
    response = client.post("/applications/new", data=form_payload(session), follow_redirects=False)

    assert response.status_code == 303
    detail = client.get(response.headers["location"]).text
    assert "Analista de TI I" in detail
    assert "Macaé - RJ" in detail
    assert "Inscrito" in detail


def test_invalid_form_shows_errors_and_keeps_values(client, session):
    response = client.post("/applications/new", data=form_payload(session, job_title=""))

    assert response.status_code == 422
    assert "Campo obrigatório." in response.text
    assert 'value="Foresea"' in response.text


def test_duplicate_url_links_to_existing_application(client, session):
    url = "https://foresea.gupy.io/jobs/123"
    first = client.post(
        "/applications/new", data=form_payload(session, job_url=url), follow_redirects=False
    )

    response = client.post("/applications/new", data=form_payload(session, job_url=url))

    assert response.status_code == 409
    assert f'href="{first.headers["location"]}"' in response.text
