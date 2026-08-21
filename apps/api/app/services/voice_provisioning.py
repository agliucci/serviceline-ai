"""Provision Retell voice agents (and optional phone rows) during onboarding activate.

Clones from RETELL_TEMPLATE_AGENT_ID. Never purchases a phone number unless
RETELL_ALLOW_NUMBER_PURCHASE is true and the tenant explicitly requests it.
"""

from __future__ import annotations

import logging
import re
from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import Organization, PhoneNumber, VoiceAgent
from app.integrations.retell.client import (
    RetellNotConfiguredError,
    get_retell_client,
    retell_configured,
)

logger = logging.getLogger(__name__)

_E164_RE = re.compile(r"^\+[1-9]\d{7,14}$")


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


def _clone_agent_from_template(
    *, org_name: str, template_agent_id: str, webhook_url: str
) -> dict[str, str]:
    client = get_retell_client()
    template = client.agent.retrieve(template_agent_id)
    engine = template.response_engine
    if hasattr(engine, "model_dump"):
        engine_payload = engine.model_dump(exclude_none=True)
    elif isinstance(engine, dict):
        engine_payload = {k: v for k, v in engine.items() if v is not None}
    else:
        raise RuntimeError("Template agent has no response_engine")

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

    provider_agent_id: str | None = None
    provider_flow_id: str | None = None
    message = "Draft voice agent created (Retell not configured or template missing)"

    if retell_configured() and template_id:
        try:
            cloned = _clone_agent_from_template(
                org_name=org.name,
                template_agent_id=template_id,
                webhook_url=webhook,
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


async def ensure_phone_number(
    db: AsyncSession,
    org: Organization,
    *,
    existing_number: str | None = None,
    request_purchase: bool = False,
) -> dict[str, Any]:
    """Link an optional existing number. Never buys unless explicitly allowed + requested."""
    current = await db.scalar(
        select(PhoneNumber)
        .where(
            PhoneNumber.organization_id == org.id,
            PhoneNumber.status.in_(["active", "pending"]),
        )
        .limit(1)
    )
    if current:
        return {
            "ok": True,
            "created": False,
            "e164": current.e164,
            "status": current.status,
            "message": "Phone number already assigned",
        }

    settings = get_settings()
    e164 = normalize_e164(existing_number)

    if request_purchase:
        if not settings.retell_allow_number_purchase:
            return {
                "ok": False,
                "created": False,
                "e164": None,
                "status": None,
                "message": "Number purchase is disabled (RETELL_ALLOW_NUMBER_PURCHASE=false)",
            }
        if not retell_configured():
            return {
                "ok": False,
                "created": False,
                "e164": None,
                "status": None,
                "message": "Retell is not configured; cannot purchase a number",
            }
        # Purchase is intentionally not implemented here yet — requires area-code UX + owner OK.
        return {
            "ok": False,
            "created": False,
            "e164": None,
            "status": None,
            "message": (
                "Number purchase is not enabled in onboarding yet; "
                "use an existing number or ask support"
            ),
        }

    if not e164:
        return {
            "ok": True,
            "created": False,
            "e164": None,
            "status": None,
            "message": "No phone number yet (optional during test mode)",
        }

    taken = await db.scalar(select(PhoneNumber).where(PhoneNumber.e164 == e164))
    if taken and taken.organization_id != org.id:
        return {
            "ok": False,
            "created": False,
            "e164": e164,
            "status": None,
            "message": f"Number {e164} is already linked to another organization",
        }
    if taken:
        return {
            "ok": True,
            "created": False,
            "e164": taken.e164,
            "status": taken.status,
            "message": "Phone number already assigned",
        }

    row = PhoneNumber(
        id=uuid4(),
        organization_id=org.id,
        e164=e164,
        provider="retell",
        status="pending",
        sms_enabled=False,
    )
    db.add(row)
    await db.flush()
    return {
        "ok": True,
        "created": True,
        "e164": e164,
        "status": "pending",
        "message": "Existing number saved as pending (forward / bind in Retell when ready)",
    }


async def provision_on_activate(
    db: AsyncSession,
    org: Organization,
    *,
    onboarding_state: dict[str, Any] | None,
) -> dict[str, Any]:
    state = onboarding_state or {}
    phone_step = state.get("phone_number") or {}
    existing = phone_step.get("existing_number") or org.public_phone
    request_purchase = bool(phone_step.get("request_number_purchase"))

    agent = await ensure_voice_agent(db, org)
    phone = await ensure_phone_number(
        db,
        org,
        existing_number=str(existing) if existing else None,
        request_purchase=request_purchase,
    )
    return {"voice_agent": agent, "phone_number": phone}
