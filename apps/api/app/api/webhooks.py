"""Inbound Retell webhook + lifecycle events. Persist first, process async."""

from __future__ import annotations

import hashlib
import json
import logging
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.crypto import encrypt_secret
from app.db.models import Call, Organization, PhoneNumber, UsageRecord, VoiceAgent, WebhookEvent
from app.db.session import get_db
from app.integrations.retell.signatures import verify_retell_signature
from app.services.billing import live_telephony_allowed
from app.services.call_analysis import apply_call_analysis

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


async def _require_retell(request: Request) -> bytes:
    raw = await request.body()
    settings = get_settings()
    if not verify_retell_signature(raw, request.headers.get("x-retell-signature"), settings.retell_api_key):
        if settings.app_env in {"staging", "production"} or settings.retell_api_key:
            raise HTTPException(status_code=401, detail="Unauthorized")
    return raw


def _as_dict(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def _duration_seconds(call_obj: dict) -> int:
    raw_ms = call_obj.get("duration_ms")
    raw_s = call_obj.get("duration")
    try:
        if raw_ms is not None and str(raw_ms).strip() != "":
            return max(0, int(raw_ms) // 1000)
        if raw_s is not None and str(raw_s).strip() != "":
            return max(0, int(raw_s))
    except (TypeError, ValueError):
        return 0
    return 0


@router.post("/retell/inbound")
async def retell_inbound(request: Request, db: AsyncSession = Depends(get_db)) -> dict:
    raw = await _require_retell(request)
    payload = json.loads(raw.decode("utf-8"))
    event = payload.get("event") or payload
    call_inbound = payload.get("call_inbound") or payload
    to_number = call_inbound.get("to_number") or payload.get("to_number")
    from_number = call_inbound.get("from_number") or payload.get("from_number")
    provider_call_id = call_inbound.get("call_id") or payload.get("call_id") or str(uuid4())

    number = await db.scalar(select(PhoneNumber).where(PhoneNumber.e164 == to_number))
    if number is None or number.status not in {"active", "pending"}:
        return {"call_inbound": {"reject": True}}

    org = await db.get(Organization, number.organization_id)
    if org is None or org.status in {"suspended", "disabled"}:
        return {"call_inbound": {"reject": True}}
    if org.status != "test" and not await live_telephony_allowed(db, org.id):
        return {"call_inbound": {"reject": True}}

    agent = await db.scalar(
        select(VoiceAgent).where(
            VoiceAgent.organization_id == org.id,
            VoiceAgent.status.in_(["published", "test"]),
        )
    )
    call = await db.scalar(select(Call).where(Call.provider_call_id == provider_call_id))
    if call is None:
        call = Call(
            organization_id=org.id,
            location_id=number.location_id,
            phone_number_id=number.id,
            voice_agent_id=agent.id if agent else None,
            provider_call_id=provider_call_id,
            from_e164=from_number,
            to_e164=to_number,
            status="started",
            started_at=datetime.now(UTC),
            correlation_id=str(uuid4()),
            recording_enabled=False,
        )
        db.add(call)
        await db.commit()

    dynamic = {
        "company_name": org.name,
        "time_zone": org.time_zone,
        "ai_disclosure": "I am an automated assistant.",
    }
    response: dict = {
        "call_inbound": {
            "dynamic_variables": dynamic,
            "metadata": {
                "organization_id": str(org.id),
                "location_id": str(number.location_id) if number.location_id else "",
                "correlation_id": call.correlation_id,
            },
        }
    }
    if agent and agent.provider_agent_id:
        response["call_inbound"]["override_agent_id"] = agent.provider_agent_id
    return response


@router.post("/retell")
async def retell_lifecycle(request: Request, db: AsyncSession = Depends(get_db)) -> dict:
    raw = await _require_retell(request)
    try:
        payload = json.loads(raw.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON") from None
    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Invalid JSON object")

    event_type = str(payload.get("event") or payload.get("event_type") or "unknown")
    call_obj = _as_dict(payload.get("call")) or payload
    event_hash = hashlib.sha256(raw).hexdigest()
    call_key = str(payload.get("event_id") or call_obj.get("call_id") or "")
    # Retell dashboard "Test" often reuses the same call_id with a mutated body.
    # Prefer stable provider ids when call_id exists; otherwise include hash so
    # empty/test events do not collide on the unique (provider, provider_event_id) index.
    provider_event_id = f"{call_key}:{event_type}" if call_key else f"{event_hash[:16]}:{event_type}"

    existing = await db.scalar(
        select(WebhookEvent).where(
            WebhookEvent.provider == "retell",
            (WebhookEvent.event_hash == event_hash) | (WebhookEvent.provider_event_id == provider_event_id),
        )
    )
    if existing:
        return {"ok": True, "duplicate": True}

    settings = get_settings()
    row = WebhookEvent(
        provider="retell",
        provider_event_id=provider_event_id,
        event_hash=event_hash,
        event_type=event_type,
        payload_encrypted=encrypt_secret(raw.decode("utf-8"), settings.credential_encryption_key),
        encryption_key_version=1,
        process_status="received",
        retain_until=datetime.now(UTC) + timedelta(days=30),
    )
    db.add(row)

    call = None
    provider_call_id = call_obj.get("call_id")
    if provider_call_id:
        call = await db.scalar(select(Call).where(Call.provider_call_id == provider_call_id))

    # Web test calls never hit /inbound — create the Call from agent_id so tools can resolve tenant.
    # Phone calls: prefer the DID (to_number) so shared agents cannot attach to the wrong org.
    if call is None and provider_call_id and event_type == "call_started":
        to_number = call_obj.get("to_number")
        number = None
        if to_number:
            number = await db.scalar(select(PhoneNumber).where(PhoneNumber.e164 == to_number))
        agent = None
        organization_id = None
        location_id = None
        phone_number_id = None
        if number is not None and number.status in {"active", "pending"}:
            organization_id = number.organization_id
            location_id = number.location_id
            phone_number_id = number.id
            agent = await db.scalar(
                select(VoiceAgent).where(
                    VoiceAgent.organization_id == number.organization_id,
                    VoiceAgent.status.in_(["published", "test"]),
                )
            )
        if organization_id is None:
            agent_id = str(call_obj.get("agent_id") or "")
            if agent_id:
                agent = await db.scalar(
                    select(VoiceAgent).where(VoiceAgent.provider_agent_id == agent_id)
                )
            if agent is not None:
                organization_id = agent.organization_id
                location_id = agent.location_id
        if organization_id is not None:
            call = Call(
                organization_id=organization_id,
                location_id=location_id,
                phone_number_id=phone_number_id,
                voice_agent_id=agent.id if agent else None,
                provider_call_id=str(provider_call_id),
                from_e164=call_obj.get("from_number"),
                to_e164=call_obj.get("to_number"),
                status="started",
                started_at=datetime.now(UTC),
                correlation_id=str(uuid4()),
                recording_enabled=False,
            )
            db.add(call)

    if call is not None:
        row.organization_id = call.organization_id
        if event_type in {"call_ended", "call_analyzed"}:
            duration = _duration_seconds(call_obj)
            call.status = "ended" if event_type == "call_ended" else "analyzed"
            call.ended_at = datetime.now(UTC)
            if duration > 0 or call.duration_seconds is None:
                call.duration_seconds = duration
                call.billable_seconds = duration
            if event_type == "call_ended" and duration >= 0:
                existing_usage = await db.scalar(
                    select(UsageRecord).where(UsageRecord.call_id == call.id)
                )
                if existing_usage is None:
                    today = datetime.now(UTC).date()
                    start = today.replace(day=1)
                    db.add(
                        UsageRecord(
                            organization_id=call.organization_id,
                            call_id=call.id,
                            provider_event_id=provider_event_id,
                            billing_period_start=start,
                            billing_period_end=today,
                            billable_seconds=duration,
                            stripe_meter_identifier=str(uuid4()),
                        )
                    )
                    # Deterministic identifier overwrite: usage_records.id after flush
            if event_type == "call_analyzed":
                await apply_call_analysis(db, call, call_obj if isinstance(call_obj, dict) else {})
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        return {"ok": True, "duplicate": True}

    usage = None
    if call is not None:
        usage = await db.scalar(select(UsageRecord).where(UsageRecord.call_id == call.id))
    if usage is not None:
        usage.stripe_meter_identifier = str(usage.id)
        from app.services.stripe_meters import enqueue_stripe_meter_submit

        enqueue_stripe_meter_submit(db, usage_record_id=usage.id)
    row.process_status = "processed"
    row.processed_at = datetime.now(UTC)
    await db.commit()
    if usage is not None:
        try:
            from app.tasks.broker import drain_outbox

            drain_outbox.send()
        except Exception:
            logging.getLogger(__name__).exception("drain_outbox_enqueue_failed")
    return {"ok": True}


@router.post("/stripe")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)) -> dict:
    """Signed Stripe webhooks. Tenant from metadata / customer mapping — never from query params."""
    raw = await request.body()
    settings = get_settings()
    if not (settings.stripe_webhook_secret or "").strip():
        raise HTTPException(status_code=503, detail="Stripe webhooks not configured")
    try:
        from app.integrations.stripe.client import construct_event

        event = construct_event(raw, request.headers.get("stripe-signature"), settings)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Unauthorized") from exc

    from app.services.stripe_webhooks import process_stripe_event

    # stripe.Event behaves like a dict
    payload = event.to_dict() if hasattr(event, "to_dict") else dict(event)
    result = await process_stripe_event(db, payload)
    await db.commit()
    if result.get("phone_provision_enqueued"):
        try:
            from app.tasks.broker import drain_outbox

            drain_outbox.send()
        except Exception:
            logging.getLogger(__name__).exception("drain_outbox_enqueue_failed")
    return {"ok": True, **result}
