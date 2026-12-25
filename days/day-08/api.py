from typing import Any

from fastapi import FastAPI, HTTPException, Query

app = FastAPI(
    title="Omnichannel & Manpower ERP Starter API",
    version="0.1.0",
    description="Day 8: First FastAPI endpoints comparing Express/Laravel routing with Python.",
)

CANDIDATES: list[dict[str, Any]] = [
    {
        "id": 101,
        "name": "Rahim Uddin",
        "trade": "welder",
        "country": "saudi_arabia",
        "status": "verified",
    },
    {
        "id": 102,
        "name": "Karim Mia",
        "trade": "electrician",
        "country": "uae",
        "status": "medical_pending",
    },
    {"id": 103, "name": "Sajib Hasan", "trade": "welder", "country": "qatar", "status": "verified"},
    {
        "id": 104,
        "name": "Nusrat Jahan",
        "trade": "nurse",
        "country": "saudi_arabia",
        "status": "verified",
    },
]


# 1. Root welcome endpoint
@app.get("/")
def root() -> dict[str, str]:
    return {"service": "ai-engineer-90days-api", "docs": "/docs"}


# 2. Health check endpoint
@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok", "day": "08"}


# 3. Query parameters with optional filtering & pagination
@app.get("/candidates")
def list_candidates(
    trade: str | None = Query(default=None, description="Filter by trade (e.g., welder)"),
    country: str | None = Query(default=None, description="Filter by destination country"),
    limit: int = Query(default=10, ge=1, le=50),
) -> dict[str, Any]:
    results = CANDIDATES
    if trade:
        results = [c for c in results if c["trade"].lower() == trade.lower()]
    if country:
        results = [c for c in results if c["country"].lower() == country.lower()]
    return {"count": len(results[:limit]), "items": results[:limit]}


# 4. Typed path parameter + HTTPException (404)
@app.get("/candidates/{candidate_id}")
def get_candidate(candidate_id: int) -> dict[str, Any]:
    candidate = next((c for c in CANDIDATES if c["id"] == candidate_id), None)
    if candidate is None:
        raise HTTPException(status_code=404, detail=f"Candidate {candidate_id} not found")
    return candidate


# 5. Path + query parameter simulating channel routing check
@app.get("/channels/{channel_name}/status")
def channel_status(
    channel_name: str,
    tenant_id: str = Query(default="default_agency"),
) -> dict[str, Any]:
    supported = {"whatsapp", "messenger", "instagram", "web"}
    normalized = channel_name.lower()
    if normalized not in supported:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported channel '{channel_name}'. Allowed: {sorted(supported)}",
        )
    return {"tenant_id": tenant_id, "channel": normalized, "connected": True}
