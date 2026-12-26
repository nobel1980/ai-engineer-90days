from fastapi.testclient import TestClient
from validated_api import _DB, app

client = TestClient(app)


def setup_function() -> None:
    _DB.clear()


def test_health_endpoint_returns_settings() -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["tenant"] == "agency_dhaka_01"


def test_create_candidate_normalizes_phone_and_passport() -> None:
    payload = {
        "full_name": "  Rahim   Uddin ",
        "phone": "01711-223344",
        "passport_no": " a12345678 ",
        "age": 28,
        "trade": "Welder",
        "destination_country": "saudi_arabia",
        "expected_salary_bdt": 65000,
        "medical_cleared": True,
    }
    res = client.post("/candidates", json=payload)
    assert res.status_code == 201
    data = res.json()
    assert data["full_name"] == "Rahim Uddin"
    assert data["phone"] == "8801711223344"
    assert data["passport_no"] == "A12345678"
    assert data["trade"] == "welder"


def test_rejects_invalid_bd_phone_number() -> None:
    payload = {
        "full_name": "Karim Mia",
        "phone": "12345",
        "passport_no": "B9876543",
        "age": 25,
        "trade": "helper",
        "destination_country": "saudi_arabia",
        "expected_salary_bdt": 45000,
    }
    res = client.post("/candidates", json=payload)
    assert res.status_code == 422
    body = res.json()
    assert body["error"] == "validation_failed"
    assert "Bangladesh mobile number" in body["details"][0]["message"]


def test_rejects_underage_saudi_visa() -> None:
    payload = {
        "full_name": "Karim Mia",
        "phone": "01711223344",
        "passport_no": "B9876543",
        "age": 19,
        "trade": "helper",
        "destination_country": "saudi_arabia",
        "expected_salary_bdt": 45000,
    }
    res = client.post("/candidates", json=payload)
    assert res.status_code == 422
    assert "Minimum age for Saudi Arabia" in res.json()["details"][0]["message"]


def test_singapore_requires_medical_clearance() -> None:
    payload = {
        "full_name": "Sajib Hasan",
        "phone": "+8801811223344",
        "passport_no": "EB1234567",
        "age": 30,
        "trade": "fitter",
        "destination_country": "singapore",
        "expected_salary_bdt": 90000,
        "medical_cleared": False,
    }
    res = client.post("/candidates", json=payload)
    assert res.status_code == 422
    assert "medical_cleared=True" in res.json()["details"][0]["message"]
