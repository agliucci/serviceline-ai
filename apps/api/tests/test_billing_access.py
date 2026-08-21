"""Billing access gating."""

from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BillingAccount, Organization
from app.services.billing import live_telephony_allowed


@pytest.mark.asyncio
async def test_test_org_bypasses_billing(db: AsyncSession) -> None:
    org = Organization(name="Test Org", slug=f"t-{uuid4().hex[:8]}", status="test")
    db.add(org)
    await db.flush()
    assert await live_telephony_allowed(db, org.id) is True


@pytest.mark.asyncio
async def test_active_org_needs_billing(db: AsyncSession) -> None:
    org = Organization(name="Live Org", slug=f"l-{uuid4().hex[:8]}", status="active")
    db.add(org)
    await db.flush()
    assert await live_telephony_allowed(db, org.id) is False
    db.add(BillingAccount(organization_id=org.id, status="active"))
    await db.flush()
    assert await live_telephony_allowed(db, org.id) is True
