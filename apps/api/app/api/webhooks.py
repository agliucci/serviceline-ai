"""Inbound Retell webhook + lifecycle events. Persist first, process async."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.crypto import encrypt_secret
from app.db.models import Call, Organization, PhoneNumber, UsageRecord, VoiceAgent, WebhookEvent
from app.db.session import get_db
from app.integrations.retell.signatures import verify_retell_signature
from app.services.billing import live_telephony_allowed

router = APIRouter(prefix="/api/v1/webhooks", tags=["webhooks"])


async def _require_retell(request: Request) -> bytes:
    raw = await request.body()
    settings = get_settings()
    if not verify_retell_signature(raw, request.headers.get("x-retell-signature"), settings.retell_api_key):
        if settings.app_env in {"staging", "production"} or settings.retell_api_key:
            raise HTTPException(status_code=401, detail="Unauthorized")
    return raw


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
    payload = json.loads(raw.decode("utf-8"))
    event_type = payload.get("event") or payload.get("event_type") or "unknown"
    call_obj = payload.get("call") or payload
    provider_event_id = str(
        payload.get("event_id") or call_obj.get("call_id") or ""
    ) + ":" + event_type
    event_hash = hashlib.sha256(raw).hexdigest()
    existing = await db.scalar(select(WebhookEvent).where(WebhookEvent.event_hash == event_hash))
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

    call = await db.scalar(select(Call).where(Call.provider_call_id == call_obj.get("call_id")))
    if call is not None:
        row.organization_id = call.organization_id
        if event_type in {"call_ended", "call_analyzed"}:
            duration = int(call_obj.get("duration_ms") or 0) // 1000 or int(call_obj.get("duration") or 0)
            call.status = "ended" if event_type == "call_ended" else "analyzed"
            call.ended_at = datetime.now(UTC)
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
    await db.flush()
    usage = await db.scalar(select(UsageRecord).where(UsageRecord.call_id == call.id)) if call else None
    if usage is not None:
        usage.stripe_meter_identifier = str(usage.id)
    row.process_status = "processed"
    row.processed_at = datetime.now(UTC)
    await db.commit()
    return {"ok": True}
