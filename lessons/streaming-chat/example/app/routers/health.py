from time import monotonic
from fastapi import APIRouter, Depends, Request, Response
from app import config
from app.models.schemas import HealthResponse
from app.services import llm_client

router = APIRouter(prefix="/health")

@router.get("/live")
async def live():
    return dict(status="alive")

@router.get("/ready")
async def ready(response: Response, llm=Depends(llm_client.get_llm_client)):
    count = len(llm.get_available_models())
    if count:
        return dict(status="ready", models=count)
    response.status_code = 503
    return dict(status="not_ready", reason="没有已配置的模型")

@router.get("")
async def health(request: Request, llm=Depends(llm_client.get_llm_client)) -> HealthResponse:
    """这里只检查本地注册表，不用一次收费请求充当探针。"""
    count = len(llm.get_available_models())
    settings = config.get_settings()
    return HealthResponse(
        environment=settings.environment, version=settings.app_version,
        uptime_seconds=int(monotonic() - request.app.state.started),
        models_available=count, status="healthy" if count else "degraded",
    )
