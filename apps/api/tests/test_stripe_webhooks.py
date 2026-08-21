"""Stripe webhook processing (no live Stripe calls)."""

from __future__ import annotations

from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BillingAccount, Organization, SubscriptionSnapshot
from app.services.stripe_webhooks import process_stripe_event


@pytest.mark.asyncio
async def test_checkout_completed_sets_customer(db: AsyncSession) -> None:
    org = Organization(name="Bill Co", slug=f"bill-{uuid4().hex[:8]}", status="active")
    db.add(org)
    await db.flush()
    event = {
        "id": f"evt_{uuid4().hex}",
        "type": "checkout.session.completed",
        "data": {
            "object": {
                "id": "cs_test_1",
                "customer": "cus_test_1",
                "subscription": "sub_test_1",
                "payment_status": "paid",
                "client_reference_id": str(org.id),
                "metadata": {"organization_id": str(org.id)},
            }
        },
    }
    result = await process_stripe_event(db, event)
    assert result["status"] == "processed"
    assert result.get("phone_provision_enqueued") is True
    billing = await db.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == org.id)
    )
    assert billing is not None
    assert billing.stripe_customer_id == "cus_test_1"
    assert billing.stripe_subscription_id == "sub_test_1"
    assert billing.status == "active"
    snap = await db.scalar(
        select(SubscriptionSnapshot).where(SubscriptionSnapshot.stripe_event_id == event["id"])
    )
    assert snap is not None

    dup = await process_stripe_event(db, event)
    assert dup["status"] == "duplicate"


@pytest.mark.asyncio
async def test_subscription_updated_sets_period(db: AsyncSession) -> None:
    org = Organization(name="Sub Co", slug=f"sub-{uuid4().hex[:8]}", status="active")
    db.add(org)
    await db.flush()
    db.add(
        BillingAccount(
            organization_id=org.id,
            status="incomplete",
            stripe_customer_id="cus_sub",
        )
    )
    await db.flush()
    event = {
        "id": f"evt_{uuid4().hex}",
        "type": "customer.subscription.updated",
        "data": {
            "object": {
                "id": "sub_live",
                "customer": "cus_sub",
                "status": "active",
                "cancel_at_period_end": True,
                "current_period_start": None,
                "current_period_end": None,
                "items": {
                    "data": [
                        {
                            "current_period_start": 1700000000,
                            "current_period_end": 1702592000,
                        }
                    ]
                },
                "metadata": {"organization_id": str(org.id)},
            }
        },
    }
    result = await process_stripe_event(db, event)
    assert result["status"] == "processed"
    billing = await db.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == org.id)
    )
    assert billing is not None
    assert billing.status == "active"
    assert billing.cancel_at_period_end is True
    assert billing.stripe_subscription_id == "sub_live"
    assert billing.current_period_end is not None


@pytest.mark.asyncio
async def test_unresolved_org_ignored(db: AsyncSession) -> None:
    event = {
        "id": f"evt_{uuid4().hex}",
        "type": "invoice.paid",
        "data": {"object": {"id": "in_x", "customer": "cus_unknown"}},
    }
    result = await process_stripe_event(db, event)
    assert result["status"] == "ignored"


@pytest.mark.asyncio
async def test_payment_failed_marks_past_due(db: AsyncSession) -> None:
    org = Organization(name="Past Due Co", slug=f"pd-{uuid4().hex[:8]}", status="active")
    db.add(org)
    await db.flush()
    db.add(
        BillingAccount(
            organization_id=org.id,
            status="active",
            stripe_customer_id="cus_pd",
            stripe_subscription_id="sub_pd",
        )
    )
    await db.flush()
    event = {
        "id": f"evt_{uuid4().hex}",
        "type": "invoice.payment_failed",
        "data": {"object": {"id": "in_1", "customer": "cus_pd", "subscription": "sub_pd"}},
    }
    result = await process_stripe_event(db, event)
    assert result["status"] == "processed"
    billing = await db.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == org.id)
    )
    assert billing is not None
    assert billing.status == "past_due"
