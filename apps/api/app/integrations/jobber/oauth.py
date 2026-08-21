"""Jobber OAuth 2.0 authorization-code + PKCE (S256). Docs: developer.getjobber.com 18 Aug 2026."""

from __future__ import annotations

import base64
import hashlib
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.crypto import encrypt_secret
from app.db.models import IntegrationConnection, OAuthState

AUTHORIZE_PATH = "/api/oauth/authorize"
TOKEN_PATH = "/api/oauth/token"
GRAPHQL_PATH = "/api/graphql"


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
    redirect_to: str | None = None,
) -> str:
    if not (settings.jobber_client_id and settings.jobber_client_secret and settings.jobber_redirect_uri):
        raise RuntimeError("Jobber OAuth is not configured")
    verifier, challenge = create_pkce_pair()
    state = secrets.token_urlsafe(32)
    session.add(
        OAuthState(
            organization_id=organization_id,
            user_id=user_id,
            provider="jobber",
            state=state,
            code_verifier=verifier,
            redirect_to=redirect_to,
            expires_at=datetime.now(UTC) + timedelta(minutes=10),
        )
    )
    await session.flush()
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
    return f"{settings.jobber_api_base.rstrip('/')}{AUTHORIZE_PATH}?{query}"


async def exchange_code(
    settings: Settings,
    *,
    code: str,
    code_verifier: str,
) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            f"{settings.jobber_api_base.rstrip('/')}{TOKEN_PATH}",
            data={
                "client_id": settings.jobber_client_id,
                "client_secret": settings.jobber_client_secret,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": settings.jobber_redirect_uri,
                "code_verifier": code_verifier,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        response.raise_for_status()
        return response.json()


async def fetch_account(settings: Settings, access_token: str) -> tuple[str | None, str | None]:
    async with httpx.AsyncClient(timeout=20.0) as client:
        response = await client.post(
            f"{settings.jobber_api_base.rstrip('/')}{GRAPHQL_PATH}",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
                "X-JOBBER-GRAPHQL-VERSION": settings.jobber_graphql_version,
            },
            json={"query": "query { account { id name } }"},
        )
        response.raise_for_status()
        payload = response.json()
    account = (payload.get("data") or {}).get("account") or {}
    return (
        str(account["id"]) if account.get("id") is not None else None,
        str(account["name"]) if account.get("name") is not None else None,
    )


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
        existing.encryption_key_version = 1
        existing.provider_account_id = account_id
        existing.provider_account_name = account_name
        existing.last_error = None
