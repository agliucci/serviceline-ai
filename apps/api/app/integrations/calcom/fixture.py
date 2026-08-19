"""In-process scheduler used in tests and local DEMO_MODE only."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Literal

from app.integrations.protocols import Booking, Hold, ProviderHealth, Slot

_slots: dict[str, set[str]] = {}
_holds: dict[str, Hold] = {}
_bookings: dict[str, Booking] = {}
_fail_next = False


def reset_fixture() -> None:
    _slots.clear()
    _holds.clear()
    _bookings.clear()
    global _fail_next
    _fail_next = False


def set_fail_next(value: bool = True) -> None:
    global _fail_next
    _fail_next = value


def seed_slot(resource_key: str, start: datetime) -> None:
    _slots.setdefault(resource_key, set()).add(start.astimezone(UTC).isoformat())


class FixtureScheduler:
    """Deterministic calendar. Forbidden in production (guarded by settings)."""

    async def availability(
        self, resource_key: str, start: datetime, end: datetime, time_zone: str
    ) -> list[Slot]:
        out: list[Slot] = []
        for raw in sorted(_slots.get(resource_key, set())):
            slot_start = datetime.fromisoformat(raw)
            if start <= slot_start < end:
                out.append(
                    Slot(
                        start=slot_start,
                        end=slot_start + timedelta(minutes=60),
                        time_zone=time_zone,
                        resource_key=resource_key,
                    )
                )
        return out

    async def hold(self, slot: Slot, seconds: int) -> Hold:
        key = f"{slot.resource_key}:{slot.start.astimezone(UTC).isoformat()}"
        if any(b.slot.start == slot.start and b.status == "confirmed" for b in _bookings.values()):
            raise SlotUnavailable
        reservation_id = f"hold_{key}"
        hold = Hold(
            provider_reservation_id=reservation_id,
            expires_at=datetime.now(UTC) + timedelta(seconds=seconds),
            slot=slot,
        )
        _holds[reservation_id] = hold
        return hold

    async def release(self, reservation_id: str) -> None:
        _holds.pop(reservation_id, None)

    async def confirm(
        self, hold: Hold, attendee_name: str, attendee_email: str, idempotency_key: str
    ) -> Booking:
        if _fail_next:
            raise CalendarTimeout
        existing = _bookings.get(idempotency_key)
        if existing:
            return existing
        booking = Booking(
            provider_booking_id=f"book_{idempotency_key}",
            slot=hold.slot,
            status="confirmed",
        )
        _bookings[idempotency_key] = booking
        _bookings[booking.provider_booking_id] = booking
        return booking

    async def reschedule(self, booking_id: str, slot: Slot, idempotency_key: str) -> Booking:
        booking = Booking(provider_booking_id=booking_id, slot=slot, status="rescheduled")
        _bookings[idempotency_key] = booking
        return booking

    async def cancel(self, booking_id: str, idempotency_key: str) -> Booking:
        prev = _bookings.get(booking_id)
        slot = prev.slot if prev else Slot(
            start=datetime.now(UTC),
            end=datetime.now(UTC) + timedelta(hours=1),
            time_zone="UTC",
            resource_key="unknown",
        )
        booking = Booking(provider_booking_id=booking_id, slot=slot, status="canceled")
        _bookings[idempotency_key] = booking
        return booking

    async def get_booking(self, booking_id: str) -> Booking:
        if booking_id not in _bookings:
            raise KeyError(booking_id)
        return _bookings[booking_id]

    async def health(self) -> ProviderHealth:
        return ProviderHealth(provider="fixture", healthy=not _fail_next)


class SlotUnavailable(Exception):
    pass


class CalendarTimeout(Exception):
    pass
