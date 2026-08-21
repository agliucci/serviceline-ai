"""Stripe Billing client (API version from settings, default 2025-10-29.clover)."""

from __future__ import annotations

from typing import Any

import stripe

from app.core.config import Settings, get_settings


class StripeNotConfigured(RuntimeError):
    pass


def _configure(settings: Settings | None = None) -> Settings:
    settings = settings or get_settings()
    if not (settings.stripe_secret_key or "").strip():
        raise StripeNotConfigured("STRIPE_SECRET_KEY is not set")
    stripe.api_key = settings.stripe_secret_key
    stripe.api_version = settings.stripe_api_version
    return settings


def stripe_configured(settings: Settings | None = None) -> bool:
    settings = settings or get_settings()
    return bool((settings.stripe_secret_key or "").strip() and (settings.stripe_price_base_monthly or "").strip())


def resolve_price_id(plan: str | None = None, settings: Settings | None = None) -> tuple[str, str]:
    """Return (normalized_plan, stripe_price_id). plan is base|pro; default base."""
    settings = settings or get_settings()
    key = (plan or "base").strip().lower()
    if key in ("", "base", "starter"):
        price_id = (settings.stripe_price_base_monthly or "").strip()
        if not price_id:
            raise StripeNotConfigured("STRIPE_PRICE_BASE_MONTHLY is not set")
        return "base", price_id
    if key == "pro":
        price_id = (settings.stripe_price_pro_monthly or "").strip()
        if not price_id:
            raise StripeNotConfigured("STRIPE_PRICE_PRO_MONTHLY is not set")
        return "pro", price_id
    raise StripeNotConfigured(f"Unknown plan: {plan}")


def create_checkout_session(
    *,
    organization_id: str,
    customer_email: str | None,
    stripe_customer_id: str | None,
    success_url: str,
    cancel_url: str,
    plan: str | None = None,
    settings: Settings | None = None,
) -> stripe.checkout.Session:
    settings = _configure(settings)
    plan_key, price_id = resolve_price_id(plan, settings)

    params: dict[str, Any] = {
        "mode": "subscription",
        "line_items": [{"price": price_id, "quantity": 1}],
        "success_url": success_url,
        "cancel_url": cancel_url,
        "client_reference_id": organization_id,
        "metadata": {"organization_id": organization_id, "plan": plan_key},
        "subscription_data": {
            "metadata": {"organization_id": organization_id, "plan": plan_key}
        },
        "allow_promotion_codes": True,
    }
    trial_days = int(getattr(settings, "stripe_trial_period_days", 0) or 0)
    if trial_days > 0:
        params["subscription_data"]["trial_period_days"] = trial_days
    if stripe_customer_id:
        params["customer"] = stripe_customer_id
    elif customer_email:
        params["customer_email"] = customer_email

    return stripe.checkout.Session.create(**params)


def create_portal_session(
    *,
    stripe_customer_id: str,
    return_url: str,
    settings: Settings | None = None,
) -> stripe.billing_portal.Session:
    settings = _configure(settings)
    params: dict[str, Any] = {
        "customer": stripe_customer_id,
        "return_url": return_url,
    }
    portal_cfg = (settings.stripe_customer_portal_configuration_id or "").strip()
    if portal_cfg:
        params["configuration"] = portal_cfg
    return stripe.billing_portal.Session.create(**params)


def construct_event(payload: bytes, signature_header: str | None, settings: Settings | None = None) -> stripe.Event:
    settings = _configure(settings)
    secret = (settings.stripe_webhook_secret or "").strip()
    if not secret:
        raise StripeNotConfigured("STRIPE_WEBHOOK_SECRET is not set")
    if not signature_header:
        raise stripe.SignatureVerificationError("Missing Stripe-Signature header", signature_header or "")
    return stripe.Webhook.construct_event(payload, signature_header, secret)


def retrieve_subscription(subscription_id: str, settings: Settings | None = None) -> stripe.Subscription:
    _configure(settings)
    return stripe.Subscription.retrieve(subscription_id)
