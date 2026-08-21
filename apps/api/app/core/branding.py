"""Centralized product branding. Rename via environment, not scattered string edits."""

from __future__ import annotations

import os


def product_name() -> str:
    return os.environ.get("PUBLIC_PRODUCT_NAME", "ServiceLine AI")


def product_slug() -> str:
    return os.environ.get("PRODUCT_SLUG", "serviceline-ai")


def support_email() -> str:
    """Empty when unset or still a launch placeholder — do not expose on public pages."""
    value = os.environ.get("PUBLIC_SUPPORT_EMAIL", "").strip()
    lowered = value.lower()
    if not value or "example.com" in lowered or "placeholder" in lowered:
        return ""
    return value


def legal_entity() -> str:
    value = os.environ.get("PUBLIC_LEGAL_ENTITY", "").strip()
    lowered = value.lower()
    if not value or "placeholder" in lowered or "example operator" in lowered:
        return product_name()
    return value


def tagline() -> str:
    return os.environ.get(
        "PUBLIC_TAGLINE",
        "The AI receptionist built for HVAC service companies.",
    )


def as_dict() -> dict[str, str]:
    return {
        "product_name": product_name(),
        "product_slug": product_slug(),
        "support_email": support_email(),
        "legal_entity": legal_entity(),
        "tagline": tagline(),
    }
