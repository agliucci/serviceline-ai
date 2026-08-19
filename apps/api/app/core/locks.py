"""Redis distributed lock. Fail closed if Redis is unavailable during exclusive booking."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import redis.asyncio as redis

from app.core.config import get_settings


class LockNotAcquired(Exception):
    pass


@asynccontextmanager
async def redis_lock(name: str, ttl_seconds: int = 15) -> AsyncIterator[str]:
    settings = get_settings()
    client = redis.from_url(settings.redis_url, decode_responses=True)
    token = str(uuid.uuid4())
    acquired = await client.set(f"lock:{name}", token, nx=True, ex=ttl_seconds)
    if not acquired:
        await client.aclose()
        raise LockNotAcquired(name)
    try:
        yield token
    finally:
        await client.eval(
            """
            if redis.call("get", KEYS[1]) == ARGV[1] then
              return redis.call("del", KEYS[1])
            else
              return 0
            end
            """,
            1,
            f"lock:{name}",
            token,
        )
        await client.aclose()


async def with_lock_retry(name: str, ttl_seconds: int = 15, attempts: int = 8) -> AsyncIterator[str]:
    last: Exception | None = None
    for _ in range(attempts):
        try:
            async with redis_lock(name, ttl_seconds) as token:
                yield token
                return
        except LockNotAcquired as exc:
            last = exc
            await asyncio.sleep(0.05)
    raise LockNotAcquired(str(last))
