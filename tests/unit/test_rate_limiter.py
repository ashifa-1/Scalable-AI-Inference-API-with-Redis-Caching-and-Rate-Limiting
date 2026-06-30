import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.services.rate_limiter_service import RateLimiterService

@pytest.mark.asyncio
@patch("redis.asyncio.Redis")
async def test_rate_limiter_behavior(mock_redis_cls):
    mock_redis = AsyncMock()
    mock_redis_cls.return_value = mock_redis
    
    # Instantiate limiter service
    service = RateLimiterService()
    # Explicitly configure limit to 5
    service.limit = 5
    service.window_seconds = 60
    
    # Mock the pipeline object returned by self.redis.pipeline()
    mock_pipe = MagicMock()
    mock_pipe.execute = AsyncMock()
    mock_redis.pipeline = MagicMock(return_value=mock_pipe)
    
    # Mock the results of pipe.execute()
    # The 4th element (index 3) is the result of zcard (total count)
    # Scenario A: Count is 3 (within limit of 5)
    mock_pipe.execute.return_value = [0, 1, True, 3]
    allowed = await service.allow_request("192.168.1.1")
    assert allowed is True
    
    # Scenario B: Count is 6 (exceeds limit of 5)
    mock_pipe.execute.return_value = [0, 1, True, 6]
    allowed = await service.allow_request("192.168.1.1")
    assert allowed is False
