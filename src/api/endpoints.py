import hashlib
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from src.services.model_service import model_service
from src.services.cache_service import cache_service
from src.services.rate_limiter_service import rate_limiter_service

router = APIRouter()

class PredictRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)

class PredictResponse(BaseModel):
    sentiment: str
    score: float
    cached: bool

@router.get("/health")
async def health():
    """Health check endpoint to verify service readiness and model status."""
    if model_service.classifier is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    return {"status": "ok", "model_loaded": True}

@router.post("/predict", response_model=PredictResponse)
async def predict(payload: PredictRequest, request: Request):
    """Predicts sentiment. Checks rate limits and cache before calling model inference."""
    client_ip = request.client.host if request.client else "127.0.0.1"

    # 1. Rate Limiting Check
    allowed = await rate_limiter_service.allow_request(client_ip)
    if not allowed:
        retry_after = await rate_limiter_service.get_retry_after(client_ip)
        raise HTTPException(
            status_code=429,
            detail="Too Many Requests",
            headers={"Retry-After": str(retry_after)}
        )

    # 2. Derive Cache Key
    text = payload.text
    key = hashlib.sha256(text.encode("utf-8")).hexdigest()

    # 3. Check Caching Layer
    try:
        cached_result = await cache_service.get(key)
    except Exception:
        # If cache fails (e.g. connection lost), fail open and run model
        cached_result = None

    if cached_result is not None:
        return PredictResponse(
            sentiment=cached_result["sentiment"],
            score=cached_result["score"],
            cached=True
        )

    # 4. Execute Model Inference
    # The predict method uses run_in_executor to avoid blocking the thread loop
    prediction = await model_service.predict(text)
    
    result = {
        "sentiment": prediction["label"],
        "score": prediction["score"]
    }

    # 5. Populate Caching Layer
    try:
        await cache_service.set(key, result)
    except Exception:
        # If storing cache fails, proceed with returning the response
        pass

    return PredictResponse(
        sentiment=result["sentiment"],
        score=result["score"],
        cached=False
    )
