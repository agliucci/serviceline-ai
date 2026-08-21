"""Submit billable voice seconds to Stripe Billing Meters (idempotent by usage id)."""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import BillingAccount, OutboxEvent, UsageRecord
from app.integrations.stripe.client import StripeNotConfigured, _configure

logger = logging.getLogger(__name__)


def enqueue_stripe_meter_submit(session: AsyncSession, *, usage_record_id: UUID) -> OutboxEvent:
    event = OutboxEvent(
        id=uuid4(),
        topic="stripe.submit_meter",
        payload={"usage_record_id": str(usage_record_id)},
    )
    session.add(event)
    return event


async def submit_usage_meter_event(session: AsyncSession, usage_record_id: UUID) -> dict[str, Any]:
    usage = await session.get(UsageRecord, usage_record_id)
    if usage is None:
        return {"status": "skipped", "reason": "usage_not_found"}

    billing = await session.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == usage.organization_id)
    )
    customer_id = (billing.stripe_customer_id if billing else None) or None
    if not customer_id:
        return {"status": "skipped", "reason": "no_stripe_customer"}

    if usage.billable_seconds is None or usage.billable_seconds < 0:
        return {"status": "skipped", "reason": "invalid_seconds"}

    settings = get_settings()
    event_name = (settings.stripe_meter_event_name or "billable_voice_seconds").strip()
    identifier = (usage.stripe_meter_identifier or str(usage.id)).strip()

    try:
        import stripe

        _configure(settings)
        stripe.billing.MeterEvent.create(
            event_name=event_name,
            payload={
                "stripe_customer_id": customer_id,
                "value": str(int(usage.billable_seconds)),
            },
            identifier=identifier,
        )
    except StripeNotConfigured:
        return {"status": "skipped", "reason": "stripe_not_configured"}
    except Exception as exc:  # surface to outbox retry
        # Idempotent: Stripe rejects duplicate identifiers — treat as success.
        msg = str(exc).lower()
        if "identifier" in msg and ("already" in msg or "duplicate" in msg or "exists" in msg):
            logger.info("stripe_meter_duplicate usage=%s", usage.id)
            return {"status": "ok", "duplicate": True, "identifier": identifier}
        raise

    return {
        "status": "ok",
        "identifier": identifier,
        "billable_seconds": int(usage.billable_seconds),
        "stripe_customer_id": customer_id,
    }
