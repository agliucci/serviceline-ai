"""Development-only seed for Pioneer Heating & Cooling. Refuses production."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import (
    BillingAccount,
    BusinessHours,
    BusinessLocation,
    BusinessProfile,
    Call,
    Contact,
    EmergencyRule,
    Organization,
    OrganizationMembership,
    PhoneNumber,
    Service,
    ServiceArea,
    ServiceAreaRule,
    StaffTransferDestination,
    VoiceAgent,
)
from app.db.session import get_session_factory
from app.integrations.calcom.fixture import seed_slot

DEMO_ORG_ID = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
DEMO_OWNER_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")


async def seed(session: AsyncSession) -> None:
    settings = get_settings()
    if settings.app_env == "production" or not settings.allow_demo_seed:
        raise RuntimeError("Demo seed refused: production or ALLOW_DEMO_SEED is false")

    await session.execute(
        text(
            """
            INSERT INTO auth.users (id, email, email_confirmed_at)
            VALUES (:id, :email, now())
            ON CONFLICT (id) DO NOTHING
            """
        ),
        {"id": str(DEMO_OWNER_ID), "email": "owner.pioneer@example.com"},
    )
    existing = await session.get(Organization, DEMO_ORG_ID)
    if existing:
        return

    org = Organization(
        id=DEMO_ORG_ID,
        name="Pioneer Heating & Cooling",
        slug="pioneer-heating-demo",
        status="test",
        demo_tenant=True,
        time_zone="America/New_York",
        public_phone="+15555550100",
        website="https://example.com/pioneer-hvac",
        email="hello@pioneer.example",
        onboarding_step=20,
    )
    session.add(org)
    session.add(
        OrganizationMembership(
            organization_id=org.id, user_id=DEMO_OWNER_ID, role="owner", status="active"
        )
    )
    await session.flush()
    location = BusinessLocation(
        organization_id=org.id,
        name="Springfield shop",
        is_primary=True,
        time_zone="America/New_York",
        street1="100 Example Ave",
        city="Springfield",
        region="IL",
        postal_code="62701",
    )
    session.add(location)
    await session.flush()
    session.add(
        BusinessProfile(
            organization_id=org.id,
            dba_name="Pioneer Heating & Cooling",
            greeting="Thanks for calling Pioneer Heating & Cooling.",
            pricing_language="Diagnostic visits are $89. We do not quote repairs until a technician inspects the equipment.",
            ai_disclosure_enabled=True,
            recording_enabled=False,
        )
    )
    for weekday in range(5):
        session.add(
            BusinessHours(
                organization_id=org.id,
                location_id=location.id,
                weekday=weekday,
                open_time=time(8, 0),
                close_time=time(17, 0),
            )
        )
    for slug, name, category in [
        ("repair", "Repair diagnostic", "repair"),
        ("maintenance", "Seasonal maintenance", "maintenance"),
        ("replacement", "Replacement estimate", "replacement_estimate"),
        ("install", "Installation", "installation"),
    ]:
        session.add(
            Service(
                organization_id=org.id,
                slug=slug,
                name=name,
                category=category,
                service_call_fee=89,
            )
        )
    area = ServiceArea(organization_id=org.id, location_id=location.id, name="Springfield ZIPs")
    session.add(area)
    await session.flush()
    for zip_code in ["62701", "62702", "62703", "62704"]:
        session.add(
            ServiceAreaRule(
                organization_id=org.id,
                service_area_id=area.id,
                rule_type="include_zip",
                zip_code=zip_code,
            )
        )
    session.add(
        EmergencyRule(
            organization_id=org.id,
            name="Immediate danger",
            trigger_keywords=["gas leak", "smell gas", "carbon monoxide", "co alarm", "fire", "can't breathe"],
            script="If you smell gas, hear a CO alarm, see fire, or anyone cannot breathe, hang up and call 911 now.",
            transfer_911_language="Please hang up and call 911 immediately. I will not try to diagnose this.",
            tenant_reviewed_at=datetime.now(UTC),
        )
    )
    session.add(
        StaffTransferDestination(
            organization_id=org.id,
            location_id=location.id,
            name="On-call dispatcher",
            destination_e164="+15555550199",
            fallback_order=1,
        )
    )
    session.add(
        PhoneNumber(
            organization_id=org.id,
            location_id=location.id,
            e164="+15555550100",
            status="active",
        )
    )
    session.add(VoiceAgent(organization_id=org.id, location_id=location.id, name="Pioneer receptionist", status="test"))
    session.add(BillingAccount(organization_id=org.id, status="active", included_seconds=5000))
    session.add(
        Contact(
            organization_id=org.id,
            display_name="Jamie Example",
            phone_e164="+15555550123",
            returning_customer=True,
        )
    )
    await session.commit()
    resource = f"{org.id}:default"
    start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) + timedelta(days=1)
    seed_slot(resource, start)


async def main() -> None:
    factory = get_session_factory()
    async with factory() as session:
        await seed(session)


if __name__ == "__main__":
    asyncio.run(main())
