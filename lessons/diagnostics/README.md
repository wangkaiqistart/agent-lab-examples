# 用日志、配置和探针定位故障

容器与服务运维 · [阅读笔记](https://agent.wwkq.top/kb/primer/diagnostics/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [probe_service.py](probe_service.py)。

在本目录用 Python 3.12+ 运行 `python3 probe_service.py`。

预期最后一行输出

    存活 200｜未就绪 503｜恢复 200｜日志无原文

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在 `example/` 创建 Python 3.12 虚拟环境并安装 `requirements.txt`，运行 `python3 test_health.py`。测试用 SQLite 和缓存替身，不读取真实模型。手动启动时将 `.env.example` 复制为 `.env`，只填本机实验用的异步 SQLAlchemy 地址 `DATABASE_URL` 和缓存地址 `REDIS_URL`，运行 `python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log`。按 Ctrl+C 停止。

- `example/app/core/logging_config.py`
- `example/app/core/config.py`
- `example/.env.example`
- `example/.gitignore`
- `example/app/api/health.py`
- `example/requirements.txt`
- `example/app/__init__.py`
- `example/app/main.py`
- `example/test_health.py`
