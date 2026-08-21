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
    token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    invitation = OrganizationInvitation(
        organization_id=organization_id,
        email=str(body.email).lower(),
        role=body.role,
        token_hash=token_hash,
        expires_at=datetime.now(UTC) + timedelta(days=7),
        invited_by=principal.user_id,
    )
    db.add(invitation)
    await db.commit()
    return {"id": str(invitation.id), "expires_at": invitation.expires_at.isoformat(), "token": token}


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
