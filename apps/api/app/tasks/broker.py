"""Dramatiq broker. Workers must not silently live inside the API process."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID

import dramatiq
from dramatiq.brokers.redis import RedisBroker
from periodiq import PeriodiqMiddleware, cron
from sqlalchemy import select

from app.core.config import get_settings
from app.db import session as db_session

settings = get_settings()
broker = RedisBroker(url=settings.redis_url)
broker.add_middleware(PeriodiqMiddleware())
dramatiq.set_broker(broker)
db_session.pooled = False

logger = logging.getLogger(__name__)


@dramatiq.actor(max_retries=5, min_backoff=1000, max_backoff=60000)
def ping_worker() -> str:
    return "ok"


async def _drain_outbox_once(limit: int = 25) -> int:
    from app.db.models import OutboxEvent
    from app.db.session import get_session_factory
    from app.services.jobber_sync import sync_confirmed_appointment

    factory = get_session_factory()
    processed = 0
    async with factory() as session:
        rows = (
            await session.scalars(
                select(OutboxEvent)
                .where(
                    OutboxEvent.status == "pending",
                    OutboxEvent.available_at <= datetime.now(UTC),
                )
                .order_by(OutboxEvent.available_at.asc())
                .limit(limit)
            )
        ).all()
        for row in rows:
            row.status = "processing"
            row.attempts = int(row.attempts or 0) + 1
            await session.flush()
            try:
                if row.topic == "jobber.sync_appointment":
                    appointment_id = UUID(str(row.payload["appointment_id"]))
                    await sync_confirmed_appointment(session, appointment_id)
                elif row.topic == "jobber.sync_lead":
                    from app.services.jobber_sync import sync_lead_to_jobber

                    lead_id = UUID(str(row.payload["lead_id"]))
                    result = await sync_lead_to_jobber(session, lead_id)
                    if result.get("status") == "skipped":
                        row.status = "done"
                        row.last_error = str(result.get("reason") or "skipped")[:500]
                        processed += 1
                        continue
                elif row.topic == "notification.appointment_confirmation":
                    from app.services.notifications import send_appointment_confirmation

                    appointment_id = UUID(str(row.payload["appointment_id"]))
                    await send_appointment_confirmation(session, appointment_id)
                elif row.topic == "stripe.submit_meter":
                    from app.services.stripe_meters import submit_usage_meter_event

                    usage_id = UUID(str(row.payload["usage_record_id"]))
                    result = await submit_usage_meter_event(session, usage_id)
                    if result.get("status") == "skipped":
                        row.status = "done"
                        row.last_error = str(result.get("reason") or "skipped")[:500]
                        logger.info(
                            "stripe_meter_skip usage=%s reason=%s",
                            usage_id,
                            result.get("reason"),
                        )
                        processed += 1
                        continue
                    if result.get("status") != "ok":
                        raise RuntimeError(f"Unexpected meter result: {result}")
                elif row.topic == "retell.provision_phone":
                    from app.services.voice_provisioning import purchase_serviceline_number

                    org_id = UUID(str(row.payload["organization_id"]))
                    result = await purchase_serviceline_number(session, org_id)
                    if result.get("status") == "skipped":
                        row.status = "done"
                        row.last_error = str(result.get("message") or "skipped")[:500]
                        processed += 1
                        continue
                    if not result.get("ok"):
                        raise RuntimeError(result.get("message") or "phone provision failed")
                else:
                    logger.info("Ignoring unknown outbox topic %s", row.topic)
                row.status = "done"
                row.last_error = None
            except Exception as exc:
                row.last_error = str(exc)[:500]
                if row.attempts >= 8:
                    row.status = "failed"
                else:
                    row.status = "pending"
                    row.available_at = datetime.now(UTC) + timedelta(
                        seconds=min(300, 5 * (2 ** max(0, row.attempts - 1)))
                    )
                logger.exception("Outbox %s failed: %s", row.id, exc)
            processed += 1
        await session.commit()
    return processed


@dramatiq.actor(max_retries=8)
def drain_outbox() -> None:
    asyncio.run(_drain_outbox_once())


@dramatiq.actor(periodic=cron("* * * * *"))
def drain_outbox_periodic() -> None:
    """Safety net — outbox drain is normally event-triggered."""
    asyncio.run(_drain_outbox_once())


@dramatiq.actor(max_retries=8)
def process_webhook_event(event_id: str) -> None:
    return None


@dramatiq.actor(max_retries=5)
def expire_appointment_holds() -> None:
    return None
