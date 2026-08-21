"""Voice provisioning helpers used on onboarding activate."""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.db.models import Organization, PhoneNumber, VoiceAgent
from app.db.session import get_session_factory
from app.services.voice_provisioning import (
    ensure_phone_number,
    ensure_voice_agent,
    normalize_e164,
    provision_on_activate,
)
from sqlalchemy import select


def test_normalize_e164() -> None:
    assert normalize_e164("(413) 555-0100") == "+14135550100"
    assert normalize_e164("14135550100") == "+14135550100"
    assert normalize_e164("+14135550100") == "+14135550100"
    assert normalize_e164("not-a-phone") is None
    assert normalize_e164("") is None


@pytest.mark.asyncio
async def test_ensure_voice_agent_draft_without_template(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RETELL_TEMPLATE_AGENT_ID", "")
    from app.core.config import get_settings

    get_settings.cache_clear()

    factory = get_session_factory()
    async with factory() as db:
        org = Organization(
            id=uuid4(),
            name="Provision HVAC",
            slug=f"prov-{uuid4().hex[:6]}",
            status="incomplete",
        )
        db.add(org)
        await db.flush()
        result = await ensure_voice_agent(db, org)
        await db.commit()
        assert result["created"] is True
        assert result["provider_agent_id"] is None
        agent = await db.scalar(select(VoiceAgent).where(VoiceAgent.organization_id == org.id))
        assert agent is not None
        assert agent.status == "draft"


@pytest.mark.asyncio
async def test_ensure_voice_agent_clones_template(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RETELL_TEMPLATE_AGENT_ID", "agent_template_test")
    monkeypatch.setenv("RETELL_API_KEY", "key_live_test_not_placeholder")
    monkeypatch.setenv("PUBLIC_API_URL", "https://api.example.test")
    from app.core.config import get_settings

    get_settings.cache_clear()

    class FakeAgent:
        def retrieve(self, _id: str):
            return SimpleNamespace(
                response_engine={"type": "conversation-flow", "conversation_flow_id": "flow_1"},
                voice_id="retell-Cimo",
                language="en-US",
                post_call_analysis_data=[{"name": "intent", "type": "string"}],
                post_call_analysis_model=None,
            )

        def create(self, **kwargs):
            assert kwargs["webhook_url"] == "https://api.example.test/api/v1/webhooks/retell"
            assert kwargs["response_engine"]["conversation_flow_id"] == "flow_1"
            return SimpleNamespace(agent_id="agent_cloned_123")

    monkeypatch.setattr(
        "app.services.voice_provisioning.get_retell_client",
        lambda: SimpleNamespace(agent=FakeAgent()),
    )
    monkeypatch.setattr("app.services.voice_provisioning.retell_configured", lambda: True)

    factory = get_session_factory()
    async with factory() as db:
        org = Organization(
            id=uuid4(),
            name="Clone HVAC",
            slug=f"clone-{uuid4().hex[:6]}",
            status="incomplete",
        )
        db.add(org)
        await db.flush()
        result = await ensure_voice_agent(db, org)
        await db.commit()
        assert result["ok"] is True
        assert result["provider_agent_id"] == "agent_cloned_123"
        agent = await db.scalar(select(VoiceAgent).where(VoiceAgent.organization_id == org.id))
        assert agent is not None
        assert agent.status == "test"
        assert agent.provider_agent_id == "agent_cloned_123"


@pytest.mark.asyncio
async def test_ensure_phone_pending_from_existing() -> None:
    factory = get_session_factory()
    async with factory() as db:
        org = Organization(
            id=uuid4(),
            name="Phone HVAC",
            slug=f"phone-{uuid4().hex[:6]}",
            status="incomplete",
        )
        db.add(org)
        await db.flush()
        digits = f"413{(uuid4().int % 10_000_000):07d}"
        result = await ensure_phone_number(db, org, existing_number=digits)
        await db.commit()
        assert result["created"] is True
        assert result["e164"] == f"+1{digits}"
        assert result["status"] == "pending"
        row = await db.scalar(select(PhoneNumber).where(PhoneNumber.organization_id == org.id))
        assert row is not None
        assert row.e164 == f"+1{digits}"


@pytest.mark.asyncio
async def test_provision_on_activate_reads_phone_step(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RETELL_TEMPLATE_AGENT_ID", "")
    from app.core.config import get_settings

    get_settings.cache_clear()

    factory = get_session_factory()
    async with factory() as db:
        digits = f"413{(uuid4().int % 10_000_000):07d}"
        org = Organization(
            id=uuid4(),
            name="Activate HVAC",
            slug=f"act-{uuid4().hex[:6]}",
            status="incomplete",
            onboarding_state={"phone_number": {"existing_number": f"+1{digits}"}},
        )
        db.add(org)
        await db.flush()
        out = await provision_on_activate(db, org, onboarding_state=org.onboarding_state)
        await db.commit()
        assert out["voice_agent"]["created"] is True
        assert out["phone_number"]["e164"] == f"+1{digits}"
