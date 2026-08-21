"""Email client helpers."""

from __future__ import annotations

from unittest.mock import MagicMock

from app.integrations.email.client import email_ready


def test_email_ready_smtp_in_dev() -> None:
    settings = MagicMock(
        resend_api_key="",
        app_env="development",
        smtp_dev_host="localhost",
    )
    assert email_ready(settings) is True


def test_email_ready_false_in_prod_without_resend() -> None:
    settings = MagicMock(
        resend_api_key="",
        app_env="production",
        smtp_dev_host="localhost",
    )
    assert email_ready(settings) is False
