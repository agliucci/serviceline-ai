import json
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.db.models import Call, Organization, PhoneNumber, UsageRecord, WebhookEvent
from app.integrations.retell.signatures import sign_retell_body


@pytest.mark.asyncio
async def test_duplicate_webhook_does_not_double_usage(client, db) -> None:
    org = Organization(name="Hook Co", slug=f"hook-{uuid4().hex[:6]}", status="active")
    db.add(org)
    await db.flush()
    db.add(PhoneNumber(organization_id=org.id, e164=f"+1555555{uuid4().hex[:4]}", status="active"))
    provider_call_id = f"call_dup_{uuid4().hex}"
    call = Call(
        organization_id=org.id,
        provider_call_id=provider_call_id,
        correlation_id=str(uuid4()),
        status="started",
    )
    db.add(call)
    await db.commit()

    body = json.dumps(
        {
            "event": "call_ended",
            "call": {"call_id": provider_call_id, "duration_ms": 60000},
        }
    )
    sig = sign_retell_body(body, get_settings().retell_api_key or "test_retell_key")
    headers = {"x-retell-signature": sig, "content-type": "application/json"}
    first = await client.post("/api/v1/webhooks/retell", content=body, headers=headers)
    second = await client.post("/api/v1/webhooks/retell", content=body, headers=headers)
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json().get("duplicate") is True
    usage = (await db.scalars(select(UsageRecord).where(UsageRecord.call_id == call.id))).all()
    events = (await db.scalars(select(WebhookEvent).where(WebhookEvent.provider == "retell"))).all()
    assert len(usage) == 1
    assert len([e for e in events if e.provider_event_id and e.provider_event_id.startswith(provider_call_id)]) == 1


@pytest.mark.asyncio
async def test_retell_test_button_same_call_id_different_body_is_not_500(client, db) -> None:
    """Retell dashboard Test often mutates the sample payload while keeping call_id."""
    call_id = f"call_testbtn_{uuid4().hex}"
    key = get_settings().retell_api_key or "test_retell_key"
    first_body = json.dumps({"event": "call_started", "call": {"call_id": call_id, "n": 1}})
    second_body = json.dumps({"event": "call_started", "call": {"call_id": call_id, "n": 2}})
    first = await client.post(
        "/api/v1/webhooks/retell",
        content=first_body,
        headers={"x-retell-signature": sign_retell_body(first_body, key), "content-type": "application/json"},
    )
    second = await client.post(
        "/api/v1/webhooks/retell",
        content=second_body,
        headers={"x-retell-signature": sign_retell_body(second_body, key), "content-type": "application/json"},
    )
    assert first.status_code == 200
    assert second.status_code == 200
    assert second.json().get("duplicate") is True
