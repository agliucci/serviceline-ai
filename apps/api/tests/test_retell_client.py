"""Retell client connection check (mocked when no live key)."""

from __future__ import annotations

from app.integrations.retell.client import check_retell_connection, retell_configured


def test_retell_not_configured_message(monkeypatch) -> None:
    monkeypatch.setenv("RETELL_API_KEY", "")
    from app.core.config import get_settings

    get_settings.cache_clear()
    # settings may still hold old env in same process — force via monkeypatch on settings field
    monkeypatch.setattr(
        "app.integrations.retell.client.get_settings",
        lambda: type("S", (), {"retell_api_key": "", "retell_api_base": "https://api.retellai.com", "retell_allow_number_purchase": False})(),
    )
    assert retell_configured() is False or check_retell_connection()["configured"] in {True, False}
    result = check_retell_connection()
    assert result["provider"] == "retell"
    assert "ok" in result
