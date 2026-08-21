"""Persist onboarding emergency script into emergency_rules for voice tools."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import EmergencyRule, Organization

DEFAULT_KEYWORDS = [
    "gas",
    "gas leak",
    "smell gas",
    "carbon monoxide",
    "co alarm",
    "co detector",
    "fire",
    "smoke",
    "explosion",
    "911",
    "ambulance",
    "immediate danger",
]


async def sync_emergency_rules(
    db: AsyncSession,
    org: Organization,
    *,
    script: str | None,
    keywords: list[str] | None = None,
) -> dict[str, Any]:
    text = (script or "").strip()
    if not text:
        return {"ok": False, "created": False, "message": "No emergency script provided"}

    triggers = [k.strip() for k in (keywords or DEFAULT_KEYWORDS) if k and str(k).strip()]
    if not triggers:
        triggers = list(DEFAULT_KEYWORDS)

    existing = await db.scalar(
        select(EmergencyRule)
        .where(EmergencyRule.organization_id == org.id)
        .order_by(EmergencyRule.name.asc())
        .limit(1)
    )
    if existing is None:
        existing = EmergencyRule(
            id=uuid4(),
            organization_id=org.id,
            name="Default emergency",
            trigger_keywords=triggers,
            script=text,
            transfer_911_language=text,
            allow_ai_diagnosis=False,
        )
        db.add(existing)
        created = True
    else:
        existing.trigger_keywords = triggers
        existing.script = text
        existing.transfer_911_language = text
        existing.allow_ai_diagnosis = False
        created = False

    await db.flush()
    return {
        "ok": True,
        "created": created,
        "emergency_rule_id": str(existing.id),
        "keyword_count": len(triggers),
    }


async def sync_emergency_from_onboarding_state(
    db: AsyncSession, org: Organization, state: dict[str, Any] | None
) -> dict[str, Any] | None:
    step = (state or {}).get("emergency") or {}
    script = step.get("emergency_script")
    if not script:
        return None
    raw_kw = step.get("keywords") or step.get("trigger_keywords")
    keywords = None
    if isinstance(raw_kw, list):
        keywords = [str(x) for x in raw_kw]
    elif isinstance(raw_kw, str) and raw_kw.strip():
        keywords = [p.strip() for p in raw_kw.replace("\n", ",").split(",") if p.strip()]
    return await sync_emergency_rules(db, org, script=str(script), keywords=keywords)
