"""First-run onboarding wizard — required until onboarding_completed."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_principal
from app.core.security import Principal
from app.db.models import (
    AuditLog,
    BillingAccount,
    BusinessProfile,
    Organization,
    OrganizationInvitation,
    OrganizationMembership,
    VoiceAgent,
)
from app.db.session import get_db
from app.services.billing import LIVE_OK
from app.services.emergency_sync import (
    sync_emergency_from_onboarding_state,
    sync_emergency_rules,
)
from app.services.service_area_sync import (
    sync_service_area_from_onboarding_state,
    sync_service_area_zips,
)
from app.services.transfer_sync import (
    sync_transfer_destinations,
    sync_transfers_from_onboarding_state,
)
from app.services.voice_provisioning import find_serviceline_number, provision_on_activate

router = APIRouter(prefix="/api/v1", tags=["onboarding"])

# Condensed first-run flow. Stripe trial is required before phone/complete.
STEPS: list[dict[str, str]] = [
    {"id": "business", "title": "Business"},
    {"id": "agent", "title": "Agent"},
    {"id": "integrations", "title": "Integrations"},
    {"id": "plan", "title": "Plan"},
    {"id": "billing", "title": "Start trial"},
    {"id": "phone_connect", "title": "Connect number"},
    {"id": "test_ai", "title": "Test AI"},
    {"id": "complete", "title": "Finish"},
]

TOTAL_STEPS = len(STEPS)


class OnboardingSaveBody(BaseModel):
    step: int = Field(ge=1, le=TOTAL_STEPS)
    data: dict[str, Any] = Field(default_factory=dict)
    advance: bool = True


def _truthy(value: object) -> bool:
    return value is True or str(value).lower() in {"true", "1", "on", "yes"}


def is_onboarding_complete(org: Organization) -> bool:
    state = org.onboarding_state or {}
    if state.get("onboarding_completed") is True:
        return True
    if org.launched_at is not None:
        return True
    return False


def mark_onboarding_complete(org: Organization) -> None:
    state = dict(org.onboarding_state or {})
    state["onboarding_completed"] = True
    state["onboarding_completed_at"] = datetime.now(UTC).isoformat()
    org.onboarding_state = state
    if org.launched_at is None:
        org.launched_at = datetime.now(UTC)
    if org.status in {"incomplete", "test"}:
        org.status = "active"
    if org.activation_attested_at is None:
        org.activation_attested_at = datetime.now(UTC)


def maybe_grandfather_onboarding(org: Organization) -> bool:
    """Mark legacy orgs that already finished the old 20-step wizard as complete."""
    if is_onboarding_complete(org):
        return False
    if org.activation_attested_at is not None:
        mark_onboarding_complete(org)
        return True
    if org.onboarding_step >= 20 and org.status in {"test", "active"}:
        mark_onboarding_complete(org)
        return True
    return False


async def ensure_auth_user(db: AsyncSession, user_id: UUID, email: str | None) -> None:
    """Local Docker Postgres has auth.users shim; cloud Auth IDs must be mirrored for FKs."""
    existing = await db.execute(
        text("SELECT id, email FROM auth.users WHERE id = CAST(:id AS uuid)"),
        {"id": str(user_id)},
    )
    row = existing.first()
    if row is None:
        email_taken = False
        if email:
            taken = await db.execute(
                text("SELECT 1 FROM auth.users WHERE email = :email LIMIT 1"),
                {"email": email},
            )
            email_taken = taken.first() is not None
        await db.execute(
            text(
                """
                INSERT INTO auth.users (id, email, updated_at)
                VALUES (CAST(:id AS uuid), :email, now())
                """
            ),
            {"id": str(user_id), "email": None if email_taken else email},
        )
        return

    if email and row.email != email:
        taken = await db.execute(
            text(
                "SELECT 1 FROM auth.users WHERE email = :email AND id <> CAST(:id AS uuid) LIMIT 1"
            ),
            {"email": email, "id": str(user_id)},
        )
        if taken.first() is None:
            await db.execute(
                text(
                    """
                    UPDATE auth.users
                    SET email = :email, updated_at = now()
                    WHERE id = CAST(:id AS uuid)
                    """
                ),
                {"id": str(user_id), "email": email},
            )


async def _org_for_principal(
    db: AsyncSession, principal: Principal, organization_id: UUID | None = None
) -> Organization:
    if organization_id is not None:
        principal.require_role(organization_id, "owner", "admin", "dispatcher", "viewer")
        org = await db.get(Organization, organization_id)
        if org is None:
            raise HTTPException(status_code=404, detail="Not found")
        return org

    if not principal.memberships:
        raise HTTPException(status_code=404, detail="No organization")

    org_id = next(iter(principal.memberships.keys()))
    org = await db.get(Organization, org_id)
    if org is None:
        raise HTTPException(status_code=404, detail="Not found")
    return org


def _apply_business_fields(org: Organization, data: dict[str, Any]) -> None:
    if name := (data.get("name") or "").strip():
        org.name = name
    if tz := (data.get("time_zone") or "").strip():
        org.time_zone = tz
    if phone := (data.get("public_phone") or data.get("existing_number") or "").strip():
        org.public_phone = phone
    if website := (data.get("website") or "").strip():
        org.website = website
    if email := (data.get("email") or "").strip():
        org.email = email


async def _billing_status(db: AsyncSession, organization_id: UUID) -> str:
    row = await db.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == organization_id)
    )
    return row.status if row else "incomplete"


async def _onboarding_payload(db: AsyncSession, org: Organization, principal: Principal) -> dict:
    billing_status = await _billing_status(db, org.id)
    serviceline = await find_serviceline_number(db, org.id)
    # Recover stuck trials: ensure purchase is queued + drained when billing is live.
    if billing_status in LIVE_OK and serviceline is None and not is_onboarding_complete(org):
        from datetime import UTC, datetime

        from app.db.models import OutboxEvent
        from app.services.voice_provisioning import enqueue_serviceline_number_purchase

        pending = await db.scalar(
            select(OutboxEvent)
            .where(
                OutboxEvent.organization_id == org.id,
                OutboxEvent.topic == "retell.provision_phone",
                OutboxEvent.status.in_(["pending", "processing"]),
            )
            .limit(1)
        )
        if pending is None:
            enqueue_serviceline_number_purchase(db, organization_id=org.id)
        elif pending.status == "pending":
            # Unstick backoff so a refresh can retry after a deploy/fix.
            pending.available_at = datetime.now(UTC)
        await db.commit()
        try:
            from app.tasks.broker import drain_outbox

            drain_outbox.send()
        except Exception:
            pass
    connection = dict((org.onboarding_state or {}).get("number_connection") or {})
    plan = (
        ((org.onboarding_state or {}).get("plan") or {}).get("planned_plan")
        or ((org.onboarding_state or {}).get("subscription") or {}).get("planned_plan")
        or "base"
    )
    return {
        "organization_id": str(org.id),
        "organization_name": org.name,
        "status": org.status,
        "role": principal.role_for(org.id),
        "step": min(max(org.onboarding_step, 1), TOTAL_STEPS),
        "state": org.onboarding_state or {},
        "steps": [{"number": i + 1, **s} for i, s in enumerate(STEPS)],
        "total_steps": TOTAL_STEPS,
        "onboarding_completed": is_onboarding_complete(org),
        "time_zone": org.time_zone,
        "public_phone": org.public_phone,
        "website": org.website,
        "email": org.email,
        "billing_status": billing_status,
        "billing_ready": billing_status in LIVE_OK,
        "planned_plan": plan,
        "serviceline_number": (
            {"e164": serviceline.e164, "status": serviceline.status} if serviceline else None
        ),
        "number_connection": {
            "answer_mode": connection.get("answer_mode") or "missed_busy",
            "provider": connection.get("provider") or "",
            "business_e164": connection.get("business_e164") or org.public_phone,
            "preferred_area_code": connection.get("preferred_area_code") or "",
            "forwarding_confirmed": bool(connection.get("forwarding_confirmed")),
        },
    }


@router.get("/onboarding/steps")
async def list_steps() -> dict:
    return {"steps": [{"number": i + 1, **s} for i, s in enumerate(STEPS)]}


@router.get("/onboarding")
async def get_onboarding(
    organization_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    org = await _org_for_principal(db, principal, organization_id)
    if maybe_grandfather_onboarding(org):
        await db.commit()
    return await _onboarding_payload(db, org, principal)


@router.put("/onboarding")
async def save_onboarding(
    body: OnboardingSaveBody,
    organization_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    org = await _org_for_principal(db, principal, organization_id)
    principal.require_role(org.id, "owner", "admin")
    if is_onboarding_complete(org):
        raise HTTPException(status_code=400, detail="Onboarding already completed")

    step_id = STEPS[body.step - 1]["id"]
    state = dict(org.onboarding_state or {})
    provision: dict[str, Any] | None = None

    if body.data:
        state[step_id] = body.data
        state["_saved_at"] = datetime.now(UTC).isoformat()
        org.onboarding_state = state

        if step_id == "business":
            email = str(body.data.get("email") or "").strip()
            if not email:
                raise HTTPException(status_code=400, detail="Business email is required")
            _apply_business_fields(org, body.data)
            if "zip_codes" in body.data:
                await sync_service_area_zips(db, org, body.data.get("zip_codes"))
            if body.data.get("preferred_area_code"):
                connection = dict(state.get("number_connection") or {})
                connection["preferred_area_code"] = str(body.data["preferred_area_code"])[:3]
                state["number_connection"] = connection
                # Also keep under phone_number for resolve_preferred_area_code
                phone_step = dict(state.get("phone_number") or {})
                phone_step["preferred_area_code"] = str(body.data["preferred_area_code"])[:3]
                state["phone_number"] = phone_step
                org.onboarding_state = state
            profile = await db.scalar(
                select(BusinessProfile).where(BusinessProfile.organization_id == org.id)
            )
            if profile is None:
                profile = BusinessProfile(id=uuid4(), organization_id=org.id)
                db.add(profile)
            profile.dba_name = body.data.get("name") or profile.dba_name or org.name

        elif step_id == "agent":
            if body.data.get("emergency_script"):
                await sync_emergency_rules(
                    db, org, script=str(body.data.get("emergency_script"))
                )
            if body.data.get("transfer_primary") or body.data.get("transfer_fallback"):
                await sync_transfer_destinations(
                    db,
                    org,
                    primary=str(body.data.get("transfer_primary") or "") or None,
                    fallback=str(body.data.get("transfer_fallback") or "") or None,
                )
            profile = await db.scalar(
                select(BusinessProfile).where(BusinessProfile.organization_id == org.id)
            )
            if profile is None:
                profile = BusinessProfile(id=uuid4(), organization_id=org.id)
                db.add(profile)
            if body.data.get("greeting"):
                profile.greeting = str(body.data["greeting"])
            if body.data.get("speaking_style"):
                profile.speaking_style = str(body.data["speaking_style"])
            if "ai_disclosure_enabled" in body.data:
                profile.ai_disclosure_enabled = _truthy(body.data["ai_disclosure_enabled"])
            if body.data.get("ai_disclosure_text"):
                profile.ai_disclosure_text = str(body.data["ai_disclosure_text"])
            if "recording_enabled" in body.data:
                profile.recording_enabled = _truthy(body.data["recording_enabled"])
            if "transcript_storage_enabled" in body.data:
                profile.transcript_storage_enabled = _truthy(
                    body.data["transcript_storage_enabled"]
                )
            # Keep Retell welcome/prompt in sync when greeting changes after provision.
            agent = await db.scalar(
                select(VoiceAgent).where(VoiceAgent.organization_id == org.id).limit(1)
            )
            if agent and agent.provider_flow_id and profile.greeting:
                try:
                    from app.core.config import get_settings
                    from app.services.voice_provisioning import rebrand_conversation_flow

                    settings = get_settings()
                    rebrand_conversation_flow(
                        flow_id=agent.provider_flow_id,
                        org_name=org.name,
                        template_company_name=settings.retell_template_company_name or "Test HVAC",
                        greeting=profile.greeting,
                    )
                except Exception:
                    logging.getLogger(__name__).exception("retell_rebrand_on_greeting_failed")

        elif step_id == "plan":
            plan = str(body.data.get("planned_plan") or "base").strip().lower()
            if plan not in {"base", "pro"}:
                raise HTTPException(status_code=400, detail="Plan must be base or pro")
            state["plan"] = {"planned_plan": plan}
            org.onboarding_state = state

        elif step_id == "phone_connect":
            connection = dict(state.get("number_connection") or {})
            if body.data.get("business_e164") or body.data.get("existing_number"):
                from app.services.voice_provisioning import normalize_e164

                e164 = normalize_e164(
                    body.data.get("business_e164") or body.data.get("existing_number")
                )
                if e164:
                    connection["business_e164"] = e164
                    org.public_phone = e164
            if body.data.get("preferred_area_code"):
                connection["preferred_area_code"] = str(body.data["preferred_area_code"])[:3]
            if body.data.get("answer_mode"):
                connection["answer_mode"] = str(body.data["answer_mode"])
            if body.data.get("provider"):
                connection["provider"] = str(body.data["provider"])
            if "forwarding_confirmed" in body.data:
                connection["forwarding_confirmed"] = _truthy(body.data["forwarding_confirmed"])
            state["number_connection"] = connection
            org.onboarding_state = state

    # Gates when advancing
    if body.advance:
        if step_id == "billing":
            billing_status = await _billing_status(db, org.id)
            if billing_status not in LIVE_OK:
                raise HTTPException(
                    status_code=400,
                    detail="Start your Stripe free trial before continuing.",
                )
        if step_id == "phone_connect":
            billing_status = await _billing_status(db, org.id)
            if billing_status not in LIVE_OK:
                raise HTTPException(status_code=400, detail="Billing trial required first")
            number = await find_serviceline_number(db, org.id)
            if number is None:
                raise HTTPException(
                    status_code=400,
                    detail="Your ServiceLine number is still provisioning. Wait a moment and try again.",
                )
            connection = dict((org.onboarding_state or {}).get("number_connection") or {})
            if not connection.get("forwarding_confirmed"):
                raise HTTPException(
                    status_code=400,
                    detail="Confirm you’ve set up (or will set up) call forwarding.",
                )
        if step_id == "complete":
            checklist = (body.data or {}).get("checklist") or {}
            required = ["reviewed_emergency", "reviewed_disclosure", "reviewed_service_area"]
            if not all(_truthy(checklist.get(k)) for k in required):
                raise HTTPException(
                    status_code=400,
                    detail="Check all review boxes before finishing.",
                )
            billing_status = await _billing_status(db, org.id)
            if billing_status not in LIVE_OK:
                raise HTTPException(status_code=400, detail="Stripe trial required")
            if await find_serviceline_number(db, org.id) is None:
                raise HTTPException(status_code=400, detail="ServiceLine number not ready yet")
            await sync_service_area_from_onboarding_state(db, org, org.onboarding_state)
            await sync_emergency_from_onboarding_state(db, org, org.onboarding_state)
            await sync_transfers_from_onboarding_state(db, org, org.onboarding_state)
            provision = await provision_on_activate(db, org, onboarding_state=org.onboarding_state)
            mark_onboarding_complete(org)

    if body.advance:
        if step_id == "complete" and is_onboarding_complete(org):
            org.onboarding_step = TOTAL_STEPS
        else:
            org.onboarding_step = min(TOTAL_STEPS, max(org.onboarding_step, body.step + 1))
    else:
        org.onboarding_step = body.step

    org.updated_at = datetime.now(UTC)
    org.version += 1
    db.add(
        AuditLog(
            organization_id=org.id,
            actor_user_id=principal.user_id,
            action="onboarding.save",
            target_type="organization",
            target_id=org.id,
            metadata_={
                "step": body.step,
                "step_id": step_id,
                "advance": body.advance,
                **({"provision": provision} if provision else {}),
            },
        )
    )
    await db.commit()
    payload = await _onboarding_payload(db, org, principal)
    if provision is not None:
        payload["provision"] = provision
    return payload


@router.post("/onboarding/bootstrap")
async def bootstrap_org(
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    """Create a starter organization for a signed-in user with no memberships."""
    await ensure_auth_user(db, principal.user_id, principal.email)

    if principal.email:
        invitation = await db.scalar(
            select(OrganizationInvitation)
            .where(
                OrganizationInvitation.email == principal.email.lower().strip(),
                OrganizationInvitation.accepted_at.is_(None),
                OrganizationInvitation.revoked_at.is_(None),
                OrganizationInvitation.expires_at > datetime.now(UTC),
            )
            .order_by(OrganizationInvitation.created_at.desc())
            .limit(1)
        )
        if invitation is not None:
            already_member = invitation.organization_id in principal.memberships
            existing = await db.scalar(
                select(OrganizationMembership).where(
                    OrganizationMembership.organization_id == invitation.organization_id,
                    OrganizationMembership.user_id == principal.user_id,
                )
            )
            if existing is None:
                db.add(
                    OrganizationMembership(
                        organization_id=invitation.organization_id,
                        user_id=principal.user_id,
                        role=invitation.role,
                        status="active",
                    )
                )
                already_member = False
            elif existing.removed_at is not None or existing.status != "active":
                existing.removed_at = None
                existing.status = "active"
                existing.role = invitation.role
                already_member = False
            if not already_member or invitation.accepted_at is None:
                invitation.accepted_at = datetime.now(UTC)
                invitation.accepted_by = principal.user_id
                db.add(
                    AuditLog(
                        organization_id=invitation.organization_id,
                        actor_user_id=principal.user_id,
                        action="invitation.auto_accepted",
                        target_type="organization_invitation",
                        target_id=invitation.id,
                    )
                )
                await db.commit()
            org = await db.get(Organization, invitation.organization_id)
            if org and maybe_grandfather_onboarding(org):
                await db.commit()
            return {
                "organization_id": str(invitation.organization_id),
                "name": org.name if org else "Organization",
                "created": False,
                "joined_via_invite": True,
                "step": org.onboarding_step if org else 1,
                "onboarding_completed": is_onboarding_complete(org) if org else False,
            }

    if principal.memberships:
        org = await _org_for_principal(db, principal)
        if maybe_grandfather_onboarding(org):
            await db.commit()
        return {
            "organization_id": str(org.id),
            "name": org.name,
            "created": False,
            "step": org.onboarding_step,
            "onboarding_completed": is_onboarding_complete(org),
        }

    name = (principal.email.split("@")[0] if principal.email else "My HVAC Company").replace(".", " ")
    name = name.title() + " HVAC" if "hvac" not in name.lower() else name.title()
    slug_base = "".join(ch.lower() if ch.isalnum() else "-" for ch in name).strip("-")
    org = Organization(
        id=uuid4(),
        name=name[:80] or "My HVAC Company",
        slug=f"{slug_base}-{uuid4().hex[:6]}",
        status="incomplete",
        onboarding_step=1,
        onboarding_state={"onboarding_completed": False},
        email=principal.email,
    )
    db.add(org)
    await db.flush()
    db.add(
        OrganizationMembership(
            organization_id=org.id,
            user_id=principal.user_id,
            role="owner",
            status="active",
        )
    )
    db.add(
        BusinessProfile(
            id=uuid4(),
            organization_id=org.id,
            dba_name=org.name,
            greeting=f"Thanks for calling {org.name}.",
        )
    )
    db.add(
        AuditLog(
            organization_id=org.id,
            actor_user_id=principal.user_id,
            action="organization.bootstrap",
            target_type="organization",
            target_id=org.id,
        )
    )
    await db.commit()
    return {
        "organization_id": str(org.id),
        "name": org.name,
        "created": True,
        "step": org.onboarding_step,
        "onboarding_completed": False,
    }
