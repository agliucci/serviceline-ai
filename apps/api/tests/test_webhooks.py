import json
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.db.models import Call, CallAnalysis, Organization, PhoneNumber, UsageRecord, WebhookEvent
from app.integrations.retell.signatures import sign_retell_body
from app.services.call_analysis import extract_analysis_fields


def test_extract_analysis_infers_intent_when_custom_missing() -> None:
    fields = extract_analysis_fields(
        {
            "transcript": "Agent: How can I help?\nUser: My air conditioner is broken.",
            "call_analysis": {
                "call_summary": "Caller scheduled a repair for their air conditioner and booked an appointment for August 24th at 8:30 AM Central Time.",
                "user_sentiment": "Positive",
                "custom_analysis_data": {},
            },
        }
    )
    assert fields["intent"] == "repair"
    assert fields["urgency"] == "routine"
    assert fields["outcome"] == "booked"
    assert fields["summary"]
    assert "agent collected" not in fields["summary"].lower()
    assert "repair" in fields["summary"].lower() or "air conditioner" in fields["summary"].lower()


@pytest.mark.asyncio
async def test_call_analyzed_persists_intent_and_transcript(client, db) -> None:
    org = Organization(name="Analyze Co", slug=f"analyze-{uuid4().hex[:6]}", status="active")
    db.add(org)
    await db.flush()
    provider_call_id = f"call_an_{uuid4().hex}"
    call = Call(
        organization_id=org.id,
        provider_call_id=provider_call_id,
        correlation_id=str(uuid4()),
        status="ended",
        transcript_permitted=True,
    )
    db.add(call)
    await db.commit()

    body = json.dumps(
        {
            "event": "call_analyzed",
            "call": {
                "call_id": provider_call_id,
                "duration_ms": 90000,
                "transcript": "User: I need a furnace repair today.",
                "call_analysis": {
                    "call_summary": "Caller needs urgent furnace repair.",
                    "user_sentiment": "Neutral",
                    "custom_analysis_data": {
                        "intent": "repair",
                        "urgency": "urgent",
                        "outcome": "callback",
                    },
                },
            },
        }
    )
    sig = sign_retell_body(body, get_settings().retell_api_key or "test_retell_key")
    res = await client.post(
        "/api/v1/webhooks/retell",
        content=body,
        headers={"x-retell-signature": sig, "content-type": "application/json"},
    )
    assert res.status_code == 200
    await db.refresh(call)
    assert call.status == "analyzed"
    assert call.intent == "repair"
    assert call.urgency == "urgent"
    assert call.outcome == "callback"
    analysis = await db.scalar(select(CallAnalysis).where(CallAnalysis.call_id == call.id))
    assert analysis is not None
    assert analysis.summary
    assert analysis.transcript_stored is True
    assert "furnace" in (analysis.structured or {}).get("transcript", "")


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
