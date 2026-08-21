"""Persist onboarding transfer numbers into staff_transfer_destinations."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Organization, StaffTransferDestination
from app.services.voice_provisioning import normalize_e164


async def sync_transfer_destinations(
    db: AsyncSession,
    org: Organization,
    *,
    primary: str | None,
    fallback: str | None = None,
) -> dict[str, Any]:
    await db.execute(
        delete(StaffTransferDestination).where(
            StaffTransferDestination.organization_id == org.id
        )
    )
    created = 0
    for order, raw, name in (
        (1, primary, "Primary"),
        (2, fallback, "Fallback"),
    ):
        e164 = normalize_e164(raw)
        if not e164:
            continue
        db.add(
            StaffTransferDestination(
                id=uuid4(),
                organization_id=org.id,
                name=name,
                destination_e164=e164,
                fallback_order=order,
                active=True,
            )
        )
        created += 1
    await db.flush()
    return {"ok": True, "count": created}


async def sync_transfers_from_onboarding_state(
    db: AsyncSession, org: Organization, state: dict[str, Any] | None
) -> dict[str, Any] | None:
    step = (state or {}).get("transfers") or {}
    primary = step.get("transfer_primary")
    fallback = step.get("transfer_fallback")
    if not primary and not fallback:
        return None
    return await sync_transfer_destinations(
        db,
        org,
        primary=str(primary) if primary else None,
        fallback=str(fallback) if fallback else None,
    )
