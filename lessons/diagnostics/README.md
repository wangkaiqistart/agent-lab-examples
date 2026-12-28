# 用日志、配置和探针定位故障

容器与服务运维 · [阅读笔记](https://agent.wwkq.top/kb/primer/diagnostics/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [probe_service.py](probe_service.py)。

运行 `python3 probe_service.py`

预期最后一行输出

    存活 200｜未就绪 503｜恢复 200｜日志无原文

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

## 配套工程

在解压后的 `example/` 目录中操作。

建议新建 Python 3.12 虚拟环境，激活后运行 `python3 -m pip install -r requirements.txt`。首次安装需访问软件源。

运行 `python3 test_health.py` 检查依赖故障与恢复。若要启动独立服务，按 `app/core/config.py` 设置 `DATABASE_URL` 与 `REDIS_URL`，再执行 `python3 -m uvicorn app.main:app`。

- `example/app/core/logging_config.py`
- `example/app/core/config.py`
- `example/app/api/health.py`
- `example/app/main.py`
- `example/app/__init__.py`
- `example/requirements.txt`
- `example/test_health.py`
