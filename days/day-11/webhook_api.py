import json
import logging
from datetime import UTC, datetime
from typing import Any

from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query, Request, status
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from security import (
    WEBHOOK_VERIFY_TOKEN,
    create_access_token,
    get_current_claims,
    verify_hub_signature,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("day11_webhook")

app = FastAPI(title="Signed Webhook & JWT Auth Service", version="0.1.0")

# In-memory processed event store for verifying BackgroundTasks execution
PROCESSED_EVENTS: list[dict[str, Any]] = []


class TokenRequest(BaseModel):
    username: str
    password: str
    tenant_id: str = "agency_dhaka_01"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


def process_webhook_event_async(event_payload: dict[str, Any]) -> None:
    """Background worker simulating async AI triage or queue dispatch after HTTP 200."""
    entries = event_payload.get("entry", [])
    message_text = ""
    sender = "unknown"

    if entries:
        changes = entries[0].get("changes", [])
        value = changes[0].get("value", {}) if changes else {}
        messages = value.get("messages", [])
        if messages:
            sender = messages[0].get("from", "unknown")
            message_text = messages[0].get("text", {}).get("body", "")

    record = {
        "sender": sender,
        "text": message_text,
        "processed_at": datetime.now(UTC).isoformat(),
    }
    PROCESSED_EVENTS.append(record)
    logger.info("Background task processed inbound message from %s: %s", sender, message_text)


@app.post("/auth/token", response_model=TokenResponse)
def issue_token(payload: TokenRequest) -> TokenResponse:
    """Issue a JWT token for authenticated staff/services."""
    if payload.username != "admin" or payload.password != "secret123":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
        )
    token = create_access_token(subject=payload.username, tenant_id=payload.tenant_id)
    return TokenResponse(access_token=token)


@app.get("/webhooks/meta", response_class=PlainTextResponse)
def verify_meta_webhook(
    hub_mode: str = Query(alias="hub.mode"),
    hub_verify_token: str = Query(alias="hub.verify_token"),
    hub_challenge: str = Query(alias="hub.challenge"),
) -> str:
    """Meta Cloud API GET challenge handshake."""
    if hub_mode == "subscribe" and hub_verify_token == WEBHOOK_VERIFY_TOKEN:
        return hub_challenge
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Webhook verification failed")


@app.post("/webhooks/meta", status_code=status.HTTP_200_OK)
async def receive_meta_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_hub_signature_256: str | None = Header(default=None),
) -> dict[str, str]:
    """Verify HMAC-SHA256 signature on raw body, then queue processing in BackgroundTasks."""
    raw_body = await request.body()

    if not verify_hub_signature(raw_body, x_hub_signature_256):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid X-Hub-Signature-256 signature",
        )

    payload = json.loads(raw_body.decode("utf-8"))
    background_tasks.add_task(process_webhook_event_async, payload)
    return {"status": "accepted"}


@app.get("/events")
def list_processed_events(
    claims: dict[str, Any] = Depends(get_current_claims),
) -> dict[str, Any]:
    """JWT-protected admin endpoint returning background-processed webhook events."""
    return {
        "requested_by": claims["sub"],
        "tenant_id": claims["tenant_id"],
        "count": len(PROCESSED_EVENTS),
        "events": PROCESSED_EVENTS,
    }
