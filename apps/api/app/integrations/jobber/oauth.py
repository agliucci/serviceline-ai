"""Jobber OAuth 2.0 authorization-code + PKCE (S256). Docs: developer.getjobber.com 18 Aug 2026."""

from __future__ import annotations

import base64
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from urllib.parse import urlencode
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.crypto import encrypt_secret
from app.db.models import IntegrationConnection, OAuthState

AUTHORIZE_PATH = "/api/oauth/authorize"
TOKEN_PATH = "/api/oauth/token"


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def create_pkce_pair() -> tuple[str, str]:
    verifier = _b64url(secrets.token_bytes(32))
    if len(verifier) < 43:
        verifier = (verifier + "abcdefghijklmnopqrstuvwxyz")[:43]
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    return verifier, challenge


async def start_oauth(
    session: AsyncSession,
    settings: Settings,
    *,
    organization_id: UUID,
    user_id: UUID,
) -> str:
    verifier, challenge = create_pkce_pair()
    state = secrets.token_urlsafe(32)
    session.add(
        OAuthState(
            organization_id=organization_id,
            user_id=user_id,
            provider="jobber",
            state=state,
            code_verifier=verifier,
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        )
    )
    query = urlencode(
        {
            "response_type": "code",
            "client_id": settings.jobber_client_id,
            "redirect_uri": settings.jobber_redirect_uri,
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
    )
    return f"{settings.jobber_api_base}{AUTHORIZE_PATH}?{query}"


async def store_tokens(
    session: AsyncSession,
    settings: Settings,
    organization_id: UUID,
    access_token: str,
    refresh_token: str,
    account_id: str | None,
    account_name: str | None,
) -> None:
    blob = encrypt_secret(
        f"{access_token}\n{refresh_token}",
        settings.credential_encryption_key,
    )
    existing = None
    from sqlalchemy import select

    existing = await session.scalar(
        select(IntegrationConnection).where(
            IntegrationConnection.organization_id == organization_id,
            IntegrationConnection.provider == "jobber",
        )
    )
    if existing is None:
        session.add(
            IntegrationConnection(
                organization_id=organization_id,
                provider="jobber",
                status="connected",
                encrypted_credentials=blob,
                encryption_key_version=1,
                provider_account_id=account_id,
                provider_account_name=account_name,
            )
        )
    else:
        existing.status = "connected"
        existing.encrypted_credentials = blob
        existing.last_error = None
