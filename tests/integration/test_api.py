import time
import pytest
import httpx
from src.main import app
from src.services.rate_limiter_service import rate_limiter_service
from src.services.model_service import model_service

@pytest.mark.asyncio
async def test_predict_endpoint_flow():
    # httpx.AsyncClient handles the app's lifespans dynamically (loading model and setups)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Reset the rate limit for this test client IP (defaulting to 127.0.0.1 in tests)
        await rate_limiter_service.reset_limit("127.0.0.1")

        await model_service.load_model()

        # 1. Health check confirmation
        health_resp = await client.get("/health")
        assert health_resp.status_code == 200
        assert health_resp.json() == {"status": "ok", "model_loaded": True}

        # 2. Make first request (Cold Start / Cache Miss)
        payload = {"text": "This product is absolutely amazing, highly recommend!"}
        t0 = time.perf_counter()
        resp1 = await client.post("/predict", json=payload)
        t1 = time.perf_counter()
        dur1 = t1 - t0

        assert resp1.status_code == 200
        data1 = resp1.json()
        assert data1["cached"] is False
        assert "sentiment" in data1
        assert "score" in data1

        # 3. Make second request with identical payload (Cache Hit)
        t2 = time.perf_counter()
        resp2 = await client.post("/predict", json=payload)
        t3 = time.perf_counter()
        dur2 = t3 - t2

        assert resp2.status_code == 200
        data2 = resp2.json()
        assert data2["cached"] is True
        assert data2["sentiment"] == data1["sentiment"]
        assert data2["score"] == data1["score"]

        # Cache bypass performance benchmarking (80%+ latency savings)
        print(f"Cold inference: {dur1:.4f}s | Cached query: {dur2:.4f}s")
        assert dur2 < dur1
        # In a real environment, cached response takes < 5ms while model inference is typically 50ms+
        assert dur2 < (dur1 * 0.20) or dur2 < 0.015

        # 4. Input validation rules verification
        # Empty string
        empty_resp = await client.post("/predict", json={"text": ""})
        assert empty_resp.status_code == 422
        
        # Too long string (> 1000 characters)
        long_resp = await client.post("/predict", json={"text": "x" * 1001})
        assert long_resp.status_code == 422

@pytest.mark.asyncio
async def test_rate_limiting_enforcement():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Clear rate limiting logs
        await rate_limiter_service.reset_limit("127.0.0.1")

        # Send up to RATE_LIMIT_AMOUNT (5) requests rapidly
        for i in range(5):
            resp = await client.post("/predict", json={"text": f"Warmup request {i}"})
            assert resp.status_code == 200

        # The 6th request must trigger the rate limiter (429 status code)
        blocked_resp = await client.post("/predict", json={"text": "Rate limit tester"})
        assert blocked_resp.status_code == 429
        
        # Verify the presence of Retry-After headers and confirm validity
        assert "Retry-After" in blocked_resp.headers
        retry_after = int(blocked_resp.headers["Retry-After"])
        assert retry_after > 0
