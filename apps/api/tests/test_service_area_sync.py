"""Service area ZIP sync from onboarding."""

from __future__ import annotations

from uuid import uuid4

import pytest
from app.db.models import Organization, ServiceAreaRule
from app.db.session import get_session_factory
from app.services.service_area import check_service_area
from app.services.service_area_sync import parse_zip_codes, sync_service_area_zips
from sqlalchemy import select


def test_parse_zip_codes_mixed() -> None:
    assert parse_zip_codes(["01085", "01001"]) == ["01085", "01001"]
    assert parse_zip_codes("01085\n01001, 02108") == ["01085", "01001", "02108"]
    assert parse_zip_codes("Westfield 01085 MA") == ["01085"]
    assert parse_zip_codes("") == []


@pytest.mark.asyncio
async def test_sync_writes_rules_and_covers_zip() -> None:
    factory = get_session_factory()
    async with factory() as db:
        org = Organization(
            id=uuid4(),
            name="Area HVAC",
            slug=f"area-{uuid4().hex[:6]}",
            status="incomplete",
        )
        db.add(org)
        await db.flush()
        out = await sync_service_area_zips(db, org, ["01085", "01001", "01085"])
        await db.commit()
        assert out["zip_count"] == 2
        rules = (
            await db.scalars(
                select(ServiceAreaRule).where(ServiceAreaRule.organization_id == org.id)
            )
        ).all()
        assert {r.zip_code for r in rules} == {"01085", "01001"}
        inside = await check_service_area(db, org.id, "01085")
        outside = await check_service_area(db, org.id, "99999")
        assert inside["covered"] is True
        assert outside["covered"] is False
