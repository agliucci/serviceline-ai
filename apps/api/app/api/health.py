from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.branding import as_dict
from app.core.config import get_settings
from app.db.session import get_db

router = APIRouter(tags=["health"])


@router.get("/health")
@router.get("/health/live")
async def live() -> dict:
    return {"status": "ok", "version": get_settings().release_version, "branding": as_dict()}


@router.get("/health/ready")
async def ready(db: AsyncSession = Depends(get_db)) -> dict:
    await db.execute(text("SELECT 1"))
    redis_ok = True
    try:
        import redis.asyncio as redis

        client = redis.from_url(get_settings().redis_url)
        await client.ping()
        await client.aclose()
    except Exception:
        redis_ok = False
    status = "ok" if redis_ok else "degraded"
    return {
        "status": status,
        "database": True,
        "redis": redis_ok,
        "checked_at": datetime.now(UTC).isoformat(),
    }
