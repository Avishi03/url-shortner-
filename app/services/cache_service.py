import redis.asyncio as redis
from app.core.config import settings

redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)

async def get_cached_url(short_code: str):
    return await redis_client.get(f"url:{short_code}")

async def set_cached_url(short_code: str, original_url: str):
    await redis_client.setex(f"url:{short_code}", 86400, original_url)
