from fastapi import APIRouter, Depends
from app.services.llm_client import get_llm_client
from app.models.schemas import ModelListResponse

router = APIRouter()

@router.get("/models")
async def list_models(llm=Depends(get_llm_client)) -> ModelListResponse:
    """目录和选路共用同一份注册表，客户端只传 id。"""
    items = llm.get_available_models()
    return ModelListResponse(default=llm.default, total=len(items), models=items)
