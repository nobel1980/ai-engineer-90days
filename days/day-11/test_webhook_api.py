import json

from fastapi.testclient import TestClient
from security import WEBHOOK_VERIFY_TOKEN, compute_hub_signature
from webhook_api import PROCESSED_EVENTS, app

client = TestClient(app)


def setup_function() -> None:
    PROCESSED_EVENTS.clear()


def test_meta_webhook_get_challenge_handshake() -> None:
    ok = client.get(
        "/webhooks/meta",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": WEBHOOK_VERIFY_TOKEN,
            "hub.challenge": "1158201444",
        },
    )
    assert ok.status_code == 200
    assert ok.text == "1158201444"

    bad = client.get(
        "/webhooks/meta",
        params={
            "hub.mode": "subscribe",
            "hub.verify_token": "wrong-token",
            "hub.challenge": "1158201444",
        },
    )
    assert bad.status_code == 403


def test_webhook_rejects_missing_or_tampered_hmac_signature() -> None:
    body = json.dumps({"entry": []}).encode("utf-8")

    no_sig = client.post("/webhooks/meta", content=body)
    assert no_sig.status_code == 401

    bad_sig = client.post(
        "/webhooks/meta",
        content=body,
        headers={"X-Hub-Signature-256": "sha256=deadbeef"},
    )
    assert bad_sig.status_code == 401
    assert len(PROCESSED_EVENTS) == 0


def test_valid_signed_webhook_runs_background_task_and_jwt_reads_events() -> None:
    payload = {
        "entry": [
            {
                "changes": [
                    {
                        "value": {
                            "messages": [
                                {
                                    "from": "8801711223344",
                                    "text": {"body": "Passport submitted"},
                                }
                            ]
                        }
                    }
                ]
            }
        ]
    }
    raw_bytes = json.dumps(payload).encode("utf-8")
    signature = compute_hub_signature(raw_bytes)

    # 1. Post signed webhook -> returns 200 immediately & runs BackgroundTask
    hook_res = client.post(
        "/webhooks/meta",
        content=raw_bytes,
        headers={
            "Content-Type": "application/json",
            "X-Hub-Signature-256": signature,
        },
    )
    assert hook_res.status_code == 200
    assert hook_res.json() == {"status": "accepted"}
    assert len(PROCESSED_EVENTS) == 1
    assert PROCESSED_EVENTS[0]["sender"] == "8801711223344"

    # 2. Unauthenticated GET /events is rejected (401/403)
    unauth_res = client.get("/events")
    assert unauth_res.status_code in (401, 403)

    # 3. Authenticate to get JWT and query /events
    token_res = client.post(
        "/auth/token",
        json={"username": "admin", "password": "secret123", "tenant_id": "agency_dhaka_01"},
    )
    assert token_res.status_code == 200
    token = token_res.json()["access_token"]

    events_res = client.get("/events", headers={"Authorization": f"Bearer {token}"})
    assert events_res.status_code == 200
    body = events_res.json()
    assert body["tenant_id"] == "agency_dhaka_01"
    assert body["count"] == 1
    assert body["events"][0]["text"] == "Passport submitted"
