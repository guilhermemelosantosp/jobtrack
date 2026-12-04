from app.modules.catalog.seed import PLATFORMS, seed_catalog


def test_list_platforms_returns_seeded_platforms_in_order(client, session):
    seed_catalog(session)

    response = client.get("/api/v1/platforms")

    assert response.status_code == 200
    names = [p["name"] for p in response.json()]
    assert names == [name for name, _url in PLATFORMS]
