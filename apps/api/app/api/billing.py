"""Owner billing: Checkout, Customer Portal, status from DB."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_principal
from app.core.config import get_settings
from app.core.security import Principal
from app.db.models import BillingAccount
from app.db.session import get_db
from app.integrations.stripe import client as stripe_client

router = APIRouter(prefix="/api/v1/billing", tags=["billing"])


class CheckoutBody(BaseModel):
    plan: str = Field(default="base", description="base or pro")
    return_context: str = Field(
        default="billing", description="billing or onboarding — controls Checkout redirect URLs"
    )


def _owner_org_id(principal: Principal) -> UUID:
    if not principal.memberships:
        raise HTTPException(status_code=404, detail="Not found")
    for org_id, role in principal.memberships.items():
        if role == "owner":
            return org_id
    for org_id, role in principal.memberships.items():
        if role == "admin":
            return org_id
    raise HTTPException(status_code=403, detail="Owner or admin required")


async def _billing_row(db: AsyncSession, organization_id: UUID) -> BillingAccount:
    row = await db.scalar(
        select(BillingAccount).where(BillingAccount.organization_id == organization_id)
    )
    if row is None:
        row = BillingAccount(organization_id=organization_id, status="incomplete")
        db.add(row)
        await db.flush()
    return row


@router.get("/status")
async def billing_status(
    principal: Principal = Depends(get_principal),
    db: AsyncSession = Depends(get_db),
) -> dict:
    org_id = _owner_org_id(principal)
    settings = get_settings()
    row = await _billing_row(db, org_id)
    await db.commit()
    return {
        "organization_id": str(org_id),
        "configured": stripe_client.stripe_configured(settings),
        "status": row.status,
        "stripe_customer_id": row.stripe_customer_id,
        "stripe_subscription_id": row.stripe_subscription_id,
        "cancel_at_period_end": row.cancel_at_period_end,
        "current_period_start": row.current_period_start.isoformat() if row.current_period_start else None,
        "current_period_end": row.current_period_end.isoformat() if row.current_period_end else None,
        "has_customer": bool(row.stripe_customer_id),
        "plans": {
            "base": {
                "available": bool((settings.stripe_price_base_monthly or "").strip()),
                "label": "Base",
                "amount_display": "$149",
            },
            "pro": {
                "available": bool((settings.stripe_price_pro_monthly or "").strip()),
                "label": "Pro",
                "amount_display": "$299",
            },
        },
    }


@router.post("/checkout")
async def start_checkout(
    body: CheckoutBody | None = None,
    principal: Principal = Depends(get_principal),
    db: AsyncSession = Depends(get_db),
) -> dict:
    org_id = _owner_org_id(principal)
    settings = get_settings()
    if not stripe_client.stripe_configured(settings):
        raise HTTPException(status_code=503, detail="Stripe is not configured")
    row = await _billing_row(db, org_id)
    web = settings.public_web_url.rstrip("/")
    plan = (body.plan if body else "base") or "base"
    return_context = (body.return_context if body else "billing") or "billing"
    if return_context == "onboarding":
        success_url = (
            f"{web}/app/onboarding?checkout=success&session_id={{CHECKOUT_SESSION_ID}}"
        )
        cancel_url = f"{web}/app/onboarding?checkout=cancel"
    else:
        success_url = f"{web}/app/billing?checkout=success&session_id={{CHECKOUT_SESSION_ID}}"
        cancel_url = f"{web}/app/billing?checkout=cancel"
    try:
        session = stripe_client.create_checkout_session(
            organization_id=str(org_id),
            customer_email=principal.email,
            stripe_customer_id=row.stripe_customer_id,
            success_url=success_url,
            cancel_url=cancel_url,
            plan=plan,
            settings=settings,
        )
    except stripe_client.StripeNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001 — surface Stripe errors safely
        raise HTTPException(status_code=502, detail=f"Stripe Checkout failed: {exc}") from exc
    await db.commit()
    return {"checkout_url": session.url, "session_id": session.id}


@router.post("/portal")
async def start_portal(
    principal: Principal = Depends(get_principal),
    db: AsyncSession = Depends(get_db),
) -> dict:
    org_id = _owner_org_id(principal)
    settings = get_settings()
    if not (settings.stripe_secret_key or "").strip():
        raise HTTPException(status_code=503, detail="Stripe is not configured")
    row = await _billing_row(db, org_id)
    if not row.stripe_customer_id:
        raise HTTPException(status_code=400, detail="No Stripe customer yet — subscribe first")
    web = settings.public_web_url.rstrip("/")
    try:
        session = stripe_client.create_portal_session(
            stripe_customer_id=row.stripe_customer_id,
            return_url=f"{web}/app/billing",
            settings=settings,
        )
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Stripe Portal failed: {exc}") from exc
    await db.commit()
    return {"portal_url": session.url}
