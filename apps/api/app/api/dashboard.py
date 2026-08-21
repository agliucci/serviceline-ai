from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_principal
from app.core.security import Principal
from app.db.models import (
    Appointment,
    Call,
    CallAnalysis,
    Contact,
    Organization,
    OrganizationMembership,
    PhoneNumber,
    VoiceAgent,
    Lead,
)
from app.db.session import get_db
from app.integrations.retell.client import get_retell_client, retell_configured

router = APIRouter(prefix="/api/v1/organizations/{organization_id}", tags=["dashboard"])


class OrganizationSettingsUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    time_zone: str | None = Field(default=None, min_length=1, max_length=64)
    public_phone: str | None = Field(default=None, max_length=32)
    email: str | None = Field(default=None, max_length=254)
    website: str | None = Field(default=None, max_length=500)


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
    contact_ids = [c.contact_id for c in rows if c.contact_id]
    contacts: dict[UUID, Contact] = {}
    if contact_ids:
        for contact in (
            await db.scalars(select(Contact).where(Contact.id.in_(contact_ids)))
        ).all():
            contacts[contact.id] = contact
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
                "contact_name": (
                    (
                        contacts[c.contact_id].display_name
                        if c.contact_id and c.contact_id in contacts
                        else None
                    )
                    or (
                        " ".join(
                            filter(
                                None,
                                [
                                    contacts[c.contact_id].first_name
                                    if c.contact_id and c.contact_id in contacts
                                    else None,
                                    contacts[c.contact_id].last_name
                                    if c.contact_id and c.contact_id in contacts
                                    else None,
                                ],
                            )
                        )
                        or None
                    )
                ),
            }
            for c in rows
        ]
    }


def _retell_recording_url(provider_call_id: str) -> str | None:
    """Fetch a short-lived recording URL from Retell. Never persist it."""
    if not retell_configured() or not provider_call_id:
        return None
    try:
        remote = get_retell_client().call.retrieve(provider_call_id)
        data: dict[str, Any]
        if hasattr(remote, "model_dump"):
            data = remote.model_dump()
        elif isinstance(remote, dict):
            data = remote
        else:
            data = getattr(remote, "__dict__", {})
        url = data.get("recording_url") or data.get("recording_multi_channel_url")
        return str(url) if url else None
    except Exception:  # noqa: BLE001 — call detail must not 500 if Retell is down
        return None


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
    analysis = await db.scalar(select(CallAnalysis).where(CallAnalysis.call_id == call.id))
    structured = (analysis.structured if analysis else None) or {}
    transcript = None
    if call.transcript_permitted and isinstance(structured.get("transcript"), str):
        transcript = structured["transcript"]
    summary = analysis.summary if analysis else None
    recording_url = _retell_recording_url(call.provider_call_id)
    return {
        "id": str(call.id),
        "status": call.status,
        "from": call.from_e164,
        "to": call.to_e164,
        "direction": call.direction,
        "duration_seconds": call.duration_seconds,
        "outcome": call.outcome,
        "intent": call.intent or (analysis.intent if analysis else None),
        "urgency": call.urgency or (analysis.urgency if analysis else None),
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
        "summary": summary,
        "sentiment": analysis.sentiment if analysis else None,
        "transcript": transcript,
        "recording_url": recording_url,
        "recording_note": (
            "Recording link is short-lived and fetched from the voice provider when available. "
            "We do not store recording URLs."
            if recording_url
            else "No recording link available yet. Recordings stay with the voice provider when enabled."
        ),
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
    emails: dict[UUID, str] = {}
    if rows:
        from sqlalchemy import text

        ids = [str(m.user_id) for m in rows]
        result = await db.execute(
            text("SELECT id::text, email FROM auth.users WHERE id = ANY(CAST(:ids AS uuid[]))"),
            {"ids": ids},
        )
        for user_id, email in result.all():
            if email:
                emails[UUID(str(user_id))] = str(email)
    return {
        "items": [
            {
                "user_id": str(m.user_id),
                "email": emails.get(m.user_id),
                "name": emails.get(m.user_id),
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
    from app.db.models import BillingAccount
    from app.services.billing import LIVE_OK
    from app.services.voice_provisioning import find_serviceline_number

    billing = await db.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == organization_id)
    )
    serviceline = await find_serviceline_number(db, organization_id)
    numbers = (
        await db.scalars(
            select(PhoneNumber).where(
                PhoneNumber.organization_id == organization_id,
                PhoneNumber.status.in_(["active", "pending"]),
            )
        )
    ).all()
    connection = dict((org.onboarding_state or {}).get("number_connection") or {}) if org else {}
    billing_status = billing.status if billing else "incomplete"
    return {
        "organization_status": org.status if org else None,
        "time_zone": org.time_zone if org else None,
        "public_phone": org.public_phone if org else None,
        "billing_status": billing_status,
        "billing_ready_for_number": billing_status in LIVE_OK,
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
        "serviceline_number": (
            {
                "e164": serviceline.e164,
                "status": serviceline.status,
                "provider_number_id": serviceline.provider_number_id,
            }
            if serviceline
            else None
        ),
        "phone_numbers": [
            {
                "e164": n.e164,
                "status": n.status,
                "provider": n.provider,
                "is_serviceline": bool(n.provider_number_id),
            }
            for n in numbers
        ],
        "number_connection": {
            "answer_mode": connection.get("answer_mode") or "missed_busy",
            "provider": connection.get("provider") or "",
            "business_e164": connection.get("business_e164") or (org.public_phone if org else None),
            "preferred_area_code": connection.get("preferred_area_code") or "",
            "forwarding_confirmed": bool(connection.get("forwarding_confirmed")),
        },
    }


class NumberConnectionUpdate(BaseModel):
    answer_mode: str | None = None
    provider: str | None = None
    business_e164: str | None = None
    preferred_area_code: str | None = None
    forwarding_confirmed: bool | None = None


@router.patch("/agent/connection")
async def update_number_connection(
    organization_id: UUID,
    body: NumberConnectionUpdate,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin")
    org = await db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Not found")

    from app.services.voice_provisioning import normalize_e164, parse_area_code

    allowed_modes = {"every_call", "missed_busy", "after_hours"}
    allowed_providers = {
        "iphone",
        "android",
        "verizon",
        "att",
        "tmobile",
        "comcast",
        "ringcentral",
        "other",
    }
    state = dict(org.onboarding_state or {})
    connection = dict(state.get("number_connection") or {})
    data = body.model_dump(exclude_unset=True)
    if "answer_mode" in data and data["answer_mode"] is not None:
        mode = str(data["answer_mode"]).strip()
        if mode not in allowed_modes:
            raise HTTPException(status_code=400, detail="Invalid answer_mode")
        connection["answer_mode"] = mode
    if "provider" in data and data["provider"] is not None:
        provider = str(data["provider"]).strip().lower()
        if provider and provider not in allowed_providers:
            raise HTTPException(status_code=400, detail="Invalid provider")
        connection["provider"] = provider
    if "business_e164" in data:
        raw = data["business_e164"]
        if raw is None or str(raw).strip() == "":
            connection["business_e164"] = None
        else:
            e164 = normalize_e164(raw)
            if not e164:
                raise HTTPException(status_code=400, detail="Invalid business phone")
            connection["business_e164"] = e164
            org.public_phone = e164
    if "preferred_area_code" in data and data["preferred_area_code"] is not None:
        code = parse_area_code(data["preferred_area_code"])
        connection["preferred_area_code"] = str(code) if code else ""
    if "forwarding_confirmed" in data and data["forwarding_confirmed"] is not None:
        connection["forwarding_confirmed"] = bool(data["forwarding_confirmed"])

    state["number_connection"] = connection
    org.onboarding_state = state
    await db.commit()
    return {"ok": True, "number_connection": connection}


def _settings_payload(org: Organization) -> dict:
    return {
        "id": str(org.id),
        "name": org.name,
        "status": org.status,
        "time_zone": org.time_zone,
        "public_phone": org.public_phone,
        "email": org.email,
        "website": org.website,
        "retention_note": (
            "Transcripts are stored for dispatch review when permitted. "
            "Recording files stay with the voice provider; we only fetch short-lived playback links."
        ),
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
    return _settings_payload(org)


async def _apply_settings_update(
    organization_id: UUID,
    body: OrganizationSettingsUpdate,
    db: AsyncSession,
    principal: Principal,
) -> dict:
    principal.require_role(organization_id, "owner", "admin")
    org = await db.get(Organization, organization_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Not found")

    data = body.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        name = data["name"].strip()
        if not name:
            raise HTTPException(status_code=400, detail="Company name is required")
        org.name = name
    if "time_zone" in data and data["time_zone"] is not None:
        tz = data["time_zone"].strip()
        if not tz:
            raise HTTPException(status_code=400, detail="Time zone is required")
        org.time_zone = tz
    if "public_phone" in data:
        phone = (data["public_phone"] or "").strip()
        org.public_phone = phone or None
    if "email" in data:
        email = (data["email"] or "").strip()
        org.email = email or None
    if "website" in data:
        site = (data["website"] or "").strip()
        org.website = site or None
    from datetime import UTC, datetime

    org.version = int(org.version or 1) + 1
    org.updated_at = datetime.now(UTC)
    await db.commit()
    await db.refresh(org)
    return _settings_payload(org)


@router.patch("/settings")
async def update_settings(
    organization_id: UUID,
    body: OrganizationSettingsUpdate,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    return await _apply_settings_update(organization_id, body, db, principal)


@router.put("/settings")
async def put_settings(
    organization_id: UUID,
    body: OrganizationSettingsUpdate,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    """Same as PATCH — some clients/proxies mishandle PATCH."""
    return await _apply_settings_update(organization_id, body, db, principal)
