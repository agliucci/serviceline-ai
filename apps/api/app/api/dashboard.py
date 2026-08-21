from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_principal
from app.core.security import Principal
from app.db.models import (
    Appointment,
    Call,
    Contact,
    Organization,
    OrganizationMembership,
    PhoneNumber,
    VoiceAgent,
    Lead,
)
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
            .order_by(Call.started_at.desc().nullslast(), Call.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "items": [
            {
                "id": str(c.id),
                "status": c.status,
                "from": c.from_e164,
                "to": c.to_e164,
                "direction": c.direction,
                "duration_seconds": c.duration_seconds,
                "outcome": c.outcome,
                "intent": c.intent,
                "urgency": c.urgency,
                "started_at": c.started_at.isoformat() if c.started_at else None,
                "ended_at": c.ended_at.isoformat() if c.ended_at else None,
                "appointment_id": str(c.appointment_id) if c.appointment_id else None,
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
    contact = await db.get(Contact, call.contact_id) if call.contact_id else None
    return {
        "id": str(call.id),
        "status": call.status,
        "from": call.from_e164,
        "to": call.to_e164,
        "direction": call.direction,
        "duration_seconds": call.duration_seconds,
        "outcome": call.outcome,
        "intent": call.intent,
        "urgency": call.urgency,
        "started_at": call.started_at.isoformat() if call.started_at else None,
        "ended_at": call.ended_at.isoformat() if call.ended_at else None,
        "appointment_id": str(call.appointment_id) if call.appointment_id else None,
        "contact": (
            {
                "id": str(contact.id),
                "name": contact.display_name
                or " ".join(filter(None, [contact.first_name, contact.last_name]))
                or None,
                "phone": contact.phone_e164,
                "email": contact.email,
            }
            if contact
            else None
        ),
        "transcript": None,
        "recording_url": None,
        "recording_note": "Recordings stay with the voice provider. Playback uses a short-lived link when enabled.",
    }


@router.get("/leads")
async def list_leads(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
    rows = (
        await db.scalars(
            select(Lead)
            .where(Lead.organization_id == organization_id)
            .order_by(Lead.id.desc())
            .limit(100)
        )
    ).all()
    contact_ids = [row.contact_id for row in rows if row.contact_id]
    contacts: dict[UUID, Contact] = {}
    if contact_ids:
        for contact in (
            await db.scalars(select(Contact).where(Contact.id.in_(contact_ids)))
        ).all():
            contacts[contact.id] = contact
    items = []
    for item in rows:
        contact = contacts.get(item.contact_id) if item.contact_id else None
        items.append(
            {
                "id": str(item.id),
                "status": item.status,
                "intent": item.intent,
                "urgency": item.urgency,
                "problem": item.problem_description,
                "crm_sync_status": item.crm_sync_status,
                "contact_name": (
                    (contact.display_name if contact else None)
                    or (
                        " ".join(
                            filter(
                                None,
                                [
                                    contact.first_name if contact else None,
                                    contact.last_name if contact else None,
                                ],
                            )
                        )
                        or None
                    )
                ),
                "phone": contact.phone_e164 if contact else None,
                "email": contact.email if contact else None,
            }
        )
    return {"items": items}


@router.get("/appointments")
async def list_appointments(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
    rows = (
        await db.scalars(
            select(Appointment)
            .where(Appointment.organization_id == organization_id)
            .order_by(Appointment.start_at.desc())
            .limit(100)
        )
    ).all()
    contact_ids = [row.contact_id for row in rows if row.contact_id]
    contacts: dict[UUID, Contact] = {}
    if contact_ids:
        for contact in (
            await db.scalars(select(Contact).where(Contact.id.in_(contact_ids)))
        ).all():
            contacts[contact.id] = contact
    return {
        "items": [
            {
                "id": str(item.id),
                "status": item.status,
                "start_at": item.start_at.isoformat(),
                "end_at": item.end_at.isoformat(),
                "time_zone": item.time_zone,
                "provider_booking_id": item.scheduler_booking_id,
                "crm_sync_status": item.crm_sync_status,
                "contact_name": (
                    (
                        contacts[item.contact_id].display_name
                        if item.contact_id and item.contact_id in contacts
                        else None
                    )
                    or (
                        " ".join(
                            filter(
                                None,
                                [
                                    contacts[item.contact_id].first_name
                                    if item.contact_id and item.contact_id in contacts
                                    else None,
                                    contacts[item.contact_id].last_name
                                    if item.contact_id and item.contact_id in contacts
                                    else None,
                                ],
                            )
                        )
                        or None
                    )
                ),
                "phone": (
                    contacts[item.contact_id].phone_e164
                    if item.contact_id and item.contact_id in contacts
                    else None
                ),
                "email": (
                    contacts[item.contact_id].email
                    if item.contact_id and item.contact_id in contacts
                    else None
                ),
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
        "total_call_minutes": round(sum((c.duration_seconds or 0) for c in calls) / 60, 1),
        "failed_calls": len([c for c in calls if c.status in {"failed", "error"}]),
        "estimated_captured_revenue": None,
    }


@router.get("/members")
async def list_members(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
    rows = (
        await db.scalars(
            select(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.status == "active",
                OrganizationMembership.removed_at.is_(None),
            )
        )
    ).all()
    return {
        "items": [
            {
                "user_id": str(m.user_id),
                "role": m.role,
                "status": m.status,
                "is_you": m.user_id == principal.user_id,
            }
            for m in rows
        ]
    }


@router.get("/agent")
async def agent_summary(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
    org = await db.get(Organization, organization_id)
    agent = await db.scalar(
        select(VoiceAgent)
        .where(VoiceAgent.organization_id == organization_id)
        .order_by(VoiceAgent.name.asc())
        .limit(1)
    )
    numbers = (
        await db.scalars(
            select(PhoneNumber).where(
                PhoneNumber.organization_id == organization_id,
                PhoneNumber.status.in_(["active", "pending"]),
            )
        )
    ).all()
    return {
        "organization_status": org.status if org else None,
        "time_zone": org.time_zone if org else None,
        "agent": (
            {
                "id": str(agent.id),
                "name": agent.name,
                "status": agent.status,
                "provider_agent_id": agent.provider_agent_id,
            }
            if agent
            else None
        ),
        "phone_numbers": [
            {"e164": n.e164, "status": n.status, "provider": n.provider} for n in numbers
        ],
    }


@router.get("/settings")
async def settings_summary(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
    org = await db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Not found")
    return {
        "id": str(org.id),
        "name": org.name,
        "status": org.status,
        "time_zone": org.time_zone,
        "public_phone": org.public_phone,
        "email": org.email,
        "website": org.website,
        "retention_note": "Call recordings are off by default. Transcripts follow your retention settings.",
    }
