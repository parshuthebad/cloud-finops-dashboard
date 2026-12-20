import json
from typing import Any
from redis.asyncio import Redis

from app.core.config import settings

redis_client = Redis.from_url(settings.REDIS_URL, decode_responses=True)

ANALYTICS_CACHE_KEYS = (
    "finops:analytics:overview",
    "finops:analytics:trends",
    "finops:analytics:breakdown",
)


async def get_cached_json(key: str) -> Any | None:
    try:
        raw = await redis_client.get(key)
        return json.loads(raw) if raw else None
    except Exception:
        return None


async def set_cached_json(key: str, value: Any, ttl: int | None = None) -> None:
    try:
        await redis_client.set(key, json.dumps(value), ex=ttl or settings.ANALYTICS_CACHE_TTL)
    except Exception:
        pass


async def invalidate_analytics_cache() -> None:
    try:
        await redis_client.delete(*ANALYTICS_CACHE_KEYS)
    except Exception:
        pass
