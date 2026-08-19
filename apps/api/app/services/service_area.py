"""ZIP-based service area. Extensible geo_model is stored but ZIP is the v1 authority."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ServiceArea, ServiceAreaRule


async def check_service_area(session: AsyncSession, organization_id: UUID, zip_code: str) -> dict:
    zip_code = "".join(ch for ch in zip_code if ch.isdigit())[:5]
    if len(zip_code) != 5:
        return {"status": "invalid", "covered": False, "reason": "invalid_zip"}

    rules = (
        await session.scalars(
            select(ServiceAreaRule).where(ServiceAreaRule.organization_id == organization_id)
        )
    ).all()
    if not rules:
        return {"status": "unavailable", "covered": False, "reason": "no_service_area_configured"}

    included = {
        rule.zip_code
        for rule in rules
        if rule.rule_type == "include_zip" and rule.zip_code
    }
    excluded = {
        rule.zip_code
        for rule in rules
        if rule.rule_type == "exclude_zip" and rule.zip_code
    }
    if zip_code in excluded:
        return {"status": "confirmed", "covered": False}
    if zip_code in included:
        return {"status": "confirmed", "covered": True}
    return {"status": "confirmed", "covered": False}
