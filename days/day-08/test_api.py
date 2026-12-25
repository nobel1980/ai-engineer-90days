from api import app
from fastapi.testclient import TestClient

client = TestClient(app)


def test_root_and_health() -> None:
    r_root = client.get("/")
    assert r_root.status_code == 200
    assert r_root.json()["docs"] == "/docs"

    r_health = client.get("/health")
    assert r_health.status_code == 200
    assert r_health.json() == {"status": "ok", "day": "08"}


def test_list_candidates_with_query_filters() -> None:
    response = client.get("/candidates", params={"trade": "welder", "country": "saudi_arabia"})
    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["items"][0]["name"] == "Rahim Uddin"


def test_get_candidate_found_and_not_found() -> None:
    ok = client.get("/candidates/101")
    assert ok.status_code == 200
    assert ok.json()["trade"] == "welder"

    missing = client.get("/candidates/999")
    assert missing.status_code == 404


def test_channel_status_validation() -> None:
    valid = client.get("/channels/whatsapp/status", params={"tenant_id": "agency_dhaka"})
    assert valid.status_code == 200
    assert valid.json() == {
        "tenant_id": "agency_dhaka",
        "channel": "whatsapp",
        "connected": True,
    }

    invalid = client.get("/channels/telegram/status")
    assert invalid.status_code == 400
