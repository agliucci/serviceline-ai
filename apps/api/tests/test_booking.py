from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text

from app.db.models import Organization
from app.integrations.calcom.fixture import CalendarTimeout, FixtureScheduler, seed_slot, set_fail_next
from app.services.booking import book_appointment, create_hold


@pytest.mark.asyncio
async def test_duplicate_book_is_idempotent(db) -> None:
    org = Organization(name="Book Co", slug=f"book-{uuid4().hex[:6]}", status="active")
    db.add(org)
    await db.flush()
    start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) + timedelta(days=1)
    end = start + timedelta(hours=1)
    resource = f"{org.id}:default"
    seed_slot(resource, start)
    scheduler = FixtureScheduler()
    hold = await create_hold(
        db,
        scheduler,
        organization_id=org.id,
        resource_key=resource,
        start=start,
        end=end,
        time_zone="America/New_York",
        call_id=None,
        idempotency_key="hold-1",
    )
    from uuid import UUID

    first = await book_appointment(
        db,
        scheduler,
        organization_id=org.id,
        hold_id=UUID(hold["hold_id"]),
        attendee_name="Pat Example",
        attendee_email="pat@example.com",
        idempotency_key="book-1",
        time_zone="America/New_York",
    )
    second = await book_appointment(
        db,
        scheduler,
        organization_id=org.id,
        hold_id=UUID(hold["hold_id"]),
        attendee_name="Pat Example",
        attendee_email="pat@example.com",
        idempotency_key="book-1",
        time_zone="America/New_York",
    )
    assert first["booked"] is True
    assert second == first


@pytest.mark.asyncio
async def test_calendar_timeout_does_not_book(db) -> None:
    org = Organization(name="Timeout Co", slug=f"to-{uuid4().hex[:6]}", status="active")
    db.add(org)
    await db.flush()
    start = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) + timedelta(days=2)
    end = start + timedelta(hours=1)
    resource = f"{org.id}:default"
    seed_slot(resource, start)
    scheduler = FixtureScheduler()
    hold = await create_hold(
        db,
        scheduler,
        organization_id=org.id,
        resource_key=resource,
        start=start,
        end=end,
        time_zone="America/Chicago",
        call_id=None,
        idempotency_key="hold-timeout",
    )
    set_fail_next(True)
    from uuid import UUID

    result = await book_appointment(
        db,
        scheduler,
        organization_id=org.id,
        hold_id=UUID(hold["hold_id"]),
        attendee_name="Riley",
        attendee_email="riley@example.com",
        idempotency_key="book-timeout",
        time_zone="America/Chicago",
    )
    set_fail_next(False)
    assert result["status"] == "temporary_failure"
    assert result.get("booked") is False
