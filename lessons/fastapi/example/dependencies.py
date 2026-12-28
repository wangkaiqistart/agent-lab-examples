import os
import secrets

from fastapi import Header, HTTPException
from db import agent_db

async def verify_api_key(x_api_key: str = Header(default="")):
    """需要鉴权时，在路由上挂载 Depends(verify_api_key)。"""
    expected = os.environ.get("AGENT_API_KEY", "")
    if not expected or not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="无效的 API Key")

def get_db():
    return agent_db
