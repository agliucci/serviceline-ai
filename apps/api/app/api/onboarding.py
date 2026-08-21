"""Resumable onboarding wizard — persists organizations.onboarding_state / step."""

from __future__ import annotations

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
    BusinessProfile,
    Organization,
    OrganizationInvitation,
    OrganizationMembership,
)
from app.db.session import get_db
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
from app.services.voice_provisioning import provision_on_activate

router = APIRouter(prefix="/api/v1", tags=["onboarding"])

STEPS: list[dict[str, str]] = [
    {"id": "organization", "title": "Organization"},
    {"id": "company_profile", "title": "Company profile"},
    {"id": "hours", "title": "Hours"},
    {"id": "services", "title": "Services"},
    {"id": "service_area", "title": "Service area"},
    {"id": "fees", "title": "Fees"},
    {"id": "emergency", "title": "Emergency"},
    {"id": "transfers", "title": "Transfers"},
    {"id": "integrations", "title": "Cal.com / Jobber"},
    {"id": "notifications", "title": "Notifications"},
    {"id": "voice", "title": "Voice"},
    {"id": "ai_disclosure", "title": "AI disclosure"},
    {"id": "retention", "title": "Retention"},
    {"id": "knowledge_base", "title": "Knowledge base"},
    {"id": "simulations", "title": "Simulations"},
    {"id": "test_call", "title": "Test call"},
    {"id": "subscription", "title": "Subscription"},
    {"id": "phone_number", "title": "Phone number"},
    {"id": "launch_checklist", "title": "Launch checklist"},
    {"id": "activate", "title": "Finish setup"},
]


class OnboardingSaveBody(BaseModel):
    step: int = Field(ge=1, le=20)
    data: dict[str, Any] = Field(default_factory=dict)
    advance: bool = True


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


def _apply_step_side_effects(org: Organization, step: int, data: dict[str, Any]) -> None:
    """Copy known fields onto the organization row when the wizard saves them."""
    if step == 1:
        if name := (data.get("name") or "").strip():
            org.name = name
        if tz := (data.get("time_zone") or "").strip():
            org.time_zone = tz
    elif step == 2:
        if phone := (data.get("public_phone") or "").strip():
            org.public_phone = phone
        if website := (data.get("website") or "").strip():
            org.website = website
        if email := (data.get("email") or "").strip():
            org.email = email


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
    role = principal.role_for(org.id)
    return {
        "organization_id": str(org.id),
        "organization_name": org.name,
        "status": org.status,
        "role": role,
        "step": org.onboarding_step,
        "state": org.onboarding_state or {},
        "steps": [{"number": i + 1, **s} for i, s in enumerate(STEPS)],
        "time_zone": org.time_zone,
        "public_phone": org.public_phone,
        "website": org.website,
        "email": org.email,
    }


@router.put("/onboarding")
async def save_onboarding(
    body: OnboardingSaveBody,
    organization_id: UUID | None = None,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    org = await _org_for_principal(db, principal, organization_id)
    principal.require_role(org.id, "owner", "admin")

    state = dict(org.onboarding_state or {})
    step_key = STEPS[body.step - 1]["id"]
    # Skip empty payloads (step navigation) so we do not wipe saved answers
    if body.data:
        state[step_key] = body.data
        state["_saved_at"] = datetime.now(UTC).isoformat()
        org.onboarding_state = state
        _apply_step_side_effects(org, body.step, body.data)

        # Step 5 = service_area: write ZIP include rules the voice agent actually checks.
        if body.step == 5 and "zip_codes" in body.data:
            await sync_service_area_zips(db, org, body.data.get("zip_codes"))

        # Step 7 = emergency: write rules evaluate_emergency uses.
        if body.step == 7 and body.data.get("emergency_script"):
            await sync_emergency_rules(db, org, script=str(body.data.get("emergency_script")))

        # Step 8 = transfers
        if body.step == 8 and (
            body.data.get("transfer_primary") or body.data.get("transfer_fallback")
        ):
            await sync_transfer_destinations(
                db,
                org,
                primary=str(body.data.get("transfer_primary") or "") or None,
                fallback=str(body.data.get("transfer_fallback") or "") or None,
            )

    if body.data and body.step in {2, 11, 12, 13}:
        profile = await db.scalar(
            select(BusinessProfile).where(BusinessProfile.organization_id == org.id)
        )
        if profile is None:
            profile = BusinessProfile(id=uuid4(), organization_id=org.id)
            db.add(profile)
        if body.step == 2:
            profile.dba_name = (body.data.get("dba_name") or body.data.get("name") or profile.dba_name)
            profile.legal_name = body.data.get("legal_name") or profile.legal_name
        elif body.step == 11:
            profile.greeting = body.data.get("greeting") or profile.greeting
            profile.speaking_style = body.data.get("speaking_style") or profile.speaking_style
            profile.voice_id = body.data.get("voice_id") or profile.voice_id
        elif body.step == 12:
            if "ai_disclosure_enabled" in body.data:
                profile.ai_disclosure_enabled = bool(body.data["ai_disclosure_enabled"])
            if text_val := body.data.get("ai_disclosure_text"):
                profile.ai_disclosure_text = text_val
        elif body.step == 13:
            if "recording_enabled" in body.data:
                profile.recording_enabled = bool(body.data["recording_enabled"])
            if "transcript_storage_enabled" in body.data:
                profile.transcript_storage_enabled = bool(body.data["transcript_storage_enabled"])
            if body.data.get("retention_days"):
                profile.retention_days = int(body.data["retention_days"])

    if body.advance:
        org.onboarding_step = min(20, max(org.onboarding_step, body.step + 1))
    else:
        org.onboarding_step = body.step

    if body.data and body.step == 20 and (
        body.data.get("activate") is True
        or str(body.data.get("activate")).lower() in {"true", "1", "on"}
    ):
        # Soft gate: mark test mode, not live telephony, until external providers exist
        checklist = body.data.get("checklist") or {}
        required = ["reviewed_emergency", "reviewed_disclosure", "reviewed_service_area"]

        def _truthy(value: object) -> bool:
            return value is True or str(value).lower() in {"true", "1", "on", "yes"}

        if not all(_truthy(checklist.get(k)) for k in required):
            raise HTTPException(
                status_code=400,
                detail="Check all three review boxes before activating.",
            )
        org.status = "test"
        org.activation_attested_at = datetime.now(UTC)
        await sync_service_area_from_onboarding_state(db, org, org.onboarding_state)
        await sync_emergency_from_onboarding_state(db, org, org.onboarding_state)
        await sync_transfers_from_onboarding_state(db, org, org.onboarding_state)
        provision = await provision_on_activate(db, org, onboarding_state=org.onboarding_state)
    else:
        provision = None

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
                "advance": body.advance,
                **({"provision": provision} if provision else {}),
            },
        )
    )
    await db.commit()
    payload = {
        "organization_id": str(org.id),
        "organization_name": org.name,
        "step": org.onboarding_step,
        "status": org.status,
        "state": org.onboarding_state,
    }
    if provision is not None:
        payload["provision"] = provision
    return payload


@router.post("/onboarding/bootstrap")
async def bootstrap_org(
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    """Create a starter organization for a signed-in user with no memberships.

    Pending team invites for this email are accepted first so invitees never
    accidentally get a second company (and already-broken accounts recover).
    """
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
            return {
                "organization_id": str(invitation.organization_id),
                "name": org.name if org else "Organization",
                "created": False,
                "joined_via_invite": True,
                "step": org.onboarding_step if org else 1,
            }

    if principal.memberships:
        org = await _org_for_principal(db, principal)
        return {
            "organization_id": str(org.id),
            "name": org.name,
            "created": False,
            "step": org.onboarding_step,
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
        onboarding_state={},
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
    }
