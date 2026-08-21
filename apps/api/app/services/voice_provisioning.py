"""Provision Retell voice agents and ServiceLine phone numbers.

Agent clone runs on onboarding finish. Phone purchase runs only after Stripe
trialing/active, when RETELL_ALLOW_NUMBER_PURCHASE is true.
"""

from __future__ import annotations

import logging
import re
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import (
    BusinessLocation,
    Organization,
    OutboxEvent,
    PhoneNumber,
    ServiceAreaRule,
    VoiceAgent,
)
from app.integrations.retell.client import (
    RetellNotConfiguredError,
    get_retell_client,
    retell_configured,
)
from app.services.billing import LIVE_OK

logger = logging.getLogger(__name__)

_E164_RE = re.compile(r"^\+[1-9]\d{7,14}$")
_AREA_RE = re.compile(r"^[2-9]\d{2}$")

# Common ZIP3 → NPA hints (not exhaustive). Prefer business phone / explicit area code.
_ZIP3_TO_AREA: dict[str, int] = {
    "010": 413,
    "011": 413,
    "012": 413,
    "013": 413,
    "021": 617,
    "022": 617,
    "024": 781,
    "100": 212,
    "101": 212,
    "112": 718,
    "600": 312,
    "606": 312,
    "627": 217,
    "850": 850,
    "900": 213,
    "902": 310,
    "941": 415,
}


def normalize_e164(raw: object | None) -> str | None:
    candidate = str(raw or "").strip()
    if not candidate:
        return None
    digits = "".join(ch for ch in candidate if ch.isdigit())
    if len(digits) == 10:
        out = f"+1{digits}"
    elif len(digits) == 11 and digits.startswith("1"):
        out = f"+{digits}"
    elif candidate.startswith("+") and digits:
        out = f"+{digits}"
    else:
        return None
    return out if _E164_RE.match(out) else None


def parse_area_code(raw: object | None) -> int | None:
    digits = "".join(ch for ch in str(raw or "") if ch.isdigit())
    if len(digits) >= 3:
        npa = digits[:3]
        if _AREA_RE.match(npa):
            return int(npa)
    return None


def area_code_from_e164(e164: str | None) -> int | None:
    if not e164 or not e164.startswith("+1") or len(e164) < 5:
        return None
    return parse_area_code(e164[2:5])


def area_code_from_zip(zip_code: str | None) -> int | None:
    digits = "".join(ch for ch in str(zip_code or "") if ch.isdigit())
    if len(digits) < 3:
        return None
    return _ZIP3_TO_AREA.get(digits[:3])


def _scrub_analysis_fields(fields: list[Any] | None) -> list[dict[str, Any]] | None:
    if not fields:
        return None
    cleaned: list[dict[str, Any]] = []
    for item in fields:
        raw = item.model_dump() if hasattr(item, "model_dump") else dict(item)
        row = {k: v for k, v in raw.items() if v is not None and k != "conditional_prompt"}
        if "name" in row and "type" in row:
            cleaned.append(row)
    return cleaned or None


def _scrub_response_engine(engine_payload: dict[str, Any]) -> dict[str, Any]:
    """Strip version pins — Retell rejects version > 0 when creating a new agent."""
    engine_type = str(engine_payload.get("type") or "")
    if engine_type == "conversation-flow":
        flow_id = engine_payload.get("conversation_flow_id")
        if not flow_id:
            raise RuntimeError("Template conversation-flow engine missing conversation_flow_id")
        return {"type": "conversation-flow", "conversation_flow_id": flow_id}
    if engine_type == "retell-llm":
        llm_id = engine_payload.get("llm_id")
        if not llm_id:
            raise RuntimeError("Template retell-llm engine missing llm_id")
        return {"type": "retell-llm", "llm_id": llm_id}
    if engine_type == "custom-llm":
        # Pass through without version fields
        cleaned = {k: v for k, v in engine_payload.items() if v is not None and k != "version"}
        return cleaned
    cleaned = {k: v for k, v in engine_payload.items() if v is not None and k != "version"}
    if not cleaned.get("type"):
        raise RuntimeError(f"Unsupported response_engine type: {engine_type or 'missing'}")
    return cleaned


def _replace_company_name(value: Any, *, template_name: str, org_name: str) -> Any:
    if isinstance(value, str):
        if template_name and template_name in value:
            value = value.replace(template_name, org_name)
        return value
    if isinstance(value, list):
        return [_replace_company_name(v, template_name=template_name, org_name=org_name) for v in value]
    if isinstance(value, dict):
        return {
            k: _replace_company_name(v, template_name=template_name, org_name=org_name)
            for k, v in value.items()
        }
    return value


def _apply_greeting_to_nodes(nodes: list[Any], greeting: str | None) -> list[Any]:
    if not greeting:
        return nodes
    applied = False
    out: list[Any] = []
    for node in nodes:
        if not isinstance(node, dict):
            out.append(node)
            continue
        cloned = dict(node)
        instruction = cloned.get("instruction")
        name = str(cloned.get("name") or "")
        is_welcome = "welcome" in name.lower()
        text = ""
        if isinstance(instruction, dict):
            text = str(instruction.get("text") or "")
        if not applied and isinstance(instruction, dict) and (
            is_welcome or "thanks for calling" in text.lower()
        ):
            cloned["instruction"] = {**instruction, "type": "static_text", "text": greeting}
            applied = True
        out.append(cloned)
    return out


_EMAIL_REQUIRED_RULE = (
    "CRITICAL — Email is required before leaving this step:\n"
    "- You MUST ask for their email. Never skip it.\n"
    "- Do not ask the next question until they give an email with an @.\n"
    "- If they try to skip, say you need an email for the appointment confirmation, then ask again.\n"
    "- Spell the email back and confirm it before continuing.\n"
)


def _harden_email_collection(payload: dict[str, Any]) -> dict[str, Any]:
    """Make intake nodes insist on collecting caller email before transitioning."""
    nodes = payload.get("nodes")
    if not isinstance(nodes, list):
        return payload

    def harden_text(text: str) -> str:
        if "best email" not in text.lower() and "email for your appointment" not in text.lower():
            return text
        if "CRITICAL — Email is required" in text:
            return text
        replaced = text.replace(
            '5. Ask: "What\'s the best email for your appointment confirmation?" Wait for their answer.',
            '5. REQUIRED — Ask: "What\'s the best email for your appointment confirmation?" '
            "Wait for their answer. Do not continue until you have an email with an @. "
            "Repeat the email back to confirm.",
        )
        return replaced.rstrip() + "\n\n" + _EMAIL_REQUIRED_RULE

    new_nodes: list[Any] = []
    for node in nodes:
        if not isinstance(node, dict):
            new_nodes.append(node)
            continue
        cloned = dict(node)
        instruction = cloned.get("instruction")
        if isinstance(instruction, dict) and isinstance(instruction.get("text"), str):
            cloned["instruction"] = {
                **instruction,
                "text": harden_text(instruction["text"]),
            }
        edges = []
        for edge in cloned.get("edges") or []:
            if not isinstance(edge, dict):
                edges.append(edge)
                continue
            e = dict(edge)
            tc = dict(e.get("transition_condition") or {})
            prompt = str(tc.get("prompt") or "")
            if "email" in prompt.lower() and "never proceed without email" not in prompt.lower():
                tc["prompt"] = (
                    prompt
                    + " — email address with @ must have been spoken and confirmed; never proceed without email"
                )
                e["transition_condition"] = tc
            edges.append(e)
        if edges:
            cloned["edges"] = edges
        new_nodes.append(cloned)
    payload["nodes"] = new_nodes

    tools = payload.get("tools")
    if isinstance(tools, list):
        new_tools: list[Any] = []
        for tool in tools:
            if not isinstance(tool, dict) or tool.get("name") != "save_lead":
                new_tools.append(tool)
                continue
            t = dict(tool)
            params = dict(t.get("parameters") or {})
            props = dict(params.get("properties") or {})
            props.setdefault(
                "email",
                {
                    "type": "string",
                    "description": "Caller email address (required for confirmations)",
                },
            )
            params["properties"] = props
            req = list(params.get("required") or [])
            if "email" not in req:
                req.append("email")
            params["required"] = req
            t["parameters"] = params
            new_tools.append(t)
        payload["tools"] = new_tools
    return payload


def _flow_to_create_kwargs(flow: Any) -> dict[str, Any]:
    raw = flow.model_dump(exclude_none=True) if hasattr(flow, "model_dump") else dict(flow)
    drop = {
        "conversation_flow_id",
        "version",
        "last_modification_timestamp",
        "is_published",
    }
    payload = {k: v for k, v in raw.items() if k not in drop and v is not None}
    # SDK retrieve uses api_model_choice; create expects model_choice.
    if "model_choice" not in payload and "api_model_choice" in payload:
        payload["model_choice"] = payload.pop("api_model_choice")
    else:
        payload.pop("api_model_choice", None)
    if "nodes" not in payload or "model_choice" not in payload or "start_speaker" not in payload:
        raise RuntimeError("Template conversation flow missing nodes/model_choice/start_speaker")
    return payload


def _clone_conversation_flow_for_org(
    *,
    template_flow_id: str,
    org_name: str,
    template_company_name: str,
    greeting: str | None = None,
) -> str:
    client = get_retell_client()
    template_flow = client.conversation_flow.retrieve(template_flow_id)
    create_kwargs = _flow_to_create_kwargs(template_flow)
    create_kwargs = _replace_company_name(
        create_kwargs, template_name=template_company_name, org_name=org_name
    )
    if isinstance(create_kwargs.get("nodes"), list):
        create_kwargs["nodes"] = _apply_greeting_to_nodes(create_kwargs["nodes"], greeting)
    create_kwargs = _harden_email_collection(create_kwargs)
    created = client.conversation_flow.create(**create_kwargs)
    flow_id = getattr(created, "conversation_flow_id", None)
    if not flow_id:
        raise RuntimeError("Retell create conversation flow returned no conversation_flow_id")
    return str(flow_id)


def rebrand_conversation_flow(
    *,
    flow_id: str,
    org_name: str,
    template_company_name: str,
    greeting: str | None = None,
) -> None:
    """Update an existing flow in place (for already-provisioned tenants)."""
    client = get_retell_client()
    current = client.conversation_flow.retrieve(flow_id)
    payload = _flow_to_create_kwargs(current)
    payload = _replace_company_name(
        payload, template_name=template_company_name, org_name=org_name
    )
    if isinstance(payload.get("nodes"), list):
        payload["nodes"] = _apply_greeting_to_nodes(payload["nodes"], greeting)
    payload = _harden_email_collection(payload)
    # update API accepts a subset; pass nodes + global_prompt at minimum
    update_kwargs: dict[str, Any] = {
        k: payload[k]
        for k in (
            "global_prompt",
            "nodes",
            "tools",
            "model_choice",
            "start_speaker",
            "start_node_id",
            "kb_config",
            "tool_call_strict_mode",
            "begin_tag_display_position",
        )
        if k in payload
    }
    client.conversation_flow.update(flow_id, **update_kwargs)


def _clone_agent_from_template(
    *,
    org_name: str,
    template_agent_id: str,
    webhook_url: str,
    greeting: str | None = None,
) -> dict[str, str]:
    settings = get_settings()
    client = get_retell_client()
    template = client.agent.retrieve(template_agent_id)
    engine = template.response_engine
    if hasattr(engine, "model_dump"):
        engine_payload = engine.model_dump(exclude_none=True)
    elif isinstance(engine, dict):
        engine_payload = {k: v for k, v in engine.items() if v is not None}
    else:
        raise RuntimeError("Template agent has no response_engine")

    engine_payload = _scrub_response_engine(engine_payload)
    if engine_payload.get("type") == "conversation-flow":
        template_flow_id = str(engine_payload["conversation_flow_id"])
        template_company = (settings.retell_template_company_name or "Test HVAC").strip()
        new_flow_id = _clone_conversation_flow_for_org(
            template_flow_id=template_flow_id,
            org_name=org_name,
            template_company_name=template_company,
            greeting=greeting,
        )
        engine_payload = {"type": "conversation-flow", "conversation_flow_id": new_flow_id}

    voice_id = getattr(template, "voice_id", None) or "retell-Cimo"
    analysis = _scrub_analysis_fields(getattr(template, "post_call_analysis_data", None))
    create_kwargs: dict[str, Any] = {
        "response_engine": engine_payload,
        "voice_id": voice_id,
        "agent_name": f"{org_name[:60]} receptionist",
        "webhook_url": webhook_url,
        "language": getattr(template, "language", None) or "en-US",
    }
    if analysis:
        create_kwargs["post_call_analysis_data"] = analysis
    model = getattr(template, "post_call_analysis_model", None)
    if model:
        create_kwargs["post_call_analysis_model"] = model

    created = client.agent.create(**create_kwargs)
    agent_id = getattr(created, "agent_id", None)
    if not agent_id:
        raise RuntimeError("Retell create agent returned no agent_id")
    flow_id = None
    if isinstance(engine_payload, dict):
        flow_id = engine_payload.get("conversation_flow_id")
    return {"provider_agent_id": agent_id, "provider_flow_id": flow_id or ""}


async def ensure_voice_agent(db: AsyncSession, org: Organization) -> dict[str, Any]:
    """Ensure the org has a VoiceAgent row, cloning from the Retell template when configured."""
    from app.db.models import BusinessProfile

    existing = await db.scalar(
        select(VoiceAgent)
        .where(VoiceAgent.organization_id == org.id)
        .order_by(VoiceAgent.name.asc())
        .limit(1)
    )
    if existing and existing.provider_agent_id:
        return {
            "ok": True,
            "created": False,
            "voice_agent_id": str(existing.id),
            "provider_agent_id": existing.provider_agent_id,
            "message": "Voice agent already linked",
        }

    settings = get_settings()
    template_id = (settings.retell_template_agent_id or "").strip()
    webhook = f"{settings.public_api_url.rstrip('/')}/api/v1/webhooks/retell"

    profile = await db.scalar(
        select(BusinessProfile).where(BusinessProfile.organization_id == org.id)
    )
    greeting = (profile.greeting if profile else None) or f"Thanks for calling {org.name}."

    provider_agent_id: str | None = None
    provider_flow_id: str | None = None
    message = "Draft voice agent created (Retell not configured or template missing)"

    if retell_configured() and template_id:
        try:
            cloned = _clone_agent_from_template(
                org_name=org.name,
                template_agent_id=template_id,
                webhook_url=webhook,
                greeting=greeting,
            )
            provider_agent_id = cloned["provider_agent_id"]
            provider_flow_id = cloned.get("provider_flow_id") or None
            message = "Voice agent provisioned from Retell template"
        except RetellNotConfiguredError:
            message = "Retell API key missing; draft agent only"
        except Exception as exc:
            logger.exception("retell_agent_provision_failed org=%s", org.id)
            message = f"Retell agent create failed: {exc}"
    elif not template_id:
        message = "Set RETELL_TEMPLATE_AGENT_ID to auto-create Retell agents on activate"

    if existing is None:
        existing = VoiceAgent(
            id=uuid4(),
            organization_id=org.id,
            name=f"{org.name} receptionist",
            provider="retell",
            status="test" if provider_agent_id else "draft",
            provider_agent_id=provider_agent_id,
            provider_flow_id=provider_flow_id,
        )
        db.add(existing)
        created = True
    else:
        if provider_agent_id:
            existing.provider_agent_id = provider_agent_id
            existing.provider_flow_id = provider_flow_id
            existing.status = "test"
            existing.name = existing.name or f"{org.name} receptionist"
        created = False

    await db.flush()
    return {
        "ok": bool(provider_agent_id) or existing.provider_agent_id is not None,
        "created": created,
        "voice_agent_id": str(existing.id),
        "provider_agent_id": existing.provider_agent_id,
        "message": message,
    }


async def find_serviceline_number(db: AsyncSession, organization_id: UUID) -> PhoneNumber | None:
    """Purchased/bound ServiceLine number (has Retell provider id), not a customer business line."""
    return await db.scalar(
        select(PhoneNumber)
        .where(
            PhoneNumber.organization_id == organization_id,
            PhoneNumber.provider_number_id.is_not(None),
            PhoneNumber.status.in_(["active", "pending"]),
        )
        .order_by(PhoneNumber.e164.asc())
        .limit(1)
    )


async def resolve_preferred_area_code(db: AsyncSession, org: Organization) -> int | None:
    state = org.onboarding_state or {}
    phone_step = state.get("phone_number") or {}
    connection = state.get("number_connection") or {}

    for raw in (
        connection.get("preferred_area_code"),
        phone_step.get("preferred_area_code"),
        phone_step.get("area_code"),
    ):
        code = parse_area_code(raw)
        if code:
            return code

    for raw in (org.public_phone, phone_step.get("existing_number"), connection.get("business_e164")):
        code = area_code_from_e164(normalize_e164(raw))
        if code:
            return code

    loc = await db.scalar(
        select(BusinessLocation)
        .where(BusinessLocation.organization_id == org.id)
        .order_by(BusinessLocation.is_primary.desc())
        .limit(1)
    )
    if loc and loc.postal_code:
        code = area_code_from_zip(loc.postal_code)
        if code:
            return code

    zip_rule = await db.scalar(
        select(ServiceAreaRule)
        .where(
            ServiceAreaRule.organization_id == org.id,
            ServiceAreaRule.rule_type == "include_zip",
            ServiceAreaRule.zip_code.is_not(None),
        )
        .limit(1)
    )
    if zip_rule and zip_rule.zip_code:
        return area_code_from_zip(zip_rule.zip_code)

    zips = phone_step.get("zip_codes") or (state.get("service_area") or {}).get("zip_codes")
    if isinstance(zips, list) and zips:
        return area_code_from_zip(str(zips[0]))
    if isinstance(zips, str) and zips.strip():
        first = "".join(ch for ch in zips if ch.isdigit() or ch in ",\n ")
        token = re.split(r"[\s,]+", first.strip())[0] if first.strip() else ""
        return area_code_from_zip(token)
    return None


def enqueue_serviceline_number_purchase(
    session: AsyncSession, *, organization_id: UUID
) -> OutboxEvent:
    event = OutboxEvent(
        id=uuid4(),
        organization_id=organization_id,
        topic="retell.provision_phone",
        payload={"organization_id": str(organization_id)},
    )
    session.add(event)
    return event


async def purchase_serviceline_number(db: AsyncSession, organization_id: UUID) -> dict[str, Any]:
    """Buy a Retell number after billing is trialing/active. Idempotent per org."""
    from app.db.models import BillingAccount

    org = await db.get(Organization, organization_id)
    if org is None:
        return {"ok": False, "status": "skipped", "message": "organization_not_found"}

    existing = await find_serviceline_number(db, organization_id)
    if existing is not None:
        return {
            "ok": True,
            "status": "already",
            "created": False,
            "e164": existing.e164,
            "provider_number_id": existing.provider_number_id,
            "message": "ServiceLine number already provisioned",
        }

    billing = await db.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == organization_id)
    )
    if billing is None or billing.status not in LIVE_OK:
        return {
            "ok": False,
            "status": "skipped",
            "message": "Billing trial/subscription required before number purchase",
        }

    settings = get_settings()
    if not settings.retell_allow_number_purchase:
        return {
            "ok": False,
            "status": "skipped",
            "message": "RETELL_ALLOW_NUMBER_PURCHASE is false",
        }
    if not retell_configured():
        return {"ok": False, "status": "error", "message": "Retell is not configured"}

    agent_result = await ensure_voice_agent(db, org)
    agent_id = agent_result.get("provider_agent_id")
    if not agent_id:
        return {
            "ok": False,
            "status": "error",
            "message": "Voice agent missing; finish onboarding setup first",
        }

    area_code = await resolve_preferred_area_code(db, org)
    inbound_webhook = f"{settings.public_api_url.rstrip('/')}/api/v1/webhooks/retell/inbound"

    try:
        client = get_retell_client()
        create_kwargs: dict[str, Any] = {
            "inbound_agents": [{"agent_id": agent_id, "weight": 1}],
            "nickname": f"{org.name[:40]} ServiceLine",
            "inbound_webhook_url": inbound_webhook,
        }
        if area_code:
            create_kwargs["area_code"] = area_code
        created = client.phone_number.create(**create_kwargs)
    except Exception as exc:
        logger.exception("retell_phone_purchase_failed org=%s", organization_id)
        return {"ok": False, "status": "error", "message": str(exc)}

    e164 = getattr(created, "phone_number", None) or getattr(created, "e164", None)
    if not e164:
        return {"ok": False, "status": "error", "message": "Retell returned no phone_number"}
    e164 = str(e164)
    provider_number_id = e164  # Retell uses E.164 as the number resource id

    taken = await db.scalar(select(PhoneNumber).where(PhoneNumber.e164 == e164))
    if taken and taken.organization_id != organization_id:
        return {
            "ok": False,
            "status": "error",
            "message": f"Number {e164} already linked to another organization",
        }
    if taken:
        taken.provider_number_id = provider_number_id
        taken.status = "active"
        taken.provider = "retell"
        row = taken
    else:
        row = PhoneNumber(
            id=uuid4(),
            organization_id=organization_id,
            e164=e164,
            provider="retell",
            provider_number_id=provider_number_id,
            status="active",
            sms_enabled=False,
        )
        db.add(row)

    await db.flush()
    logger.info(
        "retell_phone_purchased org=%s e164=%s area_code=%s",
        organization_id,
        e164,
        area_code,
    )
    return {
        "ok": True,
        "status": "purchased",
        "created": True,
        "e164": e164,
        "provider_number_id": provider_number_id,
        "provider_agent_id": agent_id,
        "area_code": area_code,
        "message": "ServiceLine number purchased and bound to agent",
    }


async def provision_on_activate(
    db: AsyncSession,
    org: Organization,
    *,
    onboarding_state: dict[str, Any] | None,
) -> dict[str, Any]:
    """Finish setup: create voice agent. Remember business line; do not buy a number yet."""
    state = onboarding_state or {}
    phone_step = state.get("phone_number") or {}
    existing = phone_step.get("existing_number") or org.public_phone
    e164 = normalize_e164(existing)
    if e164:
        org.public_phone = e164
        connection = dict(state.get("number_connection") or {})
        connection.setdefault("business_e164", e164)
        connection.setdefault("answer_mode", "missed_busy")
        state = {**state, "number_connection": connection}
        org.onboarding_state = state

    agent = await ensure_voice_agent(db, org)
    return {
        "voice_agent": agent,
        "phone_number": {
            "ok": True,
            "created": False,
            "e164": None,
            "status": None,
            "message": (
                "ServiceLine number is purchased automatically after you start a Stripe trial"
            ),
        },
    }


# Back-compat for older tests / callers
async def ensure_phone_number(
    db: AsyncSession,
    org: Organization,
    *,
    existing_number: str | None = None,
    request_purchase: bool = False,
) -> dict[str, Any]:
    if request_purchase:
        return await purchase_serviceline_number(db, org.id)
    e164 = normalize_e164(existing_number)
    if e164:
        org.public_phone = e164
    return {
        "ok": True,
        "created": False,
        "e164": None,
        "status": None,
        "message": "Business number saved on the organization; ServiceLine number buys after trial",
    }
