"""Cal.com API v2 adapter.

Slots/reservations require cal-api-version 2024-09-04.
Bookings require cal-api-version 2024-08-13 (2024-09-04 returns 404 on POST /bookings).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import httpx

from app.core.config import Settings
from app.integrations.protocols import Booking, Hold, ProviderHealth, Slot

CAL_SLOTS_API_VERSION = "2024-09-04"
CAL_BOOKINGS_API_VERSION = "2024-08-13"


def _utc_z(dt: datetime) -> str:
    """Cal.com bookings expect start as UTC ISO with Z, no offset."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")


class CalComScheduler:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self._settings = settings
        slots_version = settings.calcom_api_version or CAL_SLOTS_API_VERSION
        self._slots_version = slots_version
        self._bookings_version = CAL_BOOKINGS_API_VERSION
        self._client = client or httpx.AsyncClient(
            base_url=settings.calcom_api_base.rstrip("/"),
            timeout=8.0,
            headers={
                "Authorization": f"Bearer {settings.calcom_api_key}",
                "cal-api-version": slots_version,
                "Content-Type": "application/json",
            },
        )

    def _booking_headers(self, idempotency_key: str | None = None) -> dict[str, str]:
        headers = {"cal-api-version": self._bookings_version}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        return headers

    async def availability(
        self, resource_key: str, start: datetime, end: datetime, time_zone: str
    ) -> list[Slot]:
        response = await self._client.get(
            "/slots",
            params={
                "eventTypeId": resource_key,
                "start": start.date().isoformat(),
                "end": end.date().isoformat(),
                "timeZone": time_zone,
            },
        )
        response.raise_for_status()
        payload = response.json().get("data", {})
        slots: list[Slot] = []
        for _day, items in payload.items():
            for item in items:
                raw = item["start"] if isinstance(item, dict) else item
                slot_start = datetime.fromisoformat(raw.replace("Z", "+00:00"))
                slots.append(
                    Slot(
                        start=slot_start,
                        end=slot_start + timedelta(minutes=30),
                        time_zone=time_zone,
                        resource_key=resource_key,
                    )
                )
        return slots

    async def hold(self, slot: Slot, seconds: int) -> Hold:
        response = await self._client.post(
            "/slots/reservations",
            json={
                "eventTypeId": int(slot.resource_key) if slot.resource_key.isdigit() else slot.resource_key,
                "slotStart": _utc_z(slot.start),
                "reservationDuration": max(1, seconds // 60) or 5,
            },
        )
        response.raise_for_status()
        data = response.json().get("data", response.json())
        reservation_id = str(data.get("reservationUid") or data.get("uid") or data.get("id"))
        expires = data.get("reservationUntil") or data.get("expiresAt")
        expires_at = (
            datetime.fromisoformat(str(expires).replace("Z", "+00:00"))
            if expires
            else slot.start
        )
        return Hold(provider_reservation_id=reservation_id, expires_at=expires_at, slot=slot)

    async def release(self, reservation_id: str) -> None:
        response = await self._client.delete(f"/slots/reservations/{reservation_id}")
        if response.status_code not in {200, 204, 404}:
            response.raise_for_status()

    async def confirm(
        self, hold: Hold, attendee_name: str, attendee_email: str, idempotency_key: str
    ) -> Booking:
        response = await self._client.post(
            "/bookings",
            headers=self._booking_headers(idempotency_key),
            json={
                "eventTypeId": int(hold.slot.resource_key)
                if hold.slot.resource_key.isdigit()
                else hold.slot.resource_key,
                "start": _utc_z(hold.slot.start),
                "attendee": {
                    "name": attendee_name,
                    "email": attendee_email,
                    "timeZone": hold.slot.time_zone,
                },
            },
        )
        response.raise_for_status()
        data = response.json().get("data", response.json())
        booking_id = str(data.get("uid") or data.get("id"))
        return Booking(provider_booking_id=booking_id, slot=hold.slot, status="confirmed")

    async def reschedule(self, booking_id: str, slot: Slot, idempotency_key: str) -> Booking:
        response = await self._client.post(
            f"/bookings/{booking_id}/reschedule",
            headers=self._booking_headers(idempotency_key),
            json={"start": _utc_z(slot.start)},
        )
        response.raise_for_status()
        data = response.json().get("data", response.json())
        return Booking(
            provider_booking_id=str(data.get("uid") or booking_id),
            slot=slot,
            status="rescheduled",
        )

    async def cancel(self, booking_id: str, idempotency_key: str) -> Booking:
        response = await self._client.post(
            f"/bookings/{booking_id}/cancel",
            headers=self._booking_headers(idempotency_key),
            json={"cancellationReason": "Customer requested cancellation"},
        )
        response.raise_for_status()
        return Booking(
            provider_booking_id=booking_id,
            slot=Slot(start=datetime.min, end=datetime.min, time_zone="UTC", resource_key=""),
            status="canceled",
        )

    async def get_booking(self, booking_id: str) -> Booking:
        response = await self._client.get(
            f"/bookings/{booking_id}",
            headers=self._booking_headers(),
        )
        response.raise_for_status()
        data = response.json().get("data", response.json())
        start = datetime.fromisoformat(str(data.get("start")).replace("Z", "+00:00"))
        return Booking(
            provider_booking_id=str(data.get("uid") or booking_id),
            slot=Slot(
                start=start,
                end=start,
                time_zone=str(data.get("timeZone") or "UTC"),
                resource_key=str(data.get("eventTypeId") or ""),
            ),
            status="confirmed",
        )

    async def health(self) -> ProviderHealth:
        try:
            response = await self._client.get("/me")
            return ProviderHealth(provider="calcom", healthy=response.status_code < 500)
        except httpx.HTTPError as exc:
            return ProviderHealth(provider="calcom", healthy=False, detail=str(exc))
