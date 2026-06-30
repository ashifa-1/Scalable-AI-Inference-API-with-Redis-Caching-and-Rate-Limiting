import json
import redis.asyncio as redis
from src.config import settings

class CacheService:
    def __init__(self):
        self.client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            decode_responses=True
        )

    async def get(self, key: str) -> dict or None:
        """Fetches from Redis and deserializes the JSON string into a Python dict."""
        value = await self.client.get(key)
        if value:
            return json.loads(value)
        return None

    async def set(self, key: str, value: dict) -> None:
        """Serializes dict to JSON string and stores it in Redis with a TTL using setex."""
        serialized = json.dumps(value)
        await self.client.setex(key, settings.CACHE_TTL_SECONDS, serialized)

    async def close(self) -> None:
        """Closes the Redis connection pool."""
        await self.client.close()

cache_service = CacheService()
