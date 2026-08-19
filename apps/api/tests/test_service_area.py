from app.services.service_area import check_service_area
from app.db.models import Organization, ServiceArea, ServiceAreaRule
from uuid import uuid4
import pytest


@pytest.mark.asyncio
async def test_zip_inclusion(db) -> None:
    org = Organization(name="Zip Co", slug=f"zip-{uuid4().hex[:6]}")
    db.add(org)
    await db.flush()
    area = ServiceArea(organization_id=org.id, name="core")
    db.add(area)
    await db.flush()
    db.add(
        ServiceAreaRule(
            organization_id=org.id, service_area_id=area.id, rule_type="include_zip", zip_code="62701"
        )
    )
    await db.commit()
    inside = await check_service_area(db, org.id, "62701")
    outside = await check_service_area(db, org.id, "99999")
    assert inside["covered"] is True
    assert outside["covered"] is False
