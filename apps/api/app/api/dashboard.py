from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_principal
from app.core.security import Principal
from app.db.models import Appointment, Call, Lead
from app.db.session import get_db

router = APIRouter(prefix="/api/v1/organizations/{organization_id}", tags=["dashboard"])


@router.get("/calls")
async def list_calls(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
    rows = (
        await db.scalars(
            select(Call)
            .where(Call.organization_id == organization_id)
            .order_by(Call.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "items": [
            {
                "id": str(c.id),
                "status": c.status,
                "from": c.from_e164,
                "duration_seconds": c.duration_seconds,
                "outcome": c.outcome,
                "intent": c.intent,
                "urgency": c.urgency,
            }
            for c in rows
        ]
    }


@router.get("/calls/{call_id}")
async def call_detail(
    organization_id: UUID,
    call_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
    call = await db.get(Call, call_id)
    if call is None or call.organization_id != organization_id:
        raise HTTPException(status_code=404, detail="Not found")
    return {
        "id": str(call.id),
        "status": call.status,
        "outcome": call.outcome,
        "intent": call.intent,
        "transcript": None,
        "recording_url": None,
    }


@router.get("/leads")
async def list_leads(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
    rows = (
        await db.scalars(select(Lead).where(Lead.organization_id == organization_id).limit(100))
    ).all()
    return {
        "items": [
            {"id": str(item.id), "status": item.status, "intent": item.intent, "urgency": item.urgency}
            for item in rows
        ]
    }


@router.get("/appointments")
async def list_appointments(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
    rows = (
        await db.scalars(
            select(Appointment).where(Appointment.organization_id == organization_id).limit(100)
        )
    ).all()
    return {
        "items": [
            {
                "id": str(item.id),
                "status": item.status,
                "start_at": item.start_at.isoformat(),
                "time_zone": item.time_zone,
                "provider_booking_id": item.scheduler_booking_id,
            }
            for item in rows
        ]
    }


@router.get("/overview")
async def overview(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
    calls = (await db.scalars(select(Call).where(Call.organization_id == organization_id))).all()
    leads = (await db.scalars(select(Lead).where(Lead.organization_id == organization_id))).all()
    appts = (
        await db.scalars(
            select(Appointment).where(
                Appointment.organization_id == organization_id, Appointment.status == "confirmed"
            )
        )
    ).all()
    return {
        "calls_total": len(calls),
        "calls_answered": len([c for c in calls if c.status in {"ended", "analyzed", "in_progress"}]),
        "qualified_leads": len([lead for lead in leads if lead.status != "spam"]),
        "appointments_booked": len(appts),
        "transfers": len([c for c in calls if c.transfer_result]),
        "total_call_minutes": sum((c.duration_seconds or 0) for c in calls) / 60,
        "estimated_captured_revenue": None,
    }
