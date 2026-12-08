from sqlmodel import select

from app.modules.catalog.models import Area, Platform
from app.modules.catalog.seed import seed_catalog


def payload(session, **overrides) -> dict:
    seed_catalog(session)
    area = session.exec(select(Area).where(Area.name == "Infraestrutura")).one()
    platform = session.exec(select(Platform).where(Platform.name == "Gupy")).one()
    body = {
        "job_title": "Analista de TI I",
        "company_name": "Foresea",
        "area_id": area.id,
        "platform_id": platform.id,
        "job_url": "https://foresea.gupy.io/jobs/123",
    }
    body.update(overrides)
    return body


def test_create_then_get_application(client, session):
    created = client.post("/api/v1/applications", json=payload(session))

    assert created.status_code == 201
    application_id = created.json()["id"]
    fetched = client.get(f"/api/v1/applications/{application_id}")
    assert fetched.status_code == 200
    assert fetched.json()["status"] == "applied"


def test_duplicate_url_returns_409_with_existing_id(client, session):
    first = client.post("/api/v1/applications", json=payload(session)).json()

    response = client.post("/api/v1/applications", json=payload(session, job_title="Outra"))

    assert response.status_code == 409
    assert response.json()["existing_id"] == first["id"]


def test_invalid_url_returns_422(client, session):
    response = client.post("/api/v1/applications", json=payload(session, job_url="gupy 123"))

    assert response.status_code == 422


def test_unknown_application_returns_404(client):
    assert client.get("/api/v1/applications/9999").status_code == 404


def test_delete_returns_204_then_404(client, session):
    application_id = client.post("/api/v1/applications", json=payload(session)).json()["id"]

    assert client.delete(f"/api/v1/applications/{application_id}").status_code == 204
    assert client.get(f"/api/v1/applications/{application_id}").status_code == 404


def test_events_endpoint_shows_initial_event(client, session):
    application_id = client.post("/api/v1/applications", json=payload(session)).json()["id"]

    events = client.get(f"/api/v1/applications/{application_id}/events").json()

    assert [(e["from_status"], e["to_status"]) for e in events] == [(None, "applied")]


def test_change_status_returns_updated_application(client, session):
    application_id = client.post("/api/v1/applications", json=payload(session)).json()["id"]

    response = client.post(
        f"/api/v1/applications/{application_id}/status",
        json={"status": "interview", "note": "Entrevista com RH"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "interview"
    events = client.get(f"/api/v1/applications/{application_id}/events").json()
    assert (events[-1]["from_status"], events[-1]["to_status"]) == ("applied", "interview")
    assert events[-1]["note"] == "Entrevista com RH"


def test_change_to_same_status_returns_409(client, session):
    application_id = client.post("/api/v1/applications", json=payload(session)).json()["id"]

    response = client.post(
        f"/api/v1/applications/{application_id}/status", json={"status": "applied"}
    )

    assert response.status_code == 409


def test_unknown_status_returns_422(client, session):
    application_id = client.post("/api/v1/applications", json=payload(session)).json()["id"]

    response = client.post(
        f"/api/v1/applications/{application_id}/status", json={"status": "aprovado"}
    )

    assert response.status_code == 422


def test_change_status_of_unknown_application_returns_404(client):
    response = client.post("/api/v1/applications/9999/status", json={"status": "offer"})

    assert response.status_code == 404
