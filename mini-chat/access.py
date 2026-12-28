"""独立的进程内接口练习。用调用者注入的身份表区分预检、身份与资源授权。"""

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.testclient import TestClient


def build(identities: dict[str, str], origin: str):
    app = FastAPI()
    app.state.lookups = 0
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[origin],
        allow_methods=["GET"],
        allow_headers=["authorization"],
    )

    @app.get("/notes/{owner}")
    def note(owner: str, authorization: str | None = Header(default=None)):
        scheme, _, value = (authorization or "").partition(" ")
        user = identities.get(value) if scheme.lower() == "bearer" and value else None
        if not user:
            raise HTTPException(401, "需要有效身份", headers={"WWW-Authenticate": "Bearer"})
        if user != owner:
            raise HTTPException(403, "无权读取")
        app.state.lookups += 1
        return {"owner": user, "count": 2}

    return app


def demo():
    origin = "http://127.0.0.1:4321"
    app = build({"demo-reader": "alice"}, origin)
    headers = {"Origin": origin, "Authorization": "Bearer demo-reader"}
    with TestClient(app) as c:
        preflight = c.options(
            "/notes/alice",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "authorization",
            },
        )
        result = [
            preflight.status_code,
            c.get("/notes/alice").status_code,
            c.get("/notes/bob", headers=headers).status_code,
            c.get("/notes/alice", headers=headers).status_code,
        ]
    return result, app.state.lookups


if __name__ == "__main__":
    print(demo())
