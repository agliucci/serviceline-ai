"""Stripe client helpers (mocked)."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from app.integrations.stripe.client import StripeNotConfigured, stripe_configured


def test_stripe_configured_requires_key_and_price(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.integrations.stripe.client.get_settings",
        lambda: MagicMock(stripe_secret_key="", stripe_price_base_monthly=""),
    )
    assert stripe_configured() is False
    monkeypatch.setattr(
        "app.integrations.stripe.client.get_settings",
        lambda: MagicMock(stripe_secret_key="sk_test_x", stripe_price_base_monthly=""),
    )
    assert stripe_configured() is False
    monkeypatch.setattr(
        "app.integrations.stripe.client.get_settings",
        lambda: MagicMock(stripe_secret_key="sk_test_x", stripe_price_base_monthly="price_x"),
    )
    assert stripe_configured() is True


def test_create_checkout_requires_price(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.integrations.stripe import client as stripe_client

    monkeypatch.setattr(
        stripe_client,
        "get_settings",
        lambda: MagicMock(
            stripe_secret_key="sk_test_x",
            stripe_api_version="2025-10-29.clover",
            stripe_price_base_monthly="",
            stripe_price_pro_monthly="",
            stripe_trial_period_days=0,
        ),
    )
    with pytest.raises(StripeNotConfigured):
        stripe_client.create_checkout_session(
            organization_id="org",
            customer_email="a@b.com",
            stripe_customer_id=None,
            success_url="https://example.com/ok",
            cancel_url="https://example.com/cancel",
        )


def test_resolve_price_id_pro(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.integrations.stripe import client as stripe_client

    monkeypatch.setattr(
        stripe_client,
        "get_settings",
        lambda: MagicMock(
            stripe_price_base_monthly="price_base",
            stripe_price_pro_monthly="price_pro",
        ),
    )
    plan, price = stripe_client.resolve_price_id("pro")
    assert plan == "pro"
    assert price == "price_pro"
