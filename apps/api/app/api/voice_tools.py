"""Retell custom tools. Tenant comes from call mapping, never from model args."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import (
    Call,
    Contact,
    EmergencyRule,
    Lead,
    Organization,
    PhoneNumber,
    Service,
    StaffTransferDestination,
)
from app.db.session import get_db
from app.integrations.calcom.client import CalComScheduler
from app.integrations.calcom.fixture import FixtureScheduler
from app.integrations.protocols import Scheduler
from app.integrations.retell.signatures import verify_retell_signature
from app.services.booking import book_appointment, create_hold
from app.services.service_area import check_service_area

router = APIRouter(prefix="/api/v1/voice/tools", tags=["voice-tools"])

ToolStatus = Literal["confirmed", "unavailable", "invalid", "temporary_failure", "requires_human"]


class ToolEnvelope(BaseModel):
    name: str
    args: dict[str, Any] = Field(default_factory=dict)
    call: dict[str, Any]


def get_scheduler() -> Scheduler:
    settings = get_settings()
    if settings.calcom_api_key:
        return CalComScheduler(settings)
    if settings.app_env in {"development", "test"} and settings.demo_mode:
        return FixtureScheduler()
    raise HTTPException(status_code=503, detail="Calendar provider is not configured")


async def parse_tool(request: Request) -> ToolEnvelope:
    raw = await request.body()
    settings = get_settings()
    signature = request.headers.get("x-retell-signature")
    if settings.retell_api_key or settings.app_env in {"staging", "production"}:
        if not verify_retell_signature(raw, signature, settings.retell_api_key):
            raise HTTPException(status_code=401, detail="Unauthorized")
    return ToolEnvelope.model_validate_json(raw)


async def _mapped_call(db: AsyncSession, provider_call_id: str) -> Call:
    call = await db.scalar(select(Call).where(Call.provider_call_id == provider_call_id))
    if call is None:
        raise HTTPException(status_code=404, detail="Unknown call")
    return call


def _tool_result(status: ToolStatus, **extra: Any) -> dict[str, Any]:
    return {"status": status, **extra}


@router.post("/identify_customer")
async def identify_customer(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    phone = payload.args.get("phone") or call.from_e164
    contact = await db.scalar(
        select(Contact).where(Contact.organization_id == call.organization_id, Contact.phone_e164 == phone)
    )
    if contact is None:
        return _tool_result("confirmed", customer_status="new", known_name=None)
    return _tool_result(
        "confirmed",
        customer_status="returning" if contact.returning_customer else "known",
        known_name=contact.display_name or contact.first_name,
        contact_id=str(contact.id),
    )


@router.post("/check_service_area")
async def check_area(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    zip_code = str(payload.args.get("zip_code") or "")
    result = await check_service_area(db, call.organization_id, zip_code)
    return result


@router.post("/get_business_information")
async def business_info(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    org = await db.get(Organization, call.organization_id)
    assert org is not None
    return _tool_result(
        "confirmed",
        company_name=org.name,
        time_zone=org.time_zone,
        public_phone=org.public_phone,
    )


@router.post("/get_service_options")
async def service_options(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    services = (
        await db.scalars(select(Service).where(Service.organization_id == call.organization_id, Service.offered.is_(True)))
    ).all()
    return _tool_result(
        "confirmed",
        services=[{"name": item.name, "category": item.category, "duration_minutes": item.duration_minutes} for item in services],
    )


@router.post("/check_availability")
async def availability(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    scheduler = get_scheduler()
    start = datetime.fromisoformat(str(payload.args["window_start"]))
    end = datetime.fromisoformat(str(payload.args["window_end"]))
    resource = str(payload.args.get("resource_key") or f"{call.organization_id}:default")
    slots = await scheduler.availability(resource, start, end, str(payload.args.get("time_zone") or "America/New_York"))
    if not slots:
        return _tool_result("unavailable", slots=[])
    return _tool_result(
        "confirmed",
        slots=[{"start": s.start.isoformat(), "end": s.end.isoformat(), "time_zone": s.time_zone} for s in slots[:5]],
    )


@router.post("/create_appointment_hold")
async def hold(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    idem = str(payload.args.get("idempotency_key") or payload.call["call_id"] + ":hold")
    result = await create_hold(
        db,
        get_scheduler(),
        organization_id=call.organization_id,
        resource_key=str(payload.args.get("resource_key") or f"{call.organization_id}:default"),
        start=datetime.fromisoformat(str(payload.args["start"])),
        end=datetime.fromisoformat(str(payload.args["end"])),
        time_zone=str(payload.args.get("time_zone") or "America/New_York"),
        call_id=call.id,
        idempotency_key=idem,
    )
    await db.commit()
    return result


@router.post("/book_appointment")
async def book(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    idem = str(payload.args.get("idempotency_key") or payload.call["call_id"] + ":book")
    result = await book_appointment(
        db,
        get_scheduler(),
        organization_id=call.organization_id,
        hold_id=UUID(str(payload.args["hold_id"])),
        attendee_name=str(payload.args.get("attendee_name") or "Caller"),
        attendee_email=str(payload.args.get("attendee_email") or "caller@example.com"),
        idempotency_key=idem,
        call_id=call.id,
        time_zone=str(payload.args.get("time_zone") or "America/New_York"),
    )
    await db.commit()
    return result


@router.post("/reschedule_appointment")
async def reschedule(payload: ToolEnvelope = Depends(parse_tool)) -> dict[str, Any]:
    return _tool_result("requires_human", reason="use_dashboard_or_hold_then_book")


@router.post("/cancel_appointment")
async def cancel(payload: ToolEnvelope = Depends(parse_tool)) -> dict[str, Any]:
    return _tool_result("requires_human", reason="confirm_with_staff_if_provider_ambiguous")


@router.post("/save_lead")
async def save_lead(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    args = payload.args
    phone = args.get("phone") or call.from_e164
    contact = await db.scalar(
        select(Contact).where(Contact.organization_id == call.organization_id, Contact.phone_e164 == phone)
    )
    if contact is None:
        contact = Contact(
            organization_id=call.organization_id,
            display_name=args.get("name"),
            first_name=args.get("name"),
            phone_e164=phone,
            preferred_contact_method=args.get("preferred_contact_method"),
        )
        db.add(contact)
        await db.flush()
    lead = Lead(
        organization_id=call.organization_id,
        contact_id=contact.id,
        source_call_id=call.id,
        status="callback" if args.get("callback") else "new",
        intent=args.get("intent"),
        urgency=args.get("urgency"),
        problem_description=args.get("problem_description"),
    )
    db.add(lead)
    await db.commit()
    return _tool_result("confirmed", lead_id=str(lead.id), booked=False)


@router.post("/get_transfer_destination")
async def transfer_dest(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    dest = await db.scalar(
        select(StaffTransferDestination)
        .where(
            StaffTransferDestination.organization_id == call.organization_id,
            StaffTransferDestination.active.is_(True),
        )
        .order_by(StaffTransferDestination.fallback_order)
    )
    if dest is None:
        return _tool_result("unavailable", reason="no_destination")
    return _tool_result("confirmed", destination_e164=dest.destination_e164, name=dest.name)


@router.post("/record_sms_consent")
async def sms_consent(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    granted = bool(payload.args.get("granted"))
    phone = payload.args.get("phone") or call.from_e164
    contact = await db.scalar(
        select(Contact).where(Contact.organization_id == call.organization_id, Contact.phone_e164 == phone)
    )
    if contact is None:
        return _tool_result("invalid", reason="unknown_contact")
    contact.sms_consent_status = "granted" if granted else "denied"
    contact.sms_consent_at = datetime.now(UTC)
    await db.commit()
    return _tool_result("confirmed")


@router.post("/send_confirmation")
async def send_confirmation(payload: ToolEnvelope = Depends(parse_tool)) -> dict[str, Any]:
    # Enqueued via outbox in full notification path; never claimed sent here without provider id.
    return _tool_result("temporary_failure", reason="queued_not_sent")


@router.post("/record_call_outcome")
async def record_outcome(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    call.outcome = payload.args.get("outcome")
    call.intent = payload.args.get("intent")
    call.urgency = payload.args.get("urgency")
    await db.commit()
    return _tool_result("confirmed")


@router.post("/evaluate_emergency")
async def evaluate_emergency(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    text = str(payload.args.get("utterance") or "").lower()
    rules = (
        await db.scalars(select(EmergencyRule).where(EmergencyRule.organization_id == call.organization_id))
    ).all()
    for rule in rules:
        if any(keyword.lower() in text for keyword in rule.trigger_keywords):
            return _tool_result(
                "requires_human",
                emergency=True,
                script=rule.transfer_911_language,
                allow_diagnosis=False,
            )
    return _tool_result("confirmed", emergency=False)
