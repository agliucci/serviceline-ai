"""Organization, membership, invitation, last-owner protection."""

from __future__ import annotations

import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_principal
from app.api.onboarding import ensure_auth_user
from app.core.security import Principal
from app.db.models import (
    AuditLog,
    Organization,
    OrganizationInvitation,
    OrganizationMembership,
)
from app.db.session import get_db

router = APIRouter(prefix="/api/v1", tags=["tenancy"])


class CreateOrgBody(BaseModel):
    name: str
    time_zone: str = "America/New_York"


class InviteBody(BaseModel):
    email: EmailStr
    role: str


class RoleBody(BaseModel):
    role: str


def _slug(name: str) -> str:
    base = "".join(ch.lower() if ch.isalnum() else "-" for ch in name).strip("-")
    return f"{base}-{secrets.token_hex(3)}"


@router.post("/organizations")
async def create_org(
    body: CreateOrgBody,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    await ensure_auth_user(db, principal.user_id, principal.email)
    org = Organization(id=uuid4(), name=body.name, slug=_slug(body.name), time_zone=body.time_zone)
    db.add(org)
    await db.flush()
    db.add(
        OrganizationMembership(
            organization_id=org.id, user_id=principal.user_id, role="owner", status="active"
        )
    )
    db.add(
        AuditLog(
            organization_id=org.id,
            actor_user_id=principal.user_id,
            action="organization.create",
            target_type="organization",
            target_id=org.id,
        )
    )
    await db.commit()
    return {"id": str(org.id), "name": org.name, "status": org.status}


@router.get("/organizations")
async def list_orgs(
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    rows = (
        await db.scalars(
            select(Organization).where(Organization.id.in_(principal.memberships.keys()))
        )
    ).all()
    return {
        "items": [
            {"id": str(o.id), "name": o.name, "status": o.status, "role": principal.memberships[o.id]}
            for o in rows
        ]
    }


@router.post("/organizations/{organization_id}/invitations")
async def invite(
    organization_id: UUID,
    body: InviteBody,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin")
    if body.role not in {"owner", "admin", "dispatcher", "viewer"}:
        raise HTTPException(status_code=400, detail="Invalid role")
    if body.role == "owner" and principal.role_for(organization_id) != "owner":
        raise HTTPException(status_code=404, detail="Not found")
    email = str(body.email).lower().strip()
    from sqlalchemy import text

    already = await db.execute(
        text(
            """
            SELECT 1
            FROM organization_memberships m
            JOIN auth.users u ON u.id = m.user_id
            WHERE m.organization_id = :org
              AND m.removed_at IS NULL
              AND m.status = 'active'
              AND lower(u.email) = :email
            LIMIT 1
            """
        ),
        {"org": str(organization_id), "email": email},
    )
    if already.first():
        raise HTTPException(status_code=400, detail="That email is already on the team")

    pending = await db.scalar(
        select(OrganizationInvitation).where(
            OrganizationInvitation.organization_id == organization_id,
            OrganizationInvitation.email == email,
            OrganizationInvitation.accepted_at.is_(None),
            OrganizationInvitation.revoked_at.is_(None),
            OrganizationInvitation.expires_at > datetime.now(UTC),
        )
    )
    if pending is not None:
        raise HTTPException(status_code=400, detail="An invite is already pending for that email")

    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    invitation = OrganizationInvitation(
        organization_id=organization_id,
        email=email,
        role=body.role,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(days=7),
        invited_by=principal.user_id,
    )
    db.add(invitation)
    await db.commit()
    from app.core.branding import product_name
    from app.core.config import get_settings
    from app.integrations.email.client import email_ready, send_email

    settings = get_settings()
    web = settings.public_web_url.rstrip("/")
    invite_url = f"{web}/invite/{token}"
    org = await db.get(Organization, organization_id)
    org_name = org.name if org else product_name()
    email_sent = False
    email_error: str | None = None
    if email_ready(settings):
        try:
            await send_email(
                to=email,
                subject=f"You're invited to {org_name} on {product_name()}",
                html=(
                    f"<p>You've been invited to join <strong>{org_name}</strong> "
                    f"as <strong>{body.role}</strong>.</p>"
                    f"<p><a href=\"{invite_url}\">Accept invite</a></p>"
                    f"<p>This link expires in 7 days. Sign in with this email address.</p>"
                ),
                text=(
                    f"You've been invited to join {org_name} as {body.role}.\n\n"
                    f"Accept: {invite_url}\n\n"
                    "This link expires in 7 days. Sign in with this email address."
                ),
                idempotency_key=f"invite:{invitation.id}",
                settings=settings,
            )
            email_sent = True
        except Exception as exc:  # surface but still return the link
            email_error = str(exc)[:200]
    return {
        "id": str(invitation.id),
        "email": invitation.email,
        "role": invitation.role,
        "expires_at": invitation.expires_at.isoformat(),
        "invite_url": invite_url,
        "token": token,
        "email_sent": email_sent,
        "email_error": email_error,
    }


@router.get("/organizations/{organization_id}/invitations")
async def list_invitations(
    organization_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin")
    rows = (
        await db.scalars(
            select(OrganizationInvitation)
            .where(
                OrganizationInvitation.organization_id == organization_id,
                OrganizationInvitation.accepted_at.is_(None),
                OrganizationInvitation.revoked_at.is_(None),
                OrganizationInvitation.expires_at > datetime.now(UTC),
            )
            .order_by(OrganizationInvitation.created_at.desc())
        )
    ).all()
    return {
        "items": [
            {
                "id": str(row.id),
                "email": row.email,
                "role": row.role,
                "expires_at": row.expires_at.isoformat(),
            }
            for row in rows
        ]
    }


@router.post("/invitations/{token}/accept")
async def accept_invite(
    token: str,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    invitation = await db.scalar(
        select(OrganizationInvitation).where(OrganizationInvitation.token_hash == token_hash)
    )
    if (
        invitation is None
        or invitation.accepted_at is not None
        or invitation.revoked_at is not None
        or invitation.expires_at < datetime.now(UTC)
    ):
        raise HTTPException(status_code=404, detail="Not found")
    await ensure_auth_user(db, principal.user_id, principal.email)
    if principal.email and principal.email.lower() != invitation.email.lower():
        raise HTTPException(
            status_code=400,
            detail=f"Sign in as {invitation.email} to accept this invite",
        )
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
    elif existing.removed_at is not None or existing.status != "active":
        existing.removed_at = None
        existing.status = "active"
        existing.role = invitation.role
    invitation.accepted_at = datetime.now(UTC)
    invitation.accepted_by = principal.user_id
    await db.commit()
    return {"organization_id": str(invitation.organization_id), "role": invitation.role}


@router.post("/organizations/{organization_id}/members/{user_id}/role")
async def change_role(
    organization_id: UUID,
    user_id: UUID,
    body: RoleBody,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner")
    membership = await db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == user_id,
            OrganizationMembership.removed_at.is_(None),
        )
    )
    if membership is None:
        raise HTTPException(status_code=404, detail="Not found")
    if membership.role == "owner" and body.role != "owner":
        owners = await db.scalar(
            select(func.count()).select_from(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.role == "owner",
                OrganizationMembership.removed_at.is_(None),
                OrganizationMembership.status == "active",
            )
        )
        if owners <= 1:
            raise HTTPException(status_code=400, detail="Cannot demote the final owner")
    membership.role = body.role
    await db.commit()
    return {"ok": True}


@router.delete("/organizations/{organization_id}/members/{user_id}")
async def remove_member(
    organization_id: UUID,
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    principal.require_role(organization_id, "owner", "admin")
    membership = await db.scalar(
        select(OrganizationMembership).where(
            OrganizationMembership.organization_id == organization_id,
            OrganizationMembership.user_id == user_id,
            OrganizationMembership.removed_at.is_(None),
        )
    )
    if membership is None:
        raise HTTPException(status_code=404, detail="Not found")
    if membership.role == "owner":
        if principal.role_for(organization_id) != "owner":
            raise HTTPException(status_code=404, detail="Not found")
        owners = await db.scalar(
            select(func.count()).select_from(OrganizationMembership).where(
                OrganizationMembership.organization_id == organization_id,
                OrganizationMembership.role == "owner",
                OrganizationMembership.removed_at.is_(None),
                OrganizationMembership.status == "active",
            )
        )
        if owners <= 1:
            raise HTTPException(status_code=400, detail="Cannot remove the final owner")
    membership.removed_at = datetime.now(UTC)
    membership.status = "removed"
    db.add(
        AuditLog(
            organization_id=organization_id,
            actor_user_id=principal.user_id,
            action="member.remove",
            target_type="user",
            target_id=user_id,
        )
    )
    await db.commit()
    return {"ok": True}


@router.get("/platform/organizations")
async def platform_orgs(
    db: AsyncSession = Depends(get_db),
    principal: Principal = Depends(get_principal),
) -> dict:
    if not principal.is_platform_admin:
        raise HTTPException(status_code=404, detail="Not found")
    rows = (await db.scalars(select(Organization))).all()
    return {"items": [{"id": str(o.id), "name": o.name, "status": o.status} for o in rows]}
