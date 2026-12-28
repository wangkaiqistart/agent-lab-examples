import logging
from time import perf_counter
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from dependencies import verify_api_key
from routers import agents_router

def create_app(*, protected=False):
    api = FastAPI(title="Agent 配置管理")
    checks = [Depends(verify_api_key)] if protected else []
    api.include_router(agents_router, dependencies=checks)
    api.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_headers=["Content-Type", "X-API-Key"],
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
    )

    @api.middleware("http")
    async def measure(request: Request, call_next):
        start = perf_counter()
        response = await call_next(request)
        elapsed = (perf_counter() - start) * 1000
        response.headers["X-Elapsed-Ms"] = f"{elapsed:.3f}"
        logging.getLogger("uvicorn.error").info(
            "%s %s %s %.3fms", request.method, request.url.path, response.status_code, elapsed
        )
        return response

    @api.get("/health")
    async def health():
        return {"status": "healthy"}

    return api

app = create_app()
