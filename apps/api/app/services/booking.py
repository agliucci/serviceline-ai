"""Appointment integrity: lock, hold, recheck, confirm, never claim success early."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.locks import LockNotAcquired, redis_lock
from app.db.models import Appointment, AppointmentHold, IdempotencyKey
from app.integrations.calcom.fixture import CalendarTimeout, SlotUnavailable
from app.integrations.protocols import Scheduler, Slot, ToolStatus
from app.services.jobber_sync import enqueue_jobber_appointment_sync
from app.services.notifications import enqueue_appointment_confirmation


class BookingResult(dict):
    pass


def _status_from_error(exc: Exception) -> ToolStatus:
    if isinstance(exc, SlotUnavailable):
        return "unavailable"
    if isinstance(exc, CalendarTimeout | TimeoutError):
        return "temporary_failure"
    return "temporary_failure"


async def _load_idempotent(
    session: AsyncSession, organization_id: UUID, scope: str, key: str
) -> dict | None:
    row = await session.scalar(
        select(IdempotencyKey).where(
            IdempotencyKey.organization_id == organization_id,
            IdempotencyKey.scope == scope,
            IdempotencyKey.key == key,
        )
    )
    return row.response if row else None


async def _store_idempotent(
    session: AsyncSession, organization_id: UUID, scope: str, key: str, response: dict
) -> None:
    session.add(
        IdempotencyKey(
            organization_id=organization_id,
            scope=scope,
            key=key,
            response=response,
            expires_at=datetime.now(UTC) + timedelta(seconds=get_settings().tool_idempotency_ttl_seconds),
        )
    )


def _ensure_end_after_start(start: datetime, end: datetime, *, minutes: int = 30) -> datetime:
    """Cal.com slots often only return start; appointments.require end_at > start_at."""
    if end > start:
        return end
    return start + timedelta(minutes=max(1, minutes))


async def create_hold(
    session: AsyncSession,
    scheduler: Scheduler,
    *,
    organization_id: UUID,
    resource_key: str,
    start: datetime,
    end: datetime,
    time_zone: str,
    call_id: UUID | None,
    idempotency_key: str,
) -> dict:
    cached = await _load_idempotent(session, organization_id, "hold", idempotency_key)
    if cached:
        return cached
    end = _ensure_end_after_start(start, end)
    slot = Slot(start=start, end=end, time_zone=time_zone, resource_key=resource_key)
    lock_name = f"slot:{organization_id}:{resource_key}:{start.astimezone(UTC).isoformat()}"
    try:
        async with redis_lock(lock_name, ttl_seconds=20):
            hold = await scheduler.hold(slot, get_settings().appointment_hold_seconds)
    except LockNotAcquired:
        return {"status": "unavailable", "reason": "slot_busy"}
    except Exception as exc:
        return {"status": _status_from_error(exc), "reason": type(exc).__name__}

    row = AppointmentHold(
        organization_id=organization_id,
        scheduler_resource_key=resource_key,
        start_at=start,
        end_at=end,
        provider_reservation_id=hold.provider_reservation_id,
        expires_at=hold.expires_at,
        call_id=call_id,
    )
    session.add(row)
    await session.flush()
    result = {
        "status": "confirmed",
        "hold_id": str(row.id),
        "reservation_id": hold.provider_reservation_id,
        "expires_at": hold.expires_at.isoformat(),
    }
    await _store_idempotent(session, organization_id, "hold", idempotency_key, result)
    return result


async def book_appointment(
    session: AsyncSession,
    scheduler: Scheduler,
    *,
    organization_id: UUID,
    hold_id: UUID,
    attendee_name: str,
    attendee_email: str,
    idempotency_key: str,
    contact_id: UUID | None = None,
    call_id: UUID | None = None,
    service_id: UUID | None = None,
    time_zone: str,
) -> dict:
    cached = await _load_idempotent(session, organization_id, "book", idempotency_key)
    if cached:
        return cached

    hold_row = await session.get(AppointmentHold, hold_id)
    if hold_row is None or hold_row.organization_id != organization_id:
        return {"status": "invalid", "reason": "unknown_hold"}
    if hold_row.released_at is not None or hold_row.expires_at < datetime.now(UTC):
        return {"status": "unavailable", "reason": "hold_expired"}

    from app.integrations.protocols import Hold as ProtocolHold, Slot

    protocol_hold = ProtocolHold(
        provider_reservation_id=hold_row.provider_reservation_id or "",
        expires_at=hold_row.expires_at,
        slot=Slot(
            start=hold_row.start_at,
            end=hold_row.end_at,
            time_zone=time_zone,
            resource_key=hold_row.scheduler_resource_key,
        ),
    )
    lock_name = (
        f"slot:{organization_id}:{hold_row.scheduler_resource_key}:"
        f"{hold_row.start_at.astimezone(UTC).isoformat()}"
    )
    try:
        async with redis_lock(lock_name, ttl_seconds=20):
            booking = await scheduler.confirm(
                protocol_hold, attendee_name, attendee_email, idempotency_key
            )
    except LockNotAcquired:
        return {"status": "unavailable", "reason": "slot_busy"}
    except CalendarTimeout:
        return {
            "status": "temporary_failure",
            "reason": "calendar_timeout",
            "booked": False,
        }
    except Exception as exc:
        return {"status": _status_from_error(exc), "booked": False, "reason": type(exc).__name__}

    if booking.status != "confirmed" or not booking.provider_booking_id:
        return {"status": "temporary_failure", "booked": False, "reason": "ambiguous"}

    end_at = _ensure_end_after_start(hold_row.start_at, hold_row.end_at)
    if hold_row.end_at != end_at:
        hold_row.end_at = end_at

    appointment = Appointment(
        id=uuid4(),
        organization_id=organization_id,
        contact_id=contact_id,
        call_id=call_id,
        service_id=service_id,
        status="confirmed",
        start_at=hold_row.start_at,
        end_at=end_at,
        time_zone=time_zone,
        scheduler_provider="calcom",
        scheduler_booking_id=booking.provider_booking_id,
        scheduler_resource_key=hold_row.scheduler_resource_key,
        idempotency_key=idempotency_key,
    )
    session.add(appointment)
    hold_row.appointment_id = appointment.id
    hold_row.released_at = datetime.now(UTC)
    await session.flush()
    enqueue_jobber_appointment_sync(
        session, organization_id=organization_id, appointment_id=appointment.id
    )
    enqueue_appointment_confirmation(
        session, organization_id=organization_id, appointment_id=appointment.id
    )
    result = {
        "status": "confirmed",
        "booked": True,
        "appointment_id": str(appointment.id),
        "provider_booking_id": booking.provider_booking_id,
        "local_start": hold_row.start_at.isoformat(),
        "time_zone": time_zone,
    }
    await _store_idempotent(session, organization_id, "book", idempotency_key, result)
    return result
