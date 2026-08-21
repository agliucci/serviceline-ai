"""Apply Stripe webhook events into billing_accounts (idempotent via subscription_snapshots)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import BillingAccount, SubscriptionSnapshot
from app.services.billing import LIVE_OK, apply_billing_status


def _org_id_from_metadata(metadata: object) -> UUID | None:
    if not isinstance(metadata, dict):
        return None
    raw = metadata.get("organization_id")
    if not raw:
        return None
    try:
        return UUID(str(raw))
    except ValueError:
        return None


def _ts(value: object) -> datetime | None:
    if value is None:
        return None
    try:
        return datetime.fromtimestamp(int(value), tz=UTC)
    except (TypeError, ValueError, OSError):
        return None


def _period_bounds(data_object: dict[str, Any]) -> tuple[datetime | None, datetime | None]:
    """Stripe API 2025-10-29+ places period on subscription items, not the root."""
    start = _ts(data_object.get("current_period_start"))
    end = _ts(data_object.get("current_period_end"))
    if start and end:
        return start, end
    items = ((data_object.get("items") or {}).get("data")) or []
    if items:
        item = items[0] if isinstance(items[0], dict) else {}
        start = start or _ts(item.get("current_period_start"))
        end = end or _ts(item.get("current_period_end"))
    return start, end


async def _get_or_create_billing(session: AsyncSession, organization_id: UUID) -> BillingAccount:
    row = await session.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == organization_id)
    )
    if row is None:
        row = BillingAccount(organization_id=organization_id, status="incomplete")
        session.add(row)
        await session.flush()
    return row


async def process_stripe_event(session: AsyncSession, event: dict[str, Any]) -> dict[str, Any]:
    event_id = str(event.get("id") or "")
    event_type = str(event.get("type") or "")
    if not event_id:
        return {"status": "ignored", "reason": "missing_event_id"}

    existing = await session.scalar(
        select(SubscriptionSnapshot).where(SubscriptionSnapshot.stripe_event_id == event_id)
    )
    if existing is not None:
        return {"status": "duplicate", "event_id": event_id}

    data_object = (event.get("data") or {}).get("object") or {}
    organization_id = _org_id_from_metadata(data_object.get("metadata"))
    if organization_id is None and event_type.startswith("checkout.session"):
        ref = data_object.get("client_reference_id")
        if ref:
            try:
                organization_id = UUID(str(ref))
            except ValueError:
                organization_id = None

    # Subscription events: metadata on subscription; fall back to lookup by customer.
    if organization_id is None and data_object.get("customer"):
        billing = await session.scalar(
            select(BillingAccount).where(
                BillingAccount.stripe_customer_id == str(data_object["customer"])
            )
        )
        if billing is not None:
            organization_id = billing.organization_id

    if organization_id is None:
        # Still record snapshot under a nil-safe skip — use zero UUID only if we must not.
        return {"status": "ignored", "reason": "organization_unresolved", "type": event_type}

    billing = await _get_or_create_billing(session, organization_id)
    status = billing.status

    if event_type == "checkout.session.completed":
        customer_id = data_object.get("customer")
        subscription_id = data_object.get("subscription")
        if customer_id:
            billing.stripe_customer_id = str(customer_id)
        if subscription_id:
            billing.stripe_subscription_id = str(subscription_id)
        status = "active" if data_object.get("payment_status") == "paid" else "trialing"
    elif event_type in {
        "customer.subscription.created",
        "customer.subscription.updated",
        "customer.subscription.deleted",
    }:
        sub_status = str(data_object.get("status") or billing.status)
        status = sub_status
        if data_object.get("id"):
            billing.stripe_subscription_id = str(data_object["id"])
        if data_object.get("customer"):
            billing.stripe_customer_id = str(data_object["customer"])
        billing.cancel_at_period_end = bool(data_object.get("cancel_at_period_end"))
        period_start, period_end = _period_bounds(data_object)
        if period_start:
            billing.current_period_start = period_start
        if period_end:
            billing.current_period_end = period_end
        if event_type == "customer.subscription.deleted":
            status = "canceled"
    elif event_type == "invoice.paid":
        status = "active"
        if data_object.get("customer"):
            billing.stripe_customer_id = str(data_object["customer"])
        if data_object.get("subscription"):
            billing.stripe_subscription_id = str(data_object["subscription"])
    elif event_type == "invoice.payment_failed":
        status = "past_due"
    else:
        session.add(
            SubscriptionSnapshot(
                organization_id=organization_id,
                stripe_event_id=event_id,
                status=billing.status,
                payload={"type": event_type, "ignored": True},
            )
        )
        await session.flush()
        return {"status": "ignored", "type": event_type}

    await apply_billing_status(session, organization_id, status)
    session.add(
        SubscriptionSnapshot(
            organization_id=organization_id,
            stripe_event_id=event_id,
            status=status,
            payload={"type": event_type, "object_id": data_object.get("id")},
        )
    )
    phone_enqueued = False
    if status in LIVE_OK:
        from app.services.voice_provisioning import enqueue_serviceline_number_purchase

        enqueue_serviceline_number_purchase(session, organization_id=organization_id)
        phone_enqueued = True
    await session.flush()
    return {
        "status": "processed",
        "organization_id": str(organization_id),
        "billing_status": status,
        "type": event_type,
        "phone_provision_enqueued": phone_enqueued,
    }
