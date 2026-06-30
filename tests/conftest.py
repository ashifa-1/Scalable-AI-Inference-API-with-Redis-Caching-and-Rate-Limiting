import sys
import time
from unittest.mock import MagicMock, AsyncMock

# 1. Mock torch and transformers to prevent heavy package loading
mock_torch = MagicMock()
mock_transformers = MagicMock()

sys.modules["torch"] = mock_torch
sys.modules["transformers"] = mock_transformers

def mock_pipeline(task, model=None, **kwargs):
    """Mocks transformers pipeline to return positive sentiment mock output."""
    mock_clf = MagicMock()
    mock_clf.return_value = [{"label": "POSITIVE", "score": 0.999}]
    return mock_clf

mock_transformers.pipeline = mock_pipeline


# 2. Implement an In-Memory Redis Mock for integration testing
class FakePipeline:
    def __init__(self, fake_redis):
        self.fake_redis = fake_redis
        self.commands = []

    def zremrangebyscore(self, key, min_score, max_score):
        self.commands.append(("zremrangebyscore", (key, min_score, max_score)))
        return self

    def zadd(self, key, mapping):
        self.commands.append(("zadd", (key, mapping)))
        return self

    def expire(self, key, time_sec):
        self.commands.append(("expire", (key, time_sec)))
        return self

    def zcard(self, key):
        self.commands.append(("zcard", (key,)))
        return self

    async def execute(self):
        results = []
        for cmd, args in self.commands:
            if cmd == "zremrangebyscore":
                key, min_s, max_s = args
                zset = self.fake_redis.db.setdefault(key, [])
                original_len = len(zset)
                # Keep members whose score is not in [min_s, max_s]
                zset = [item for item in zset if not (min_s <= item[1] <= max_s)]
                self.fake_redis.db[key] = zset
                results.append(original_len - len(zset))
            elif cmd == "zadd":
                key, mapping = args
                zset = self.fake_redis.db.setdefault(key, [])
                added = 0
                for member, score in mapping.items():
                    # Update score if member exists
                    found = False
                    for item in zset:
                        if item[0] == member:
                            item[1] = score
                            found = True
                            break
                    if not found:
                        zset.append([member, score])
                        added += 1
                results.append(added)
            elif cmd == "expire":
                results.append(True)
            elif cmd == "zcard":
                key, = args
                zset = self.fake_redis.db.get(key, [])
                results.append(len(zset))
        return results

class FakeRedis:
    def __init__(self, **kwargs):
        # Shared database state
        if not hasattr(FakeRedis, "_shared_db"):
            FakeRedis._shared_db = {}
        self.db = FakeRedis._shared_db

    async def get(self, key):
        return self.db.get(key)

    async def setex(self, key, ttl, value):
        self.db[key] = value
        return True

    async def zrange(self, key, start, end, withscores=False):
        zset = self.db.get(key, [])
        # Sorted by score
        zset_sorted = sorted(zset, key=lambda x: x[1])
        if start < len(zset_sorted):
            sliced = zset_sorted[start:end+1] if end != -1 else zset_sorted[start:]
            if withscores:
                return [(item[0], item[1]) for item in sliced]
            return [item[0] for item in sliced]
        return []

    def pipeline(self):
        return FakePipeline(self)

    async def delete(self, key):
        if key in self.db:
            del self.db[key]
            return 1
        return 0

    async def close(self):
        pass

# Intercept and patch redis.asyncio.Redis
import redis.asyncio
redis.asyncio.Redis = FakeRedis
