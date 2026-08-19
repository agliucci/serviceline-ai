"""Provider-neutral protocols. Domain code depends on these, not SDKs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

ToolStatus = Literal["confirmed", "unavailable", "invalid", "temporary_failure", "requires_human"]


@dataclass(frozen=True)
class Slot:
    start: datetime
    end: datetime
    time_zone: str
    resource_key: str


@dataclass(frozen=True)
class Hold:
    provider_reservation_id: str
    expires_at: datetime
    slot: Slot


@dataclass(frozen=True)
class Booking:
    provider_booking_id: str
    slot: Slot
    status: Literal["confirmed", "canceled", "rescheduled", "ambiguous"]


@dataclass(frozen=True)
class ProviderHealth:
    provider: str
    healthy: bool
    detail: str | None = None


class Scheduler(Protocol):
    async def availability(
        self, resource_key: str, start: datetime, end: datetime, time_zone: str
    ) -> list[Slot]: ...

    async def hold(self, slot: Slot, seconds: int) -> Hold: ...

    async def release(self, reservation_id: str) -> None: ...

    async def confirm(self, hold: Hold, attendee_name: str, attendee_email: str, idempotency_key: str) -> Booking: ...

    async def reschedule(self, booking_id: str, slot: Slot, idempotency_key: str) -> Booking: ...

    async def cancel(self, booking_id: str, idempotency_key: str) -> Booking: ...

    async def get_booking(self, booking_id: str) -> Booking: ...

    async def health(self) -> ProviderHealth: ...


class CrmProvider(Protocol):
    async def upsert_client(self, organization_id: UUID, payload: dict) -> str: ...

    async def create_request(self, organization_id: UUID, payload: dict) -> str: ...

    async def create_job_visit(self, organization_id: UUID, payload: dict) -> str: ...

    async def health(self) -> ProviderHealth: ...


class SmsProvider(Protocol):
    async def send(self, to: str, body: str, idempotency_key: str) -> str: ...


class EmailProvider(Protocol):
    async def send(self, to: str, subject: str, html: str, idempotency_key: str) -> str: ...


class VoiceProvider(Protocol):
    async def get_fresh_recording_url(self, provider_call_id: str) -> str | None: ...
