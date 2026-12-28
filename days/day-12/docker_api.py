import os
from typing import Any

import redis
from fastapi import FastAPI, HTTPException, status
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://erp_user:erp_pass@postgres:5432/manpower_erp",
)
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")

app = FastAPI(title="Containerized FastAPI + Postgres + Redis Service", version="0.1.0")


def check_postgres() -> bool:
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
    finally:
        engine.dispose()


def check_redis() -> bool:
    client = redis.Redis.from_url(REDIS_URL, socket_connect_timeout=2)
    try:
        return bool(client.ping())
    except Exception:
        return False
    finally:
        client.close()


@app.get("/health")
def health() -> dict[str, Any]:
    pg_ok = check_postgres()
    redis_ok = check_redis()
    if not (pg_ok and redis_ok):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"postgres": pg_ok, "redis": redis_ok},
        )
    return {"status": "healthy", "postgres": True, "redis": True}


@app.post("/cache/{key}")
def set_cache(key: str, value: str, ttl_seconds: int = 300) -> dict[str, Any]:
    client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    try:
        client.setex(key, ttl_seconds, value)
        return {"key": key, "value": value, "ttl_seconds": ttl_seconds}
    finally:
        client.close()


@app.get("/cache/{key}")
def get_cache(key: str) -> dict[str, Any]:
    client = redis.Redis.from_url(REDIS_URL, decode_responses=True)
    try:
        val = client.get(key)
        if val is None:
            raise HTTPException(status_code=404, detail=f"Key '{key}' not found")
        return {"key": key, "value": val}
    finally:
        client.close()
