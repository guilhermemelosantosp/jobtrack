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
        "location": "São Paulo - SP",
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
    assert "São Paulo - SP" in detail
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


def test_edit_form_is_prefilled(client, session):
    application = create(session, applied_at="2026-12-03")

    html = client.get(f"/applications/{application.id}/edit").text

    assert "Editar candidatura" in html
    assert 'value="Analista de TI I"' in html
    assert 'value="Foresea"' in html
    assert 'value="2026-12-03"' in html


def test_edit_updates_and_redirects_to_detail(client, session):
    application = create(session)
    data = form_payload(session, job_title="Analista de TI II")

    response = client.post(
        f"/applications/{application.id}/edit", data=data, follow_redirects=False
    )

    assert response.status_code == 303
    assert response.headers["location"] == f"/applications/{application.id}"
    assert "Analista de TI II" in client.get(response.headers["location"]).text


def test_delete_removes_and_redirects_to_list(client, session):
    application = create(session)

    response = client.post(f"/applications/{application.id}/delete", follow_redirects=False)

    assert response.status_code == 303
    assert response.headers["location"] == "/"
    assert "Nenhuma candidatura cadastrada" in client.get("/").text


def test_delete_via_get_is_not_allowed(client, session):
    application = create(session)

    response = client.get(f"/applications/{application.id}/delete")

    assert response.status_code == 405
    assert client.get(f"/applications/{application.id}").status_code == 200


def test_status_change_without_htmx_redirects_to_detail(client, session):
    application = create(session)

    response = client.post(
        f"/applications/{application.id}/status",
        data={"status": "interview", "note": "RH dia 05/12"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    detail = client.get(response.headers["location"]).text
    assert "Entrevista" in detail
    assert "RH dia 05/12" in detail


def test_status_change_with_htmx_returns_only_the_panel(client, session):
    application = create(session)

    response = client.post(
        f"/applications/{application.id}/status",
        data={"status": "interview"},
        headers={"HX-Request": "true"},
    )

    assert response.status_code == 200
    assert 'id="status-panel"' in response.text
    assert "<html" not in response.text
    assert "Inscrito → " in response.text


def test_same_status_with_htmx_shows_message(client, session):
    application = create(session)

    response = client.post(
        f"/applications/{application.id}/status",
        data={"status": "applied"},
        headers={"HX-Request": "true"},
    )

    assert response.status_code == 200
    assert "já está com este status" in response.text


def test_same_status_without_htmx_returns_409(client, session):
    application = create(session)

    response = client.post(f"/applications/{application.id}/status", data={"status": "applied"})

    assert response.status_code == 409
    assert "já está com este status" in response.text


def area_id(session, name):
    return session.exec(select(Area).where(Area.name == name)).one().id


def test_list_filters_by_query_string(client, session):
    create(session)
    create(session, job_title="Vaga DevOps", area_id=area_id(session, "DevOps"))

    html = client.get(f"/?area_id={area_id(session, 'Infraestrutura')}").text

    assert "Analista de TI I" in html
    assert "Vaga DevOps" not in html
    assert "encontrada(s) com os filtros" in html


def test_list_cells_link_to_filters(client, session):
    application = create(session)

    html = client.get("/").text

    assert f'href="/?area_id={application.area_id}"' in html
    assert f'href="/?platform_id={application.platform_id}"' in html


def test_filter_links_accumulate(client, session):
    application = create(session)

    html = client.get(f"/?area_id={application.area_id}").text

    expected = f'href="/?area_id={application.area_id}&amp;platform_id={application.platform_id}"'
    assert expected in html


def test_invalid_filter_shows_message_and_all_applications(client, session):
    create(session)

    response = client.get("/?month=novembro")

    assert response.status_code == 200
    assert "Filtro inválido" in response.text
    assert "Analista de TI I" in response.text


def test_filters_without_results_show_specific_message(client, session):
    create(session, applied_at="2026-12-03")

    html = client.get("/?month=2026-01").text

    assert "Nenhuma candidatura com esses filtros" in html


def test_filter_bar_shows_active_filters(client, session):
    application = create(session)

    html = client.get(f"/?platform_id={application.platform_id}&month=2026-12").text

    assert f'<option value="{application.platform_id}" selected>' in html
    assert 'value="2026-12"' in html
