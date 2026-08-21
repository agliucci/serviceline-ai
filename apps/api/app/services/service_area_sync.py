"""Persist onboarding ZIP lists into service_areas / service_area_rules."""

from __future__ import annotations

import re
from typing import Any
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Organization, ServiceArea, ServiceAreaRule

_ZIP_RE = re.compile(r"\b(\d{5})\b")


def parse_zip_codes(raw: object | None) -> list[str]:
    """Extract unique 5-digit ZIPs from a list, newline/comma text, or mixed blob."""
    found: list[str] = []
    seen: set[str] = set()

    def add(z: str) -> None:
        if z not in seen:
            seen.add(z)
            found.append(z)

    if raw is None:
        return found
    if isinstance(raw, (list, tuple, set)):
        for item in raw:
            for match in _ZIP_RE.findall(str(item)):
                add(match)
        return found
    for match in _ZIP_RE.findall(str(raw)):
        add(match)
    return found


async def sync_service_area_zips(
    db: AsyncSession,
    org: Organization,
    zip_codes: object | None,
    *,
    area_name: str = "Primary service area",
) -> dict[str, Any]:
    """Replace include_zip rules for the org's primary area with the given ZIP list."""
    zips = parse_zip_codes(zip_codes)
    area = await db.scalar(
        select(ServiceArea)
        .where(ServiceArea.organization_id == org.id)
        .order_by(ServiceArea.name.asc())
        .limit(1)
    )
    if area is None:
        area = ServiceArea(
            id=uuid4(),
            organization_id=org.id,
            name=area_name,
            geo_model="zip",
        )
        db.add(area)
        await db.flush()

    await db.execute(
        delete(ServiceAreaRule).where(
            ServiceAreaRule.organization_id == org.id,
            ServiceAreaRule.service_area_id == area.id,
            ServiceAreaRule.rule_type == "include_zip",
        )
    )
    for zip_code in zips:
        db.add(
            ServiceAreaRule(
                id=uuid4(),
                organization_id=org.id,
                service_area_id=area.id,
                rule_type="include_zip",
                zip_code=zip_code,
            )
        )
    await db.flush()
    return {"ok": True, "zip_count": len(zips), "service_area_id": str(area.id)}


async def sync_service_area_from_onboarding_state(
    db: AsyncSession, org: Organization, state: dict[str, Any] | None
) -> dict[str, Any] | None:
    step = (state or {}).get("service_area") or {}
    raw = step.get("zip_codes")
    if raw is None or raw == "" or raw == []:
        return None
    return await sync_service_area_zips(db, org, raw)
