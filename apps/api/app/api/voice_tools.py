"""Retell custom tools. Tenant comes from call mapping, never from model args."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import (
    Appointment,
    Call,
    Contact,
    ContactAddress,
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


def _scheduler_resource_key(args: dict[str, Any]) -> str:
    """Prefer explicit resource_key, else CALCOM_DEFAULT_EVENT_TYPE_ID."""
    raw = args.get("resource_key") or args.get("event_type_id")
    if raw is not None and str(raw).strip():
        return str(raw).strip()
    settings = get_settings()
    default = (settings.calcom_default_event_type_id or "").strip()
    if default:
        return default
    if settings.calcom_api_key:
        raise HTTPException(
            status_code=503,
            detail="Calendar event type is not configured (set CALCOM_DEFAULT_EVENT_TYPE_ID)",
        )
    # Fixture/demo path: any stable key works when slots are seeded to match.
    return "demo-default"


def _parse_iso_dt(value: object) -> datetime:
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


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
    time_zone = str(payload.args.get("time_zone") or "America/New_York")
    if "window_start" in payload.args and "window_end" in payload.args:
        start = _parse_iso_dt(payload.args["window_start"])
        end = _parse_iso_dt(payload.args["window_end"])
    else:
        # Voice-friendly default: next 7 days from now (UTC).
        days = int(payload.args.get("days_ahead") or 7)
        start = datetime.now(UTC)
        end = start + timedelta(days=max(1, min(days, 21)))
    resource = _scheduler_resource_key(payload.args)
    try:
        slots = await scheduler.availability(resource, start, end, time_zone)
    except Exception as exc:  # noqa: BLE001 — surface temporary provider failures to the agent
        return _tool_result("temporary_failure", reason=type(exc).__name__, detail=str(exc)[:200])
    if not slots:
        return _tool_result("unavailable", slots=[], resource_key=resource)
    return _tool_result(
        "confirmed",
        resource_key=resource,
        slots=[
            {
                "start": s.start.isoformat(),
                "end": s.end.isoformat(),
                "time_zone": s.time_zone,
                "resource_key": resource,
            }
            for s in slots[:5]
        ],
    )


@router.post("/create_appointment_hold")
async def hold(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    idem = str(payload.args.get("idempotency_key") or payload.call["call_id"] + ":hold")
    start = _parse_iso_dt(payload.args["start"])
    if payload.args.get("end"):
        end = _parse_iso_dt(payload.args["end"])
    else:
        end = start + timedelta(minutes=int(payload.args.get("duration_minutes") or 30))
    if end <= start:
        end = start + timedelta(minutes=int(payload.args.get("duration_minutes") or 30))
    result = await create_hold(
        db,
        get_scheduler(),
        organization_id=call.organization_id,
        resource_key=_scheduler_resource_key(payload.args),
        start=start,
        end=end,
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
    email = str(payload.args.get("attendee_email") or "").strip()
    if not email or "@" not in email:
        return _tool_result("invalid", reason="attendee_email_required")
    attendee_name = str(payload.args.get("attendee_name") or "Caller")
    contact = await _upsert_contact(
        db,
        organization_id=call.organization_id,
        phone=payload.args.get("phone") or call.from_e164,
        name=attendee_name,
        email=email,
        preferred_contact_method="email",
    )
    if contact is not None:
        await _upsert_service_address(
            db,
            organization_id=call.organization_id,
            contact=contact,
            args=payload.args,
        )
    result = await book_appointment(
        db,
        get_scheduler(),
        organization_id=call.organization_id,
        hold_id=UUID(str(payload.args["hold_id"])),
        attendee_name=attendee_name,
        attendee_email=email,
        idempotency_key=idem,
        call_id=call.id,
        contact_id=contact.id if contact else None,
        time_zone=str(payload.args.get("time_zone") or "America/New_York"),
    )
    if contact is not None:
        call.contact_id = contact.id
        if result.get("appointment_id"):
            # Keep contact linked on the appointment via booking service contact_id.
            pass
    await db.commit()
    if result.get("status") == "confirmed" and result.get("appointment_id"):
        try:
            from app.tasks.broker import drain_outbox

            drain_outbox.send()
        except Exception:  # noqa: BLE001 — booking already committed; worker/cron can retry
            pass
    if contact is not None:
        result = {
            **result,
            "contact_id": str(contact.id),
            "first_name": contact.first_name,
            "last_name": contact.last_name,
            "phone": contact.phone_e164,
            "email": contact.email,
        }
    return result


@router.post("/reschedule_appointment")
async def reschedule(payload: ToolEnvelope = Depends(parse_tool)) -> dict[str, Any]:
    return _tool_result("requires_human", reason="use_dashboard_or_hold_then_book")

@router.post("/cancel_appointment")
async def cancel(payload: ToolEnvelope = Depends(parse_tool)) -> dict[str, Any]:
    return _tool_result("requires_human", reason="confirm_with_staff_if_provider_ambiguous")


def _normalize_lead_urgency(raw: object) -> str | None:
    """Map Retell/LLM phrasing onto leads.urgency check constraint."""
    if raw is None:
        return None
    value = str(raw).strip().lower().replace("-", "_").replace(" ", "_")
    aliases = {
        "routine": "routine",
        "low": "routine",
        "normal": "routine",
        "urgent": "urgent",
        "high": "urgent",
        "asap": "urgent",
        "emergency": "emergency",
        "emergent": "emergency",
    }
    return aliases.get(value)


def _normalize_contact_method(raw: object) -> str | None:
    if raw is None:
        return None
    value = str(raw).strip().lower()
    return value if value in {"phone", "sms", "email"} else None


def _normalize_phone_e164(raw: object | None, fallback: str | None = None) -> str | None:
    candidate = str(raw or fallback or "").strip()
    if not candidate:
        return None
    digits = "".join(ch for ch in candidate if ch.isdigit())
    if len(digits) == 10:
        return f"+1{digits}"
    if len(digits) == 11 and digits.startswith("1"):
        return f"+{digits}"
    if candidate.startswith("+") and digits:
        return f"+{digits}"
    return candidate


def _split_name(raw: object | None) -> tuple[str | None, str | None, str | None]:
    if raw is None:
        return None, None, None
    full = " ".join(str(raw).strip().split())
    if not full:
        return None, None, None
    parts = full.split(" ", 1)
    first = parts[0]
    last = parts[1] if len(parts) > 1 else None
    return full, first, last


async def _upsert_contact(
    db: AsyncSession,
    *,
    organization_id: UUID,
    phone: str | None,
    name: object | None = None,
    email: object | None = None,
    preferred_contact_method: object | None = None,
) -> Contact | None:
    phone_e164 = _normalize_phone_e164(phone)
    if not phone_e164:
        return None
    # Match common variants so we do not create duplicate contacts.
    digits = "".join(ch for ch in phone_e164 if ch.isdigit())
    variants = {phone_e164, digits, f"+{digits}"}
    if len(digits) == 11 and digits.startswith("1"):
        variants.add(digits[1:])
        variants.add(f"+{digits}")
    contact = await db.scalar(
        select(Contact).where(
            Contact.organization_id == organization_id,
            Contact.phone_e164.in_(list(variants)),
        )
    )
    display, first, last = _split_name(name)
    email_value = str(email).strip() if email else None
    if email_value and "@" not in email_value:
        email_value = None
    method = _normalize_contact_method(preferred_contact_method)
    if contact is None:
        contact = Contact(
            organization_id=organization_id,
            phone_e164=phone_e164,
            display_name=display,
            first_name=first,
            last_name=last,
            email=email_value,
            preferred_contact_method=method,
        )
        db.add(contact)
        await db.flush()
        return contact
    contact.phone_e164 = phone_e164
    if display:
        contact.display_name = display
        contact.first_name = first
        contact.last_name = last
    if email_value:
        contact.email = email_value
    if method:
        contact.preferred_contact_method = method
    await db.flush()
    return contact


async def _upsert_service_address(
    db: AsyncSession,
    *,
    organization_id: UUID,
    contact: Contact,
    args: dict[str, Any],
) -> ContactAddress | None:
    street1 = str(
        args.get("street1")
        or args.get("street")
        or args.get("address")
        or args.get("service_address")
        or ""
    ).strip()
    city = str(args.get("city") or "").strip() or None
    region = str(args.get("region") or args.get("state") or "").strip() or None
    postal = str(args.get("postal_code") or args.get("zip_code") or args.get("zip") or "").strip() or None
    if not street1 and not postal:
        return None
    existing = await db.scalar(
        select(ContactAddress).where(
            ContactAddress.organization_id == organization_id,
            ContactAddress.contact_id == contact.id,
            ContactAddress.is_service_address == True,  # noqa: E712
        )
    )
    if existing is None:
        existing = ContactAddress(
            organization_id=organization_id,
            contact_id=contact.id,
            is_service_address=True,
            country_code="US",
        )
        db.add(existing)
    if street1:
        existing.street1 = street1
    if city:
        existing.city = city
    if region:
        existing.region = region
    if postal:
        existing.postal_code = postal
    await db.flush()
    return existing


@router.post("/save_lead")
async def save_lead(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    call = await _mapped_call(db, payload.call["call_id"])
    args = payload.args
    contact = await _upsert_contact(
        db,
        organization_id=call.organization_id,
        phone=args.get("phone") or call.from_e164,
        name=args.get("name") or args.get("attendee_name"),
        email=args.get("email") or args.get("attendee_email"),
        preferred_contact_method=args.get("preferred_contact_method"),
    )
    if contact is None:
        return _tool_result("invalid", reason="phone_required")
    address = await _upsert_service_address(
        db, organization_id=call.organization_id, contact=contact, args=args
    )
    lead = Lead(
        organization_id=call.organization_id,
        contact_id=contact.id,
        source_call_id=call.id,
        status="callback" if args.get("callback") else "new",
        intent=args.get("intent"),
        urgency=_normalize_lead_urgency(args.get("urgency")),
        problem_description=args.get("problem_description") or args.get("problem"),
    )
    db.add(lead)
    call.contact_id = contact.id
    call.lead_id = lead.id
    from app.services.jobber_sync import enqueue_jobber_lead_sync

    enqueue_jobber_lead_sync(db, organization_id=call.organization_id, lead_id=lead.id)
    await db.commit()
    try:
        from app.tasks.broker import drain_outbox

        drain_outbox.send()
    except Exception:
        pass
    return _tool_result(
        "confirmed",
        lead_id=str(lead.id),
        contact_id=str(contact.id),
        booked=False,
        first_name=contact.first_name,
        last_name=contact.last_name,
        phone=contact.phone_e164,
        email=contact.email,
        street1=address.street1 if address else None,
        city=address.city if address else None,
        postal_code=address.postal_code if address else None,
    )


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
async def send_confirmation(
    payload: ToolEnvelope = Depends(parse_tool),
    db: AsyncSession = Depends(get_db),
) -> dict[str, Any]:
    """Enqueue confirmation for a booked appointment. Never claim sent without a provider id."""
    call = await _mapped_call(db, payload.call["call_id"])
    appointment_id_raw = payload.args.get("appointment_id")
    appointment = None
    if appointment_id_raw:
        appointment = await db.get(Appointment, UUID(str(appointment_id_raw)))
    if appointment is None:
        appointment = await db.scalar(
            select(Appointment)
            .where(
                Appointment.organization_id == call.organization_id,
                Appointment.call_id == call.id,
                Appointment.status == "confirmed",
            )
            .order_by(Appointment.start_at.desc())
            .limit(1)
        )
    if appointment is None or appointment.organization_id != call.organization_id:
        return _tool_result("invalid", reason="appointment_required")

    from app.services.notifications import enqueue_appointment_confirmation

    enqueue_appointment_confirmation(
        db, organization_id=call.organization_id, appointment_id=appointment.id
    )
    await db.commit()
    try:
        from app.tasks.broker import drain_outbox

        drain_outbox.send()
    except Exception:  # noqa: BLE001
        pass
    return _tool_result(
        "temporary_failure",
        reason="queued_for_delivery",
        appointment_id=str(appointment.id),
        note="Confirmation queued; do not tell the caller it was texted/emailed until staff confirm.",
    )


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
