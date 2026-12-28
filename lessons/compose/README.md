# 用 Compose 编排服务与依赖

容器与服务运维 · [阅读笔记](https://agent.wwkq.top/kb/primer/compose/) · [对应源码研究](https://agent.wwkq.top/research/mini-chat/)

先读 [实现提示词](prompt.txt)，再对照 [compose_ready.py](compose_ready.py)。

在本目录用 Python 3.12+ 运行 `python3 compose_ready.py`。

预期最后一行输出

    数据库就绪可开管理页｜强依赖缓存时 API 继续等

[分步提示词](steps.txt) 按正文顺序排列。先确认适用的工程、依赖和操作范围。

[配套工程的启动方式与测试说明](example/README.md)

## 配套工程

在 `example/` 里用 Python 3.12 虚拟环境执行 `python3 -m pip install -r requirements.txt -r requirements-test.txt`，再运行 `python3 test_stack.py`。本地测试用 SQLite 和内存 Redis 替身，不需要 Docker。

- `example/compose.yaml`
- `example/Dockerfile`
- `example/.dockerignore`
- `example/.gitignore`
- `example/requirements.txt`
- `example/.env.example`
- `example/init_env.py`
- `example/app/__init__.py`
- `example/app/database.py`
- `example/app/models.py`
- `example/app/schemas.py`
- `example/app/main.py`
- `example/requirements-test.txt`
- `example/test_stack.py`
- `example/dev.yaml`
- `example/deploy.yaml`
- `example/README.md`
- `example/check_http.py`
