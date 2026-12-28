# 搭建可测试的流式聊天 API

聊天服务项目 · [阅读笔记](https://agent.wwkq.top/kb/primer/streaming-chat/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [chat_limit.py](chat_limit.py)。

在本目录用 Python 3.12+ 运行 `python3 chat_limit.py`。

预期最后一行输出

    第 11 次 429｜其他客户端 200｜第 60 秒恢复

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

[配套工程的启动方式与测试说明](example/README.md)

## 配套工程

在 `example/` 目录下新建并激活 Python 3.12 虚拟环境，用 `python3 -m pip install -r requirements.txt` 安装依赖，再运行 `CHAT_DEMO=true python3 -m pytest -q`。用 `CHAT_DEMO=true python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log` 启动，再打开 `/demo`。取消“逐段显示”，对照两种响应和请求编号。默认模式无需密钥，首次装依赖需要访问软件源。

- `example/app/config.py`
- `example/app/routers/models.py`
- `example/app/models/schemas.py`
- `example/app/services/llm_client.py`
- `example/app/routers/chat.py`
- `example/app/__init__.py`
- `example/app/routers/health.py`
- `example/app/core/logging_config.py`
- `example/app/main.py`
- `example/tests/conftest.py`
- `example/tests/test_chat.py`
- `example/tests/test_models.py`
- `example/tests/test_health.py`
- `example/test_chat.html`
- `example/requirements.txt`
- `example/.env.example`
- `example/.gitignore`
- `example/.dockerignore`
- `example/Dockerfile`
- `example/compose.yaml`
- `example/README.md`
- `example/tests/test_sdk_stream.py`
