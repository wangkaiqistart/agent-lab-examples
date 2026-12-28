from contextlib import asynccontextmanager
from pathlib import Path
from time import monotonic
from uuid import uuid4

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.middleware.cors import CORSMiddleware
from app import config
from app.core import logging_config
from app.routers import chat, health, models
from app.services.llm_client import get_llm_client

settings = config.get_settings()
logging_config.setup_logging(settings.log_level, settings.is_development)
log = structlog.get_logger("api")

@asynccontextmanager
async def lifespan(application):
    application.state.started = monotonic()
    client = get_llm_client()
    try:
        log.info("app.startup", models=len(client.get_available_models()))
        yield
    finally:
        await client.close()
        get_llm_client.cache_clear()
        log.info("app.shutdown")

app = FastAPI(lifespan=lifespan, version=settings.app_version, title=settings.app_name,
              openapi_url="/openapi.json" if settings.is_development else None)
for routes in (health.router, models.router, chat.router):
    app.include_router(routes)
if settings.is_development:
    # 同源 /demo 无需跨域。仅在本机开发时允许独立前端读取请求编号。
    app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                       allow_methods=["GET", "POST"], expose_headers=["X-Request-ID"])

@app.middleware("http")
async def trace(request: Request, call_next):
    started = monotonic()
    local_id = uuid4().hex
    # 流式正文由后续的生成器处理。这里只记录响应头就绪。
    with structlog.contextvars.bound_contextvars(request_id=local_id):
        try:
            result = await call_next(request)
        except Exception:
            log.error("app.failed", reason="internal")
            result = JSONResponse({"error": "请求处理失败"}, status_code=500)
        result.headers["X-Request-ID"] = local_id
        log.info("response.headers_ready", method=request.method, status=result.status_code,
                 elapsed_ms=round(1000 * (monotonic() - started), 2))
        return result

@app.get("/")
async def root():
    return dict(name=settings.app_name, version=settings.app_version, health="/health",
                demo="/demo", models="/models")

@app.get("/demo", include_in_schema=False)
async def demo():
    return FileResponse(Path(__file__).resolve().parents[1] / "test_chat.html")
