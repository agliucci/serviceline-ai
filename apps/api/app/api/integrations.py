"""Integration status and safe connection tests for owners/admins."""

from __future__ import annotations

from datetime import UTC, datetime
from urllib.parse import urlencode
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_principal
from app.core.config import get_settings
from app.core.security import Principal
from app.db.models import IntegrationConnection, OAuthState
from app.db.session import get_db
from app.integrations.jobber.oauth import (
    exchange_code,
    fetch_account,
    start_oauth,
    store_tokens,
)
from app.integrations.retell.client import check_retell_connection, retell_configured

router = APIRouter(prefix="/api/v1/integrations", tags=["integrations"])


def _primary_org_id(principal: Principal) -> UUID:
    if not principal.memberships:
        raise HTTPException(status_code=404, detail="Not found")
    # Prefer owner/admin memberships.
    for org_id, role in principal.memberships.items():
        if role in {"owner", "admin"}:
            return org_id
    return next(iter(principal.memberships))


@router.get("/status")
async def integration_status(
    principal: Principal = Depends(get_principal),
    db: AsyncSession = Depends(get_db),
) -> dict:
    settings = get_settings()
    jobber_keys = bool(
        (settings.jobber_client_id or "").strip() and (settings.jobber_client_secret or "").strip()
    )
    jobber_connected = False
    jobber_account = None
    if principal.memberships:
        org_id = _primary_org_id(principal)
        conn = await db.scalar(
            select(IntegrationConnection).where(
                IntegrationConnection.organization_id == org_id,
                IntegrationConnection.provider == "jobber",
                IntegrationConnection.status == "connected",
            )
        )
        if conn is not None:
            jobber_connected = True
            jobber_account = conn.provider_account_name
    return {
        "retell": {
            "configured": retell_configured(),
            "allow_number_purchase": settings.retell_allow_number_purchase,
        },
        "calcom": {
            "configured": bool((settings.calcom_api_key or "").strip()),
            "booking_enabled": bool(
                (settings.calcom_api_key or "").strip()
                and (settings.calcom_default_event_type_id or "").strip()
            ),
        },
        "jobber": {
            "configured": jobber_keys,
            "connected": jobber_connected,
            "account_name": jobber_account,
            "dashboard_url": "https://secure.getjobber.com/",
        },
        "stripe": {
            "configured": bool(
                (settings.stripe_secret_key or "").strip()
                and (settings.stripe_price_base_monthly or "").strip()
            )
        },
        "twilio": {
            "configured": bool(
                (settings.twilio_account_sid or "").strip()
                and (settings.twilio_auth_token or "").strip()
            )
        },
        "resend": {"configured": bool((settings.resend_api_key or "").strip())},
    }


@router.post("/retell/test")
async def test_retell(principal: Principal = Depends(get_principal)) -> dict:
    if not principal.memberships and not principal.is_platform_admin:
        # still allow if they somehow have session without org — bootstrap creates org
        pass
    # Owners/admins preferred; viewers can see status but not spam test — require any membership
    if not principal.memberships and not principal.is_platform_admin:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Not found")
    # Prefer owner/admin if memberships exist
    if principal.memberships and not principal.is_platform_admin:
        roles = set(principal.memberships.values())
        if not roles.intersection({"owner", "admin"}):
            from fastapi import HTTPException

            raise HTTPException(status_code=404, detail="Not found")
    return check_retell_connection()


@router.post("/jobber/connect")
async def jobber_connect(
    principal: Principal = Depends(get_principal),
    db: AsyncSession = Depends(get_db),
) -> dict:
    if not principal.memberships and not principal.is_platform_admin:
        raise HTTPException(status_code=404, detail="Not found")
    if principal.memberships:
        roles = set(principal.memberships.values())
        if not principal.is_platform_admin and not roles.intersection({"owner", "admin"}):
            raise HTTPException(status_code=404, detail="Not found")
    settings = get_settings()
    if not (
        (settings.jobber_client_id or "").strip()
        and (settings.jobber_client_secret or "").strip()
        and (settings.jobber_redirect_uri or "").strip()
    ):
        raise HTTPException(status_code=503, detail="Jobber is not configured")
    org_id = _primary_org_id(principal)
    principal.require_role(org_id, "owner", "admin")
    authorize_url = await start_oauth(
        db,
        settings,
        organization_id=org_id,
        user_id=principal.user_id,
        redirect_to=f"{settings.public_web_url.rstrip('/')}/app/integrations",
    )
    await db.commit()
    return {"authorize_url": authorize_url}


@router.get("/jobber/callback")
async def jobber_callback(
    code: str | None = Query(default=None),
    state: str | None = Query(default=None),
    error: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> RedirectResponse:
    settings = get_settings()
    web = settings.public_web_url.rstrip("/")
    fail_qs = urlencode({"jobber": "error", "detail": error or "missing_code"})
    if error or not code or not state:
        return RedirectResponse(f"{web}/app/integrations?{fail_qs}", status_code=303)

    row = await db.scalar(
        select(OAuthState).where(
            OAuthState.provider == "jobber",
            OAuthState.state == state,
            OAuthState.consumed_at.is_(None),
        )
    )
    if row is None or row.expires_at < datetime.now(UTC) or not row.code_verifier:
        return RedirectResponse(
            f"{web}/app/integrations?{urlencode({'jobber': 'error', 'detail': 'invalid_state'})}",
            status_code=303,
        )

    try:
        tokens = await exchange_code(settings, code=code, code_verifier=row.code_verifier)
        access = str(tokens.get("access_token") or "")
        refresh = str(tokens.get("refresh_token") or "")
        if not access or not refresh:
            raise RuntimeError("Jobber token response missing access/refresh token")
        account_id, account_name = await fetch_account(settings, access)
        await store_tokens(
            db,
            settings,
            row.organization_id,
            access,
            refresh,
            account_id,
            account_name,
        )
        row.consumed_at = datetime.now(UTC)
        await db.commit()
    except Exception:  # noqa: BLE001 — redirect with error; avoid leaking provider details
        await db.rollback()
        return RedirectResponse(
            f"{web}/app/integrations?{urlencode({'jobber': 'error', 'detail': 'token_exchange_failed'})}",
            status_code=303,
        )

    dest = row.redirect_to or f"{web}/app/integrations"
    sep = "&" if "?" in dest else "?"
    return RedirectResponse(f"{dest}{sep}jobber=connected", status_code=303)
