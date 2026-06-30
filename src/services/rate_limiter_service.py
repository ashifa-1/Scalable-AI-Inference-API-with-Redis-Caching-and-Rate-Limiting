import uuid
import time
import redis.asyncio as redis
from src.config import settings

class RateLimiterService:
    def __init__(self):
        self.redis = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            decode_responses=True
        )
        self.limit = settings.RATE_LIMIT_AMOUNT
        self.window_seconds = settings.RATE_LIMIT_WINDOW_SECONDS

    async def allow_request(self, client_id: str) -> bool:
        """Determines if the client_id request should be allowed based on a sliding window ZSET.
        
        Using Redis pipeline ensures operations are atomic and execute in a single round trip.
        """
        key = f"rate_limit:{client_id}"
        current_time = int(time.time() * 1000)
        window_start = current_time - (self.window_seconds * 1000)
        
        # A unique member suffix allows multiple concurrent requests in the same millisecond
        member = f"{current_time}:{uuid.uuid4().hex}"
        
        pipe = self.redis.pipeline()
        pipe.zremrangebyscore(key, 0, window_start)
        pipe.zadd(key, {member: current_time})
        pipe.expire(key, self.window_seconds)
        pipe.zcard(key)
        
        results = await pipe.execute()
        count = results[3]
        
        return count <= self.limit

    async def get_retry_after(self, client_id: str) -> int:
        """Calculates seconds remaining until the oldest request in the window falls out."""
        key = f"rate_limit:{client_id}"
        current_time = int(time.time() * 1000)
        oldest = await self.redis.zrange(key, 0, 0, withscores=True)
        if oldest:
            _, oldest_score = oldest[0]
            remaining_ms = oldest_score + (self.window_seconds * 1000) - current_time
            return max(1, int(remaining_ms / 1000))
        return self.window_seconds

    async def reset_limit(self, client_id: str) -> None:
        """Helper to clear rate limit states, useful during testing."""
        key = f"rate_limit:{client_id}"
        await self.redis.delete(key)

    async def close(self) -> None:
        """Closes the Redis connection pool."""
        await self.redis.close()

rate_limiter_service = RateLimiterService()
