import pytest
from unittest.mock import AsyncMock, patch
from src.services.cache_service import CacheService

@pytest.mark.asyncio
@patch("redis.asyncio.Redis")
async def test_cache_service_get_and_set(mock_redis_cls):
    # Setup mock redis instance
    mock_redis = AsyncMock()
    mock_redis_cls.return_value = mock_redis
    
    # Initialize service with mocked redis
    service = CacheService()
    
    # 1. Test GET cache miss
    mock_redis.get.return_value = None
    res = await service.get("miss_key")
    assert res is None
    mock_redis.get.assert_awaited_once_with("miss_key")
    
    # 2. Test GET cache hit
    mock_redis.get.reset_mock()
    mock_redis.get.return_value = '{"sentiment": "POSITIVE", "score": 0.99}'
    res = await service.get("hit_key")
    assert res == {"sentiment": "POSITIVE", "score": 0.99}
    mock_redis.get.assert_awaited_once_with("hit_key")
    
    # 3. Test SET operation (must call setex with serialized dict)
    await service.set("new_key", {"sentiment": "NEGATIVE", "score": 0.95})
    # Note: TTL is read from config (default 300)
    mock_redis.setex.assert_awaited_once_with(
        "new_key", 
        300, 
        '{"sentiment": "NEGATIVE", "score": 0.95}'
    )
