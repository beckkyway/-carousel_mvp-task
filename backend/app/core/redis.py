import redis.asyncio as redis

from app.core.config import get_settings


settings = get_settings()
redis_client = redis.from_url(settings.redis_url, decode_responses=True)


async def set_status(key: str, value: str, ttl_seconds: int = 3600) -> None:
    await redis_client.setex(key, ttl_seconds, value)


async def get_status(key: str) -> str | None:
    return await redis_client.get(key)
