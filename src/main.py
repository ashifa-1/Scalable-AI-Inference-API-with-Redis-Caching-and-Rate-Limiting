import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.api.endpoints import router as api_router
from src.services.model_service import model_service
from src.services.cache_service import cache_service
from src.services.rate_limiter_service import rate_limiter_service

# Configure logging to output structure to console
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    logger.info("Initializing and loading AI model...")
    try:
        await model_service.load_model()
        logger.info("AI model loaded successfully.")
    except Exception as e:
        logger.error("Failed to load model during startup: %s", str(e), exc_info=True)
        # We catch the exception and do not block app startup, allowing the healthcheck
        # endpoint to return a 503 status to indicating the failure to container orchestrators.

    yield

    # Shutdown actions
    logger.info("Teardown initialized. Closing Redis client connections...")
    try:
        await cache_service.close()
        await rate_limiter_service.close()
        logger.info("Redis connections closed successfully.")
    except Exception as e:
        logger.error("Error closing Redis connections: %s", str(e), exc_info=True)

app = FastAPI(
    title="AI Inference API",
    description="Production-ready sentiment analysis API with Redis caching and rate limiting",
    version="1.0.0",
    lifespan=lifespan
)

app.include_router(api_router)

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Pass-through for standard HTTP exceptions, preserving status codes and headers."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Returns 422 Unprocessable Entity for schema validation failures."""
    return JSONResponse(
        status_code=422,
        content={"detail": exc.errors()}
    )

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Global catch-all for unhandled server exceptions. Ensures internal details do not leak."""
    logger.exception("An unhandled exception occurred")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error"}
    )
