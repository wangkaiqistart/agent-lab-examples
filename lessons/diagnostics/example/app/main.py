import uuid
from contextlib import asynccontextmanager
import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.api import health
from app.core.config import get_settings
from app.core.logging_config import setup_structlog

def create_app():
    settings = get_settings()
    setup_structlog(settings.log_level)
    log = structlog.get_logger()

    @asynccontextmanager
    async def lifespan(app):
        log.info("app.startup", environment=settings.environment)
        try:
            yield
        finally:
            await health.engine.dispose()
            log.info("app.shutdown")

    app = FastAPI(title=settings.app_name, version=settings.app_version,
                  docs_url="/docs" if settings.is_development else None,
                  lifespan=lifespan)
    if settings.is_development:
        app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                           allow_methods=["*"], allow_headers=["*"])

    @app.middleware("http")
    async def request_context(request: Request, call_next):
        from time import perf_counter
        start = perf_counter()
        request_id = uuid.uuid4().hex
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)
        try:
            log.info("request.received", method=request.method)
            response = await call_next(request)
            response.headers["X-Request-Id"] = request_id
            # 这里只等到了响应头。流式正文是否完成，须在生成器里另记终态。
            log.info("response.headers_ready", status=response.status_code,
                     elapsed_ms=round((perf_counter() - start) * 1000, 2))
            return response
        finally:
            structlog.contextvars.clear_contextvars()

    app.include_router(health.router)
    # 接入业务路由时，在此处注册 agents.router。
    return app

app = create_app()
