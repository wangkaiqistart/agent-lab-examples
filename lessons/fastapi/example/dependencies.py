from fastapi import HTTPException, Header
from db import agent_db
import os
import secrets

def get_db():
    return agent_db

async def verify_api_key(x_api_key: str = Header(default="")):
    expected = os.environ.get("AGENT_API_KEY")
    if not expected or not secrets.compare_digest(expected.encode(), x_api_key.encode()):
        raise HTTPException(401, detail="未通过身份验证")
