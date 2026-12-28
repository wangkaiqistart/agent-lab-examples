from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from tokens import verify, issue
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"],
                   allow_methods=["GET", "POST"], allow_headers=["Authorization"])
security = HTTPBearer(auto_error=False)

def authenticated_subject():
    # 练习没有接登录系统。仅在测试中替换为已认证的固定身份。
    raise HTTPException(401, "尚未接入身份服务")

@app.post("/login")
def login(subject: str = Depends(authenticated_subject)):
    return {"token": issue(subject, "user")}

def current_user(auth: HTTPAuthorizationCredentials | None = Depends(security)):
    if auth is None:
        raise HTTPException(401, "请先登录")
    try:
        return verify(auth.credentials)
    except jwt.InvalidTokenError:
        raise HTTPException(401, "凭据无效或已过期") from None

@app.get("/orders/{owner}")
def orders(owner: str, user: dict = Depends(current_user)):
    if owner != user["sub"]:
        raise HTTPException(403, "无权查看")
    return {"owner": owner, "orders": []}

@app.get("/me")
def me(user: dict = Depends(current_user)):
    return {"user_id": user["sub"], "role": user["role"]}

@app.get("/public")
def public():
    return {"message": "欢迎"}
