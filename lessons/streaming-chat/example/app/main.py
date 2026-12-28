from contextlib import asynccontextmanager
from pathlib import Path
import time
import uuid
import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from app.config import get_settings
from app.core.logging_config import setup_logging
from app.routers import chat, models, health
from app.services.llm_client import get_llm_client

settings = get_settings()
setup_logging(settings.log_level, settings.is_development)
logger = structlog.get_logger()

@asynccontextmanager
async def lifespan(app):
    client = get_llm_client()
    logger.info("app.startup", models=len(client.get_available_models()))
    try:
        yield
    finally:
        await client.close()
        get_llm_client.cache_clear()
        logger.info("app.shutdown")

app = FastAPI(title=settings.app_name, version=settings.app_version, lifespan=lifespan,
              docs_url="/docs" if settings.is_development else None,
              redoc_url="/redoc" if settings.is_development else None)

@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = uuid.uuid4().hex
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id)
    start = time.perf_counter()
    try:
        response = await call_next(request)
        response.headers["X-Request-Id"] = request_id
        logger.info("response.started", method=request.method, status=response.status_code,
                    elapsed_ms=round((time.perf_counter() - start) * 1000))
        return response
    finally:
        structlog.contextvars.clear_contextvars()

if settings.is_development:
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])

app.include_router(chat.router)
app.include_router(models.router)
app.include_router(health.router)

@app.exception_handler(Exception)
async def on_error(request: Request, exc: Exception):
    logger.error("app.failed", error_type=type(exc).__name__)
    return JSONResponse(status_code=500, content={"error": "请求处理失败"})

@app.get("/")
async def root():
    return {"name": settings.app_name, "version": settings.app_version,
            "health": "/health", "models": "/models", "demo": "/demo"}

@app.get("/demo", include_in_schema=False)
async def demo():
    return FileResponse(Path(__file__).resolve().parents[1] / "test_chat.html")
