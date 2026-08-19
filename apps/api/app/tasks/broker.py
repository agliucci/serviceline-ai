"""Dramatiq broker. Workers must not silently live inside the API process."""

from __future__ import annotations

import dramatiq
from dramatiq.brokers.redis import RedisBroker
from periodiq import PeriodiqMiddleware

from app.core.config import get_settings

settings = get_settings()
broker = RedisBroker(url=settings.redis_url)
broker.add_middleware(PeriodiqMiddleware())
dramatiq.set_broker(broker)


@dramatiq.actor(max_retries=5, min_backoff=1000, max_backoff=60000)
def ping_worker() -> str:
    return "ok"


@dramatiq.actor(max_retries=8)
def drain_outbox() -> None:
    return None


@dramatiq.actor(max_retries=8)
def process_webhook_event(event_id: str) -> None:
    return None


@dramatiq.actor(max_retries=5)
def expire_appointment_holds() -> None:
    return None
