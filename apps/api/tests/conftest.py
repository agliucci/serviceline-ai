from __future__ import annotations

import os

os.environ["APP_ENV"] = "test"
os.environ["DEMO_MODE"] = "true"
os.environ.setdefault("ALLOW_DEMO_SEED", "true")
os.environ.setdefault("CREDENTIAL_ENCRYPTION_KEY", "test-encryption-key-32bytes-min")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+asyncpg://serviceline:serviceline@localhost:55432/serviceline",
)
os.environ.setdefault(
    "DATABASE_URL_SYNC",
    "postgresql://serviceline:serviceline@localhost:55432/serviceline",
)
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("SUPABASE_JWT_SECRET", "test-jwt-secret-for-unit-tests-please-change")
os.environ.setdefault("RETELL_API_KEY", "test_retell_key")
# Isolate Stripe from developer .env during unit tests.
os.environ["STRIPE_SECRET_KEY"] = ""
os.environ["STRIPE_PRICE_BASE_MONTHLY"] = ""
os.environ["STRIPE_WEBHOOK_SECRET"] = ""

from collections.abc import AsyncIterator
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from jose import jwt
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import reset_settings_cache
from app.db.session import get_session_factory, reset_engine
from app.main import create_app


@pytest.fixture(autouse=True)
def _reset_settings() -> None:
    reset_settings_cache()
    reset_engine()
    yield
    reset_settings_cache()
    reset_engine()


@pytest.fixture
async def db() -> AsyncIterator[AsyncSession]:
    factory = get_session_factory()
    async with factory() as session:
        yield session


@pytest.fixture
def app():
    reset_settings_cache()
    return create_app()


@pytest.fixture
async def client(app) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


def mint_token(user_id: UUID, email: str = "user@example.com") -> str:
    return jwt.encode(
        {"sub": str(user_id), "email": email},
        os.environ["SUPABASE_JWT_SECRET"],
        algorithm="HS256",
    )
