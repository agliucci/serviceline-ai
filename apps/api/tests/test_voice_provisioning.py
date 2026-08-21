"""Voice provisioning helpers used on onboarding activate."""

from __future__ import annotations

from types import SimpleNamespace
from uuid import uuid4

import pytest
from app.db.models import BillingAccount, Organization, PhoneNumber, VoiceAgent
from app.db.session import get_session_factory
from app.services.voice_provisioning import (
    area_code_from_zip,
    ensure_voice_agent,
    normalize_e164,
    parse_area_code,
    provision_on_activate,
    purchase_serviceline_number,
)
from sqlalchemy import select


def test_normalize_e164() -> None:
    assert normalize_e164("(413) 555-0100") == "+14135550100"
    assert normalize_e164("14135550100") == "+14135550100"
    assert normalize_e164("+14135550100") == "+14135550100"
    assert normalize_e164("not-a-phone") is None
    assert normalize_e164("") is None


def test_parse_area_and_zip_hint() -> None:
    assert parse_area_code("413") == 413
    assert parse_area_code("013") is None
    assert area_code_from_zip("01085") == 413
    assert area_code_from_zip("62701") == 217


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

    class FakeFlow:
        def retrieve(self, _id: str):
            return SimpleNamespace(
                model_dump=lambda exclude_none=True: {
                    "conversation_flow_id": "flow_1",
                    "version": 2,
                    "model_choice": {"type": "cascading", "model": "gpt-4.1"},
                    "start_speaker": "agent",
                    "start_node_id": "start",
                    "global_prompt": "You are ServiceLine for Test HVAC.",
                    "nodes": [
                        {
                            "id": "start",
                            "name": "Welcome Node",
                            "type": "conversation",
                            "instruction": {
                                "type": "static_text",
                                "text": "Thanks for calling Test HVAC.",
                            },
                        }
                    ],
                    "tools": [],
                }
            )

        def create(self, **kwargs):
            assert "Test HVAC" not in kwargs.get("global_prompt", "")
            assert "Clone HVAC" in kwargs.get("global_prompt", "")
            assert kwargs["nodes"][0]["instruction"]["text"].startswith("Thanks for calling")
            return SimpleNamespace(conversation_flow_id="flow_cloned_org")

    class FakeAgent:
        def retrieve(self, _id: str):
            return SimpleNamespace(
                response_engine={
                    "type": "conversation-flow",
                    "conversation_flow_id": "flow_1",
                    "version": 2,
                },
                voice_id="retell-Cimo",
                language="en-US",
                post_call_analysis_data=[{"name": "intent", "type": "string"}],
                post_call_analysis_model=None,
            )

        def create(self, **kwargs):
            assert kwargs["webhook_url"] == "https://api.example.test/api/v1/webhooks/retell"
            assert kwargs["response_engine"] == {
                "type": "conversation-flow",
                "conversation_flow_id": "flow_cloned_org",
            }
            assert "version" not in kwargs["response_engine"]
            return SimpleNamespace(agent_id="agent_cloned_123")

    monkeypatch.setattr(
        "app.services.voice_provisioning.get_retell_client",
        lambda: SimpleNamespace(agent=FakeAgent(), conversation_flow=FakeFlow()),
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
        assert agent.provider_flow_id == "flow_cloned_org"


def test_scrub_response_engine_strips_version() -> None:
    from app.services.voice_provisioning import _scrub_response_engine

    assert _scrub_response_engine(
        {"type": "conversation-flow", "conversation_flow_id": "flow_x", "version": 3}
    ) == {"type": "conversation-flow", "conversation_flow_id": "flow_x"}


@pytest.mark.asyncio
async def test_provision_on_activate_saves_business_phone(monkeypatch: pytest.MonkeyPatch) -> None:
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
        assert out["phone_number"]["e164"] is None
        assert org.public_phone == f"+1{digits}"
        assert (org.onboarding_state or {}).get("number_connection", {}).get("business_e164") == (
            f"+1{digits}"
        )


@pytest.mark.asyncio
async def test_purchase_requires_billing_and_flag(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RETELL_ALLOW_NUMBER_PURCHASE", "false")
    from app.core.config import get_settings

    get_settings.cache_clear()

    factory = get_session_factory()
    async with factory() as db:
        org = Organization(
            id=uuid4(),
            name="Buy HVAC",
            slug=f"buy-{uuid4().hex[:6]}",
            status="test",
        )
        db.add(org)
        await db.flush()
        db.add(BillingAccount(organization_id=org.id, status="trialing"))
        await db.flush()
        out = await purchase_serviceline_number(db, org.id)
        assert out["status"] == "skipped"
        assert "RETELL_ALLOW_NUMBER_PURCHASE" in out["message"]


@pytest.mark.asyncio
async def test_purchase_serviceline_number_success(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RETELL_ALLOW_NUMBER_PURCHASE", "true")
    monkeypatch.setenv("RETELL_API_KEY", "key_live_test_not_placeholder")
    monkeypatch.setenv("RETELL_TEMPLATE_AGENT_ID", "agent_template_test")
    monkeypatch.setenv("PUBLIC_API_URL", "https://api.example.test")
    from app.core.config import get_settings

    get_settings.cache_clear()

    class FakePhone:
        def create(self, **kwargs):
            assert kwargs["inbound_agents"][0]["agent_id"] == "agent_cloned_123"
            assert kwargs["area_code"] == 413
            assert "inbound" in kwargs["inbound_webhook_url"]
            e164 = f"+1413{(uuid4().int % 10_000_000):07d}"
            return SimpleNamespace(phone_number=e164)

    class FakeFlow:
        def retrieve(self, _id: str):
            return SimpleNamespace(
                model_dump=lambda exclude_none=True: {
                    "model_choice": {"type": "cascading", "model": "gpt-4.1"},
                    "start_speaker": "agent",
                    "start_node_id": "start",
                    "global_prompt": "Assistant for Test HVAC.",
                    "nodes": [
                        {
                            "id": "start",
                            "name": "Welcome Node",
                            "type": "conversation",
                            "instruction": {
                                "type": "static_text",
                                "text": "Thanks for calling Test HVAC.",
                            },
                        }
                    ],
                    "tools": [],
                }
            )

        def create(self, **_kwargs):
            return SimpleNamespace(conversation_flow_id="flow_buy")

    class FakeAgent:
        def retrieve(self, _id: str):
            return SimpleNamespace(
                response_engine={"type": "conversation-flow", "conversation_flow_id": "flow_1"},
                voice_id="retell-Cimo",
                language="en-US",
                post_call_analysis_data=None,
                post_call_analysis_model=None,
            )

        def create(self, **_kwargs):
            return SimpleNamespace(agent_id="agent_cloned_123")

    monkeypatch.setattr(
        "app.services.voice_provisioning.get_retell_client",
        lambda: SimpleNamespace(
            agent=FakeAgent(), phone_number=FakePhone(), conversation_flow=FakeFlow()
        ),
    )
    monkeypatch.setattr("app.services.voice_provisioning.retell_configured", lambda: True)

    factory = get_session_factory()
    async with factory() as db:
        org = Organization(
            id=uuid4(),
            name="Buy HVAC",
            slug=f"buy2-{uuid4().hex[:6]}",
            status="test",
            public_phone="+14135550100",
            onboarding_state={"phone_number": {"preferred_area_code": "413"}},
        )
        db.add(org)
        await db.flush()
        db.add(BillingAccount(organization_id=org.id, status="trialing"))
        await db.flush()
        out = await purchase_serviceline_number(db, org.id)
        await db.commit()
        assert out["ok"] is True
        assert out["e164"]
        row = await db.scalar(select(PhoneNumber).where(PhoneNumber.organization_id == org.id))
        assert row is not None
        assert row.provider_number_id == out["e164"]
        assert row.status == "active"
