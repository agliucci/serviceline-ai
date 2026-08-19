"""JWT verification and role helpers. Never trust a client-supplied role."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from fastapi import Header, HTTPException, status
from jose import JWTError, jwt

from app.core.config import Settings, get_settings

ROLE_RANK = {
    "viewer": 10,
    "dispatcher": 20,
    "admin": 30,
    "owner": 40,
    "platform_admin": 100,
}


@dataclass(frozen=True)
class Principal:
    user_id: UUID
    email: str | None
    memberships: dict[UUID, str]
    is_platform_admin: bool

    def role_for(self, organization_id: UUID) -> str | None:
        return self.memberships.get(organization_id)

    def require_role(self, organization_id: UUID, *roles: str) -> str:
        role = self.role_for(organization_id)
        if role is None or role not in roles:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
        return role


def decode_access_token(token: str, settings: Settings | None = None) -> dict[str, Any]:
    settings = settings or get_settings()
    try:
        return jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=["HS256"],
            options={"verify_aud": False},
        )
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        ) from exc


def bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return authorization.split(" ", 1)[1].strip()


def parse_bearer(authorization: str | None = Header(default=None)) -> dict[str, Any]:
    return decode_access_token(bearer_token(authorization))
