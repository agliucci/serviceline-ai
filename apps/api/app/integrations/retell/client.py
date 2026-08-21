"""Retell AI HTTP client. Official SDK: retell-sdk. Docs consulted 2026-08-20."""

from __future__ import annotations

from typing import Any

from retell import Retell

from app.core.config import get_settings


class RetellNotConfiguredError(RuntimeError):
    pass


def retell_configured() -> bool:
    key = (get_settings().retell_api_key or "").strip()
    return bool(key) and key not in {"replace-me", "test_retell_key"}


def get_retell_client() -> Retell:
    settings = get_settings()
    if not retell_configured():
        raise RetellNotConfiguredError("RETELL_API_KEY is not set")
    return Retell(
        api_key=settings.retell_api_key.strip(),
        base_url=settings.retell_api_base or "https://api.retellai.com",
    )


def check_retell_connection() -> dict[str, Any]:
    """Validate the API key with a lightweight official SDK call (list voices)."""
    if not retell_configured():
        return {
            "configured": False,
            "ok": False,
            "provider": "retell",
            "message": "Add RETELL_API_KEY to .env (Retell dashboard → API Keys). Do not buy a number yet.",
        }
    try:
        client = get_retell_client()
        voices = client.voice.list()
        # SDK may return a list or an object with data
        items = voices if isinstance(voices, list) else getattr(voices, "data", voices)
        count = len(items) if items is not None and hasattr(items, "__len__") else None
        return {
            "configured": True,
            "ok": True,
            "provider": "retell",
            "voice_count": count,
            "message": "Retell API key works. Number purchase follows Stripe trial when RETELL_ALLOW_NUMBER_PURCHASE=true.",
            "allow_number_purchase": get_settings().retell_allow_number_purchase,
        }
    except Exception as exc:  # noqa: BLE001 — surface provider error text to admins
        return {
            "configured": True,
            "ok": False,
            "provider": "retell",
            "message": f"Retell rejected the key or request: {exc}",
            "allow_number_purchase": get_settings().retell_allow_number_purchase,
        }
