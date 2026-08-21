"""Appointment confirmation notifications (Mailpit/SMTP mocked)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Appointment, Contact, NotificationDelivery, Organization
from app.services.notifications import enqueue_appointment_confirmation, send_appointment_confirmation


@pytest.mark.asyncio
async def test_enqueue_confirmation_outbox(db: AsyncSession) -> None:
    org = Organization(name="Notify Co", slug=f"n-{uuid4().hex[:8]}", status="active")
    db.add(org)
    await db.flush()
    appt_id = uuid4()
    enqueue_appointment_confirmation(db, organization_id=org.id, appointment_id=appt_id)
    from app.db.models import OutboxEvent

    row = await db.scalar(
        select(OutboxEvent).where(OutboxEvent.topic == "notification.appointment_confirmation")
    )
    assert row is not None
    assert row.payload["appointment_id"] == str(appt_id)


@pytest.mark.asyncio
async def test_send_confirmation_email(db: AsyncSession, monkeypatch: pytest.MonkeyPatch) -> None:
    org = Organization(name="HVAC Notify", slug=f"hn-{uuid4().hex[:8]}", status="active")
    db.add(org)
    await db.flush()
    contact = Contact(
        organization_id=org.id,
        first_name="Ada",
        last_name="Lovelace",
        phone_e164="+14135550100",
        email="ada@example.com",
        sms_consent_status="unknown",
    )
    db.add(contact)
    await db.flush()
    appt = Appointment(
        organization_id=org.id,
        contact_id=contact.id,
        status="confirmed",
        start_at=datetime.now(UTC) + timedelta(days=1),
        end_at=datetime.now(UTC) + timedelta(days=1, minutes=30),
        time_zone="America/Chicago",
        scheduler_provider="calcom",
        scheduler_booking_id="bk_test",
        scheduler_resource_key="6763390",
    )
    db.add(appt)
    await db.flush()

    monkeypatch.setattr(
        "app.services.notifications.send_email",
        AsyncMock(return_value=("smtp", "smtp:msg-1")),
    )
    monkeypatch.setattr("app.services.notifications.email_ready", lambda settings=None: True)
    monkeypatch.setattr("app.services.notifications.sms_ready", lambda settings=None: False)

    result = await send_appointment_confirmation(db, appt.id)
    assert result["status"] == "ok"
    assert result["email"]["status"] == "sent"
    assert result["sms"]["status"] == "suppressed"
    delivery = await db.scalar(
        select(NotificationDelivery).where(
            NotificationDelivery.idempotency_key == f"appt:{appt.id}:email"
        )
    )
    assert delivery is not None
    assert delivery.status == "sent"
    assert delivery.provider_message_id == "smtp:msg-1"

    # Idempotent second send
    result2 = await send_appointment_confirmation(db, appt.id)
    assert result2["email"]["status"] == "sent"


@pytest.mark.asyncio
async def test_send_confirmation_sms_when_consented(
    db: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    org = Organization(name="SMS Co", slug=f"sms-{uuid4().hex[:8]}", status="active")
    db.add(org)
    await db.flush()
    contact = Contact(
        organization_id=org.id,
        first_name="Bob",
        phone_e164="+14135550111",
        email="bob@example.com",
        sms_consent_status="granted",
    )
    db.add(contact)
    await db.flush()
    appt = Appointment(
        organization_id=org.id,
        contact_id=contact.id,
        status="confirmed",
        start_at=datetime.now(UTC) + timedelta(days=2),
        end_at=datetime.now(UTC) + timedelta(days=2, minutes=30),
        time_zone="America/New_York",
        scheduler_provider="calcom",
        scheduler_booking_id="bk_sms",
        scheduler_resource_key="6763390",
    )
    db.add(appt)
    await db.flush()
    monkeypatch.setattr(
        "app.services.notifications.send_email",
        AsyncMock(return_value=("smtp", "smtp:1")),
    )
    monkeypatch.setattr(
        "app.services.notifications.send_sms",
        AsyncMock(return_value=("twilio", "SMxxx")),
    )
    monkeypatch.setattr("app.services.notifications.email_ready", lambda settings=None: True)
    monkeypatch.setattr("app.services.notifications.sms_ready", lambda settings=None: True)
    result = await send_appointment_confirmation(db, appt.id)
    assert result["sms"]["status"] == "sent"
    assert result["sms"]["provider_message_id"] == "SMxxx"
