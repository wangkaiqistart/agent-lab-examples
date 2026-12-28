# 搭建可测试的流式聊天 API

聊天服务项目 · [阅读笔记](https://agent.wwkq.top/kb/primer/streaming-chat/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [chat_limit.py](chat_limit.py)。

运行 `python3 chat_limit.py`

预期最后一行输出

    第 11 次 429｜其他客户端 200｜第 60 秒恢复

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

[配套工程的启动方式与测试说明](example/README.md)

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

在默认模拟模式下运行 `CHAT_DEMO=true python3 -m pytest -q`。36 项测试中，有一组向客户端注入事件，让 SDK 解析正常、截断和缺少终态的回复。运行 `CHAT_DEMO=true python3 -m uvicorn app.main:app`，打开 `/demo`，比较普通回答和分段拼接的内容。文末的 Mini Chat 是另一份独立实验。

- `example/app/config.py`
- `example/.env.example`
- `example/app/__init__.py`
- `example/app/models/schemas.py`
- `example/app/services/llm_client.py`
- `example/app/routers/chat.py`
- `example/app/routers/models.py`
- `example/app/routers/health.py`
- `example/app/core/logging_config.py`
- `example/app/main.py`
- `example/tests/conftest.py`
- `example/tests/test_health.py`
- `example/tests/test_chat.py`
- `example/tests/test_models.py`
- `example/Dockerfile`
- `example/requirements.txt`
- `example/compose.yaml`
- `example/.gitignore`
- `example/.dockerignore`
- `example/test_chat.html`
- `example/README.md`
- `example/tests/test_sdk_stream.py`
