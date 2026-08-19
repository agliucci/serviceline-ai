import pytest


@pytest.mark.asyncio
async def test_live_and_meta(client) -> None:
    live = await client.get("/health/live")
    assert live.status_code == 200
    assert live.json()["branding"]["product_name"]
    meta = await client.get("/api/v1/meta")
    assert meta.json()["demo_mode"] is True
    assert meta.json()["env"] == "test"
