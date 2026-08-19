"""Request dependencies: verified JWT + membership. Caller cannot supply a trusted role."""

from __future__ import annotations

from uuid import UUID

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import Principal, bearer_token, decode_access_token
from app.db.models import OrganizationMembership
from app.db.session import get_db


async def get_principal(
    authorization: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> Principal:
    payload = decode_access_token(bearer_token(authorization))
    sub = payload.get("sub")
    if not sub:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")
    user_id = UUID(str(sub))
    rows = (
        await db.scalars(
            select(OrganizationMembership).where(
                OrganizationMembership.user_id == user_id,
                OrganizationMembership.status == "active",
                OrganizationMembership.removed_at.is_(None),
            )
        )
    ).all()
    memberships = {row.organization_id: row.role for row in rows}
    settings = get_settings()
    return Principal(
        user_id=user_id,
        email=payload.get("email"),
        memberships=memberships,
        is_platform_admin=str(user_id) in settings.platform_admin_ids,
    )


def require_org_role(*roles: str):
    async def _inner(
        organization_id: UUID,
        principal: Principal = Depends(get_principal),
    ) -> Principal:
        principal.require_role(organization_id, *roles)
        return principal

    return _inner
