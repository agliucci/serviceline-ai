"""Emergency rule sync from onboarding."""

from __future__ import annotations

from uuid import uuid4

import pytest
from app.db.models import EmergencyRule, Organization
from app.db.session import get_session_factory
from app.services.emergency_sync import sync_emergency_rules
from sqlalchemy import select


@pytest.mark.asyncio
async def test_sync_emergency_rules_creates_keywords() -> None:
    factory = get_session_factory()
    async with factory() as db:
        org = Organization(
            id=uuid4(),
            name="Emergency HVAC",
            slug=f"em-{uuid4().hex[:6]}",
            status="incomplete",
        )
        db.add(org)
        await db.flush()
        out = await sync_emergency_rules(
            db,
            org,
            script="If you smell gas, hang up and call 911.",
        )
        await db.commit()
        assert out["ok"] is True
        rule = await db.scalar(
            select(EmergencyRule).where(EmergencyRule.organization_id == org.id)
        )
        assert rule is not None
        assert "gas" in rule.trigger_keywords
        assert "911" in rule.transfer_911_language
