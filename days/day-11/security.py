import hashlib
import hmac
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

JWT_SECRET = "dev-only-secret-change-in-prod-32bytes"
JWT_ALGORITHM = "HS256"
WEBHOOK_APP_SECRET = "meta_app_secret_key_for_hmac_verification"
WEBHOOK_VERIFY_TOKEN = "omnitrix_verify_token_2026"

bearer_scheme = HTTPBearer()


def create_access_token(
    subject: str,
    tenant_id: str,
    expires_minutes: int = 60,
) -> str:
    """Mint a signed HS256 JWT carrying user subject and tenant scope."""
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "tenant_id": tenant_id,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def get_current_claims(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict[str, Any]:
    """FastAPI dependency validating Bearer JWT tokens."""
    token = credentials.credentials
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
        ) from exc


def compute_hub_signature(raw_body: bytes, secret: str = WEBHOOK_APP_SECRET) -> str:
    """Compute Meta-compatible X-Hub-Signature-256 header value."""
    digest = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return f"sha256={digest}"


def verify_hub_signature(
    raw_body: bytes,
    signature_header: str | None,
    secret: str = WEBHOOK_APP_SECRET,
) -> bool:
    """Constant-time HMAC-SHA256 verification preventing timing attacks."""
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = compute_hub_signature(raw_body, secret)
    return hmac.compare_digest(expected, signature_header)
