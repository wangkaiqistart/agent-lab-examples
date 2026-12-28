import os
import secrets
from unittest.mock import patch
from fastapi.testclient import TestClient
from main import app, authenticated_subject
from tokens import issue

with patch.dict(os.environ, JWT_SIGNING_KEY=secrets.token_urlsafe(48)), TestClient(app) as client:
    assert client.get("/public").status_code == 200
    assert client.get("/me").status_code == 401
    assert client.post("/login").status_code == 401
    app.dependency_overrides[authenticated_subject] = lambda: "reader"
    try:
        session = client.post("/login", json={"role": "admin"}).json()["token"]
    finally:
        app.dependency_overrides.clear()
    headers = {"Authorization": "Bearer " + session}
    assert client.get("/orders/reader", headers=headers).status_code == 200
    assert client.get("/orders/another", headers=headers).status_code == 403
    for origin, code in [("http://localhost:5173", 200), ("https://other.invalid", 400)]:
        preflight = client.options("/me", headers={
            "Origin": origin, "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "Authorization",
        })
        assert preflight.status_code == code
        assert ("access-control-allow-origin" in preflight.headers) == (code == 200)
    response = client.get("/me", headers={"Authorization": "Bearer " + session})
    assert response.json() == {"user_id": "reader", "role": "user"}
    expired = issue("reader", "user", seconds=-1)
    assert client.get("/me", headers={"Authorization": "Bearer " + expired}).status_code == 401
    print("身份、跨域预检、资源范围和过期拒绝均通过")

import httpx
import json
from chat_client import ChatClient, Settings

def timeout(request):
    assert json.loads(request.content)["temperature"] == 0.2
    assert request.extensions["timeout"]["read"] == 3
    raise httpx.ReadTimeout("模拟超时")

with patch.dict(os.environ, OPENAI_API_KEY=secrets.token_urlsafe()), httpx.Client(
    base_url="https://example.invalid", transport=httpx.MockTransport(timeout)
) as http:
    wrapper = ChatClient(http, Settings(timeout=3, temperature=0.2, _env_file=None))
    try:
        wrapper.chat("hi", "demo")
    except httpx.ReadTimeout:
        assert wrapper.masked_key == "已配置"
    else:
        raise AssertionError("超时需要交给上层处理")

def reply(request):
    reason = "length" if json.loads(request.content)["model"] == "short" else "stop"
    return httpx.Response(200, json={"choices": [
        {"finish_reason": reason, "message": {"content": "测试"}}
    ]})

with httpx.Client(base_url="https://example.invalid", transport=httpx.MockTransport(reply)) as http:
    settings = Settings(openai_api_key=secrets.token_urlsafe(), _env_file=None)
    wrapper = ChatClient(http, settings)
    assert wrapper.chat("hi", "demo") == "测试"
    try:
        wrapper.chat("hi", "short")
    except ValueError:
        pass
    else:
        raise AssertionError("截断的回答被误收")

legacy = {"content": "拟查询", "function_call": {"name": "query"}}
for invalid in ([], {"choices": [None]}, {"choices": [{"finish_reason": "stop", "message": 1}]},
                {"choices": [{"finish_reason": "stop", "message": legacy}]}):
    responses = iter([invalid])
    transport = httpx.MockTransport(lambda _: httpx.Response(200, json=next(responses)))
    with httpx.Client(base_url="https://example.invalid", transport=transport) as http:
        try:
            ChatClient(http, settings).chat("hi", "demo")
        except ValueError:
            continue
        raise AssertionError("意外接受了损坏的响应")
