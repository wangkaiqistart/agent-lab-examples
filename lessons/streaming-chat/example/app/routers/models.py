# app/routers/models.py
"""模型信息路由"""
from fastapi import APIRouter

from app.models.schemas import ModelInfo, ModelListResponse
from app.services.llm_client import get_llm_client

router = APIRouter(prefix="/models", tags=["Models"])

@router.get("", response_model=ModelListResponse)
async def list_models():
    """列出当前可用的模型

    返回本地演示或已配置的模型。
    在线模式需要提供模型名和访问配置。
    """
    llm = get_llm_client()
    available = llm.get_available_models()

    models = [
        ModelInfo(
            id=m["id"],
            name=m["name"],
            provider=m["provider"],
            description=m["description"],
        )
        for m in available
    ]

    return ModelListResponse(
        models=models,
        default=models[0].id if models else "none",
        total=len(models),
    )
