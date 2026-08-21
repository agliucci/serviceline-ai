"""Stripe meter outbox enqueue helpers."""

from __future__ import annotations

from uuid import uuid4

from app.db.models import OutboxEvent
from app.services.stripe_meters import enqueue_stripe_meter_submit


def test_enqueue_stripe_meter_submit() -> None:
    class FakeSession:
        def __init__(self) -> None:
            self.added: list[object] = []

        def add(self, obj: object) -> None:
            self.added.append(obj)

    session = FakeSession()
    usage_id = uuid4()
    event = enqueue_stripe_meter_submit(session, usage_record_id=usage_id)  # type: ignore[arg-type]
    assert isinstance(event, OutboxEvent)
    assert event.topic == "stripe.submit_meter"
    assert event.payload["usage_record_id"] == str(usage_id)
    assert session.added == [event]
